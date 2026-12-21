"""Defined-risk SPY debit-spread paper candidate screening. No live options API."""
from datetime import datetime,timezone
import json,math
from hub_research import RUNTIME
import hub_market_data as market
import hub_paper_books as paper

PATH=RUNTIME/'options-paper-scan.json'
def status():return json.loads(PATH.read_text(encoding='utf-8')) if PATH.exists() else {'status':'not_scanned','mode':'paper','positions':[]}
def payoff(long_strike,short_strike,debit,kind='call',multiplier=100):
 if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in (long_strike,short_strike,debit,multiplier)):raise ValueError('Invalid payoff inputs')
 width=(short_strike-long_strike) if kind=='call' else (long_strike-short_strike)
 if width<=0 or debit<=0 or debit>=width or multiplier!=100:raise ValueError('Not a regular defined-risk debit spread')
 return {'maxLossUSD':debit*100+2.60,'maxProfitUSD':(width-debit)*100-2.60,'breakEven':long_strike+debit if kind=='call' else long_strike-debit,'contractMultiplier':100,'feeAssumptionUSD':2.60}
def scan():
 import yfinance as yf
 stamp=datetime.now(timezone.utc);book=paper.view('options-ai')
 result={'status':'hold_cash','mode':'paper','underlying':'SPY','asOf':stamp.isoformat(),'candidate':None,'reasons':[],
         'policy':'Paper debit spreads only; 30–60 DTE, regular 100-share contracts, <=0.5% virtual NAV maximum premium loss including illustrative fees. No naked short options. No guaranteed return.',
         'limitations':'Free option snapshots can be delayed and last trade time is not a certified bid/ask timestamp. No real execution or exercise/assignment simulation. Cash earns no assumed interest.'}
 try:
  if not book.get('initialized') or book.get('capital',0)<=0:raise ValueError('Paper capital is not assigned')
  asset=market.asset('SPY');fx=market.asset('GBPUSD=X');bars=asset.get('history',[])
  if len(bars)<200 or asset.get('stale') or fx.get('stale') or not fx.get('price'):raise ValueError('Underlying history or FX unavailable')
  mean=sum(b['close'] for b in bars[-200:])/200;kind='call' if bars[-1]['close']>mean else 'put'
  ticker=yf.Ticker('SPY');dates=[d for d in ticker.options if 30<=(datetime.fromisoformat(d).date()-stamp.date()).days<=60]
  if not dates:raise ValueError('No 30–60 day listed expiry supplied')
  expiry=min(dates,key=lambda d:abs((datetime.fromisoformat(d).date()-stamp.date()).days-45));chain=ticker.option_chain(expiry)
  frame=chain.calls if kind=='call' else chain.puts;rows=frame.to_dict('records');underlying=asset['price']
  regular=[r for r in rows if r.get('contractSize')=='REGULAR' and r.get('currency')=='USD' and all(market.feeds.finite(r.get(k)) for k in ('strike','bid','ask','openInterest')) and 0<r['bid']<=r['ask'] and r['openInterest']>=100]
  long_leg=min(regular,key=lambda r:abs(r['strike']-underlying)) if regular else None
  if not long_leg:raise ValueError('No liquid regular-size long leg supplied')
  shorts=[r for r in regular if (1<=r['strike']-long_leg['strike']<=5 if kind=='call' else 1<=long_leg['strike']-r['strike']<=5)]
  if not shorts:raise ValueError('No matching defined-width short leg supplied')
  short_leg=min(shorts,key=lambda r:abs(r['strike']-long_leg['strike']));debit=long_leg['ask']-short_leg['bid'];risk=payoff(long_leg['strike'],short_leg['strike'],debit,kind)
  for leg in (long_leg,short_leg):
   last=leg.get('lastTradeDate')
   if last is None or last.tzinfo is None or not 0<=(stamp-last.to_pydatetime()).total_seconds()<=1800:result['reasons'].append('Leg trade timestamp is missing, future-dated or more than 30 minutes old.')
  if risk['maxLossUSD']/fx['price']>book['capital']*.005:result['reasons'].append('One full contract exceeds the 0.5% paper loss budget. Fractional option contracts are forbidden.')
  result['candidate']={'kind':kind,'expiry':expiry,'longContract':long_leg['contractSymbol'],'shortContract':short_leg['contractSymbol'],
   'longStrike':long_leg['strike'],'shortStrike':short_leg['strike'],'debitUSDPerShare':debit,**risk,'maxLossGBP':risk['maxLossUSD']/fx['price'],'trendContext':'Close above SMA200' if kind=='call' else 'Close below SMA200'}
  # Even fresh last trades do not certify executable leg quotes. AI can review
  # this candidate; the paper book stays cash until quote quality is resolved.
  result['reasons'].append('Certified synchronized option quote timestamps unavailable; no virtual fill is asserted.')
 except Exception as exc:result['reasons'].append(str(exc) if isinstance(exc,ValueError) else 'Option source unavailable; no synthetic chain substituted.')
 PATH.parent.mkdir(parents=True,exist_ok=True);tmp=PATH.with_suffix('.tmp');tmp.write_text(json.dumps(result,allow_nan=False,indent=2),encoding='utf-8');tmp.replace(PATH);return result
