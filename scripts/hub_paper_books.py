"""Isolated cash-funded paper ledgers. No broker APIs or production imports."""
from contextlib import closing
from datetime import datetime,timezone
import json,math,sqlite3,threading
from hub_research import RUNTIME
import hub_market_data as market

LOCK=threading.RLock();IDS={'copy-felix','copy-financial-education','options-ai','felix-scanner','stock-picker','valuation-ai'}
def connect():
 RUNTIME.mkdir(parents=True,exist_ok=True);con=sqlite3.connect(RUNTIME/'paper-books.sqlite',timeout=15);con.row_factory=sqlite3.Row
 con.executescript('''CREATE TABLE IF NOT EXISTS books(id TEXT PRIMARY KEY,capital REAL NOT NULL,cash REAL NOT NULL,created_at TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS positions(book TEXT,symbol TEXT,quantity REAL,cost REAL,stop REAL,PRIMARY KEY(book,symbol));
 CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,book TEXT,symbol TEXT,side TEXT,submitted_at TEXT,stop REAL,status TEXT,reason TEXT);
 CREATE TABLE IF NOT EXISTS fills(id TEXT PRIMARY KEY,book TEXT,symbol TEXT,side TEXT,quantity REAL,price_gbp REAL,cost_gbp REAL,stamp TEXT);
 CREATE TABLE IF NOT EXISTS marks(book TEXT,stamp TEXT,nav REAL,pnl REAL,PRIMARY KEY(book,stamp));
 CREATE TABLE IF NOT EXISTS latches(book TEXT PRIMARY KEY,reason TEXT,stamp TEXT);''');return con
def initialize(identifier,capital=10000):
 if identifier not in IDS or not isinstance(capital,(int,float)) or isinstance(capital,bool) or not math.isfinite(capital) or not 0<=capital<=1e7:raise ValueError('Invalid paper capital')
 stamp=datetime.now(timezone.utc).isoformat()
 with LOCK,closing(connect()) as con:
  old=con.execute('SELECT * FROM books WHERE id=?',[identifier]).fetchone()
  if old:
   if con.execute('SELECT COUNT(*) FROM positions WHERE book=?',[identifier]).fetchone()[0] or con.execute('SELECT COUNT(*) FROM fills WHERE book=?',[identifier]).fetchone()[0]:raise ValueError('Cannot reset funded performance after trades; record a capital flow instead')
   con.execute('UPDATE books SET capital=?,cash=? WHERE id=?',[capital,capital,identifier])
   con.execute('DELETE FROM marks WHERE book=?',[identifier])
  else:con.execute('INSERT INTO books VALUES (?,?,?,?)',[identifier,capital,capital,stamp])
  con.execute('INSERT INTO marks VALUES (?,?,?,?)',[identifier,stamp,capital,0]);con.commit()
def view(identifier):
 with LOCK,closing(connect()) as con:
  row=con.execute('SELECT * FROM books WHERE id=?',[identifier]).fetchone()
  if not row:return {'id':identifier,'mode':'paper','initialized':False}
  positions=[dict(p) for p in con.execute('SELECT * FROM positions WHERE book=?',[identifier])]
  marks=[dict(p) for p in con.execute('SELECT stamp,nav,pnl FROM marks WHERE book=? ORDER BY stamp',[identifier])]
  return {**dict(row),'mode':'paper','initialized':True,'positions':positions,'marks':marks,'latch':dict(r) if (r:=con.execute('SELECT * FROM latches WHERE book=?',[identifier]).fetchone()) else None,'orders':[dict(p) for p in con.execute('SELECT * FROM orders WHERE book=?',[identifier])],'scope':'Virtual GBP capital only; no real cash or broker pie. Marks use available prices, not executable fills.'}
def queue(book,proposal_id,symbol,side,stop):
 if book not in {'copy-felix','copy-financial-education','felix-scanner','stock-picker','valuation-ai'}:raise ValueError('Only equity paper books accept stock proposals')
 market.validate_symbol(symbol)
 if side not in ('BUY','SELL') or not isinstance(stop,(int,float)) or not math.isfinite(stop) or stop<=0:raise ValueError('Verified stop and side required')
 with LOCK,closing(connect()) as con:
  if not con.execute('SELECT 1 FROM books WHERE id=?',[book]).fetchone():raise ValueError('Book not initialized')
  con.execute('INSERT OR IGNORE INTO orders VALUES (?,?,?,?,?,?,?,?)',[proposal_id,book,symbol,side,datetime.now(timezone.utc).isoformat(),stop,'pending','Awaiting a subsequent completed hourly bar; risk checks apply before any virtual fill']);con.commit()

def step(identifier):
 """Advance only queued forward paper orders; price and FX must be available.
 Entry: risk <=0.5% virtual NAV, name <=5%, gross <=50%, max 10% drawdown.
 Costs: 0.1% per side illustrative. Stops allow adverse opening gaps.
 """
 book=view(identifier)
 if not book.get('initialized') or identifier=='options-ai':return book
 fx=market.asset('GBPUSD=X');fxrate=fx.get('price') if not fx.get('stale') else None
 fx_history=market.asset('GBPUSD=X','1h')
 with LOCK,closing(connect()) as con:
  state=con.execute('SELECT * FROM books WHERE id=?',[identifier]).fetchone();cash=state['cash'];capital=state['capital'];positions={r['symbol']:dict(r) for r in con.execute('SELECT * FROM positions WHERE book=?',[identifier])}
  def gbp(value,currency):return value/100 if currency in ('GBp','GBX') else value if currency=='GBP' else value/fxrate if currency=='USD' and fxrate else None
  def fill_gbp(value,currency,stamp):
   if currency!='USD':return gbp(value,currency)
   eligible=[b for b in fx_history.get('history',[]) if b['time']+3600<=stamp and stamp-b['time']<=4*86400]
   return value/eligible[-1]['close'] if eligible and not fx_history.get('stale') else None
  quotes={symbol:market.asset(symbol,'1h') for symbol in positions}
  nav=cash+sum((gbp(quotes[s].get('price',0),quotes[s].get('currency')) or p['cost']/max(p['quantity'],1e-12))*p['quantity'] for s,p in positions.items())
  peak=max([capital]+[m['nav'] for m in book['marks']]);drawdown=nav/peak-1 if peak else 0
  if drawdown<=-.10:con.execute('INSERT OR IGNORE INTO latches VALUES (?,?,?)',[identifier,'10% paper drawdown; manual review required',datetime.now(timezone.utc).isoformat()])
  latched=con.execute('SELECT 1 FROM latches WHERE book=?',[identifier]).fetchone() is not None
  today=datetime.now(timezone.utc).date().isoformat();daily_marks=[m for m in book['marks'] if m['stamp'].startswith(today)];daily_loss=nav/daily_marks[0]['nav']-1 if daily_marks and daily_marks[0]['nav'] else 0
  # Close protective stops before considering new paper entries. Gap-through
  # prices use the worse opening print, never an invented guaranteed stop fill.
  for symbol,position in list(positions.items()):
   last_buy=con.execute('SELECT stamp FROM fills WHERE book=? AND symbol=? AND side=? ORDER BY stamp DESC LIMIT 1',[identifier,symbol,'BUY']).fetchone()
   if not last_buy:continue
   entered=datetime.fromisoformat(last_buy['stamp']).timestamp();q=quotes[symbol]
   hit=next((b for b in q.get('history',[]) if b['time']>=entered and b['low']<=position['stop']),None)
   if not hit or q.get('stale'):continue
   price=fill_gbp(min(hit['open'],position['stop']),q.get('currency'),hit['time'])
   if not price:continue
   fee=price*position['quantity']*.001;cash+=price*position['quantity']-fee
   event=identifier+'|'+symbol+'|stop|'+str(hit['time'])
   con.execute('INSERT OR IGNORE INTO fills VALUES (?,?,?,?,?,?,?,?)',[event,identifier,symbol,'SELL',position['quantity'],price,fee,datetime.fromtimestamp(hit['time'],timezone.utc).isoformat()])
   con.execute('DELETE FROM positions WHERE book=? AND symbol=?',[identifier,symbol]);positions.pop(symbol)
  for order in con.execute('SELECT * FROM orders WHERE book=? AND status=?',[identifier,'pending']).fetchall():
   q=market.asset(order['symbol'],'1h');after=datetime.fromisoformat(order['submitted_at']).timestamp();bars=[b for b in q.get('history',[]) if b['time']>after]
   if q.get('stale') or not bars:continue
   bar=bars[0];price=fill_gbp(bar['open'],q.get('currency'),bar['time']);stop=fill_gbp(order['stop'],q.get('currency'),bar['time']);current=positions.get(order['symbol']);reason=None
   if not price or not stop:continue
   if order['side']=='BUY':
    if latched:reason='Latched paper drawdown gate: 10%'
    elif daily_loss<=-.02:reason='Paper daily-loss gate: 2%'
    elif current:reason='No averaging up or down in an existing paper position'
    elif price<=stop:reason='Opening gap invalidated stop/entry setup'
    quantity=min(.005*nav/(price-stop+.002*price),.05*nav/price,cash/(price*1.001),max(0,.5*nav-(nav-cash))/price) if not reason else 0
    if quantity<=0:reason=reason or 'Cash or gross exposure gate'
   else:quantity=current['quantity'] if current else 0;reason=None if current else 'Cannot short an unheld instrument'
   if reason:con.execute('UPDATE orders SET status=?,reason=? WHERE id=?',['blocked',reason,order['id']]);continue
   quantity=math.floor(quantity*1e6)/1e6;fee=price*quantity*.001
   if order['side']=='BUY':
    cash-=price*quantity+fee;positions[order['symbol']]={'quantity':quantity,'cost':price*quantity+fee,'stop':order['stop']}
    con.execute('INSERT INTO positions VALUES (?,?,?,?,?)',[identifier,order['symbol'],quantity,price*quantity+fee,order['stop']])
   else:
    cash+=price*quantity-fee;positions.pop(order['symbol'],None);con.execute('DELETE FROM positions WHERE book=? AND symbol=?',[identifier,order['symbol']])
   con.execute('INSERT OR IGNORE INTO fills VALUES (?,?,?,?,?,?,?,?)',[order['id'],identifier,order['symbol'],order['side'],quantity,price,fee,datetime.fromtimestamp(bar['time'],timezone.utc).isoformat()])
   con.execute('UPDATE orders SET status=?,reason=? WHERE id=?',['paper_filled','Next-observed hourly open model with illustrative costs; not a real fill',order['id']])
  con.execute('UPDATE books SET cash=? WHERE id=?',[cash,identifier])
  marked=[]
  for symbol,position in positions.items():
   q=market.asset(symbol);value=gbp(q.get('price',0),q.get('currency'))
   if q.get('stale') or not value:break
   marked.append(value*position['quantity'])
  if len(marked)==len(positions):
   observed_nav=cash+sum(marked);stamp=datetime.now(timezone.utc).isoformat();con.execute('INSERT OR IGNORE INTO marks VALUES (?,?,?,?)',[identifier,stamp,observed_nav,observed_nav-capital])
  con.commit()
 return view(identifier)
