"""Read-only links to existing systems and isolated research strategy registry."""
from pathlib import Path
from contextlib import closing
import ast,hashlib,json,math,sqlite3,threading
from datetime import datetime,timezone
from hub_research import RUNTIME
import hub_paper_books as paper

T212=Path.home()/'OneDrive/Desktop/Trading212';LOCK=threading.Lock()
REGISTRY=[
 {'id':'t212-vp-macd','name':'Trading212 · VP-MACD','kind':'Retired allocation strategy','mode':'retired','description':'Retired 15 Nov 2026: scheduled task removed, kill switch kept. Was monthly regime allocation with daily credit/volatility checks. S&P 500 exposure, managed futures, gold, long Treasuries and cash.','authority':'Fixed budget guard in supplied runner; hub has no order authority.'},
 {'id':'copy-felix','name':'Felix Prehn','kind':'Creator research portfolio','mode':'research','description':'Transcript evidence and independent fundamentals; a documented range-breakout interpretation, not a verified replica of the creator’s system.','channel':'FelixPrehn','authority':'Dated proposals only; no broker pie created.'},
 {'id':'copy-financial-education','name':'Financial Education','kind':'Creator research portfolio','mode':'research','description':'Separate Jeremy Lefebvre transcript research, thesis changes, valuation evidence and risk review.','channel':'FinancialEducation','authority':'Dated proposals only; no broker pie created.'},
 {'id':'felix-scanner','name':'Felix scanner','kind':'Chart-pattern research (paper book retired)','mode':'retired','description':'Paper book retired 20 Nov 2026 and replaced by Gotobi USD/JPY. Backtests: 6.6%/yr with a 37% worst drop (SPY 13%/yr). The scanner still lists chart ideas for research; it places no paper trades.','authority':'Research only. No paper trades.'},
 {'id':'gotobi-usdjpy','name':'Gotobi USD/JPY','kind':'FX calendar-effect paper test','mode':'paper','description':'Final spec set 21 Nov 2026: sells USD/JPY at 09:55 Tokyo time (00:55 UTC) on Japanese settlement days (5th, 10th, 15th, 20th, 25th, 30th, moved back to the business day before a weekend or holiday), 12-pip stop, closes at 10:30 Tokyo time, no profit target. Paper account £2,000 at 75x of equity with a drawdown throttle (half size 20% below the equity peak, quarter size at 40%). The rule of doubling size after three winning trades in a row is only shadow-logged until a review at trade 30. Backtest on 2019-2026 one-minute data: +1.65 pips a trade after 1.3 pips of cost (t-statistic 3.4); weak in 2021 and 2026, and in 2008 most of the profit came from the dollar falling on every day. Simulated £2,000 over 12 months at 75x with the edge as measured: typical +£940, bad year -£360, 22% of years end below £2,000. Paper costs assume an IC Markets Standard account (1.3 pips all in, no commission). Forward test from 25 Nov 2026; judge it after about 70 trades.','authority':'Isolated paper ledger only. Virtual money, no broker, no order endpoint.','riskPolicy':{'status':'paper_only_final_spec','leverage':75,'throttle':'half size at -20% from peak, quarter at -40%','riskPerTradePercent':6.7,'drawdownReviewPercent':40,'dailyLossReviewPercent':7,'leverageAllowed':False}},
 {'id':'stock-picker','name':'Stock picker · TrendsAI','kind':'Quality + trend research portfolio','mode':'research','description':'Rebuild of TradeVision TrendsAI from its public documentation (v0 EMA/SuperTrend with yearly walk-forward, Weinstein stage breakouts, v1 score, v3 bull/bear model) plus our annual-statement quality score of 70+. Buys on a fresh TrendsAI buy or breakout, sells on a TrendsAI sell or SuperTrend stop. Not TradeVision code.','authority':'Isolated paper ledger only.'},
 {'id':'options-ai','name':'Options · AI research','kind':'Options research','mode':'design','description':'Instrument, venue, expiry, sizing and permitted structures require confirmation. No naked-short or live execution implementation.','authority':'Design only until scope is confirmed.'},
 {'id':'aurora','name':'AURORA · BTC / ETH','kind':'Existing crypto system','mode':'existing_read_only','description':'Existing EMA walk-forward system and deterministic risk controls. No change to collector, strategy, risk layer, agent rules or holdout.','authority':'Linked existing system; not controlled by this hub.'}
]

def finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def registry():
 config=RUNTIME/'strategy-configuration.json';overrides=json.loads(config.read_text()) if config.exists() else {}
 strategies=[]
 for row in REGISTRY:
  item=dict(row);item['paperHoldings']=[];item['capitalAssignedGBP']=None
  item['riskPolicy']=row.get('riskPolicy') or {'status':'paper_only_defaults','maxPositionPercent':5,'maxGrossPercent':50,'riskPerTradePercent':0.5,'drawdownReviewPercent':10,'dailyLossReviewPercent':2,'leverageAllowed':False}
  item.update(overrides.get(row['id'],{}))
  if row['id'] in paper.IDS and row['mode']!='retired':
   book=paper.view(row['id']);item['paperBook']=book;item['mode']='paper';item['capitalAssignedGBP']=book.get('capital');item['paperHoldings']=book.get('positions',[])
   item['authority']='Isolated paper ledger only. Virtual capital, no real broker pie or order endpoint.'
   if row['id']=='options-ai':item['description']='Defined-risk SPY debit-spread paper research. Can stay in cash. No claim of risk-free returns or an edge above interest rates.'
  strategies.append(item)
 source=T212/'strategy.py'
 if source.exists():
  tree=ast.parse(source.read_text(encoding='utf-8-sig'));constants={}
  for n in tree.body:
   if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in {'MAX_3X_WEIGHT','VP_MACD_ALPHA','VP_MACD_BETA','VP_MACD_ENABLED','ISA_TICKERS'}:
    try:constants[n.targets[0].id]=ast.literal_eval(n.value)
    except (ValueError,TypeError):pass
  strategies[0]['source']={'path':str(T212),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'configuration':constants,'access':'read_only_static_inspection_no_import'}
  cap=T212/'strategy_budget.json'
  if cap.exists():strategies[0]['capitalAssignedGBP']=json.loads(cap.read_text(encoding='utf-8'))['allocation_gbp'];strategies[0]['budgetStatus']='Fixed-budget guard installed in supplied runner; active runtime not verified. Extra deposits do not auto-increase allocation.'
 deployment=T212/'.state/deployment.json'
 if deployment.exists():
  d=json.loads(deployment.read_text(encoding='utf-8'));history=[{'date':x['date'],'nav':x['nav']} for x in d.get('nav_history',[]) if isinstance(x,dict) and finite(x.get('nav')) and isinstance(x.get('date'),str)]
  strategies[0]['legacyNAV']={'observations':len(history),'firstDate':history[0]['date'] if history else None,'lastDate':history[-1]['date'] if history else None,'pnlAvailable':False,'limitation':'NAV history is not P&L. Historical net contributions were not recorded per observation; no synthetic P&L is reconstructed.'}
 return {'strategies':strategies,'authority':'research_only','noLiveEnableEndpoint':True,'snapshotAt':datetime.now(timezone.utc).isoformat()}

def configure(identifier,capital):
 if identifier not in {r['id'] for r in REGISTRY} or isinstance(capital,bool) or not finite(capital) or not 0<=capital<=1e7:raise ValueError('Invalid strategy capital')
 with LOCK:
  if identifier in ('t212-vp-macd','felix-scanner'):raise ValueError('That strategy is retired. The hub does not write to it.')
  elif identifier in paper.IDS:paper.initialize(identifier,capital)
  elif identifier=='gotobi-usdjpy':raise ValueError('Gotobi USD/JPY uses a fixed paper capital.')
  else:
   path=RUNTIME/'strategy-configuration.json';values=json.loads(path.read_text()) if path.exists() else {};values[identifier]={'capitalAssignedGBP':capital,'budgetStatus':'Hub planning allocation only; not applied to the existing AURORA risk or execution state.'};tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(values),encoding='utf-8');tmp.replace(path)
 return registry()

def record_snapshot(snapshot):
 """Record aggregate broker-reported unrealised P&L, never mislabel NAV as P&L."""
 accounts=[a for a in snapshot.get('accounts',[]) if a.get('connected') and not a.get('demo') and a.get('broker')=='Trading212']
 for account in accounts:
  if account.get('currency')!='GBP' or not finite(account.get('unrealizedPnl')):continue
  identity=hashlib.sha256((account['broker']+'|'+account.get('accountLabel','')).encode()).hexdigest()[:20]
  with LOCK,closing(sqlite3.connect(RUNTIME/'strategy-performance.sqlite')) as con:
   con.execute('CREATE TABLE IF NOT EXISTS observations(account TEXT NOT NULL,stamp TEXT NOT NULL,strategy TEXT NOT NULL,pnl_gbp REAL NOT NULL,nav_gbp REAL,kind TEXT NOT NULL,PRIMARY KEY(account,stamp))')
   con.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?,?)',(identity,account['asOf'],'t212-vp-macd',account['unrealizedPnl'],account.get('equity'),'broker_unrealised_pnl'));con.commit()

def pnl():
 path=RUNTIME/'strategy-performance.sqlite';items=[]
 if path.exists():
  with LOCK,closing(sqlite3.connect('file:'+path.as_posix()+'?mode=ro',uri=True)) as con:
   accounts=[r[0] for r in con.execute('SELECT DISTINCT account FROM observations')]
   # One line per account; never combine asynchronous snapshots into invented totals.
   for account in accounts:
    rows=con.execute('SELECT stamp,pnl_gbp FROM observations WHERE account=? ORDER BY stamp',[account]).fetchall()
    items.append({'accountRef':account,'points':[{'time':int(datetime.fromisoformat(t).timestamp()),'value':v} for t,v in rows]})
 return {'series':items,'currency':'GBP','kind':'broker_unrealised_pnl','label':'Absolute open-position P&L (£)',
         'limitation':'Observed broker-reported unrealised P&L in pounds, not NAV change or total return. History starts with hub observations; realised trades, dividends and cash-flow-adjusted lifetime P&L are unavailable. GBP real Trading212 accounts only.'}
