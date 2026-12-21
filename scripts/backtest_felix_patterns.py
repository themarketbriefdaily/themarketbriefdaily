"""Isolated retrospective equity research. No broker, paper-book, LLM or holdout access.

Uses frozen scanner features for historical closed-bar signals, then next-open fills.
Daily-bar stops release proceeds at session close to avoid assuming intraday ordering.
"""
from pathlib import Path
from datetime import datetime,date,time as daytime,timedelta,timezone
from zoneinfo import ZoneInfo
from urllib.parse import quote
from urllib.error import HTTPError
from itertools import groupby
from bisect import bisect_right
import argparse,csv,hashlib,html,json,math,os,time
import numpy as np
import hub_market_data as market
from hub_felix_scanner import features
from hub_pattern_score import pattern_score

REPO=Path(__file__).resolve().parents[1]
SPEC={'version':'felix-confirmed-backtest-v1','historyStart':'2016-01-01','evaluationStart':'2017-01-01','end':'2026-11-09',
      'capitalUSD':100000,'riskFraction':.005,'nameCap':.05,'grossCap':.50,'primaryCostPerSide':.001,
      'entry':'Existing constructive pattern AND close above prior 40-bar high AND volume >=1.5x prior 20-bar mean; next observed open',
      'exit':'Fixed prior-base-low stop or next open after a completed close below MA200',
      'priority':'Simultaneous eligible entries sorted by prior signal pattern score descending, then symbol',
      'scope':'Confirmed chart-only research hypothesis. No historical news/fundamental gating, no score-threshold search, no trained classifier, no production kill-switch overlay.'}
CONSTRUCTIVE={'horizontal_base','rising_base','recovery','continuation'}

def dump(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8')

def load_history(symbol,cache,offline=False):
    path=cache/(hashlib.sha256(symbol.encode()).hexdigest()+'.json')
    if path.exists():return json.loads(path.read_text(encoding='utf-8'))
    if offline:raise ValueError('No cached history')
    start=int(datetime.fromisoformat(SPEC['historyStart']).replace(tzinfo=timezone.utc).timestamp())
    end=int((datetime.fromisoformat(SPEC['end']).replace(tzinfo=timezone.utc)+timedelta(days=1)).timestamp())
    url='https://query1.finance.yahoo.com/v8/finance/chart/'+quote(symbol,safe='')+'?period1='+str(start)+'&period2='+str(end)+'&interval=1d&events=div%2Csplits'
    raw=market.feeds.read_url(url);payload=json.loads(raw);parsed=market.parse_chart(payload,symbol,interval='1d')
    result=payload['chart']['result'][0];meta=result['meta'];zone=ZoneInfo(meta.get('exchangeTimezoneName','UTC'))
    opens={datetime.fromtimestamp(t,zone).date().isoformat():t for t in result['timestamp']}
    rows=[]
    for b in parsed['history']:
        if not SPEC['historyStart']<=b['time']<=SPEC['end']:continue
        day=date.fromisoformat(b['time']);closed=daytime(16,30) if symbol.endswith('.L') else daytime(16)
        close_ts=int(datetime.combine(day,closed,zone).timestamp())
        rows.append({**b,'openTS':opens[b['time']],'closeTS':close_ts})
    bundle={'symbol':symbol,'currency':parsed['currency'],'name':parsed['name'],'bars':rows,'sourceUrl':parsed['sourceUrl'],
            'retrievedAt':datetime.now(timezone.utc).isoformat(),'payloadSHA256':hashlib.sha256(raw).hexdigest(),
            'splitEvents':len(result.get('events',{}).get('splits',{})),'dividendEventsExcluded':len(result.get('events',{}).get('dividends',{})),
            'rejectedBars':parsed['rejectedBars'],'priceBasis':'Provider historical OHLC, which may be split-adjusted. Price-return study; dividends excluded. Retrospectively retrieved, not a point-in-time price archive.'}
    dump(path,bundle);return bundle

def prepare(data):
    """Cheap necessary breakout/volume prefilter; classifier itself remains unchanged."""
    bars=data['bars'];signals={};below={};gaps=[];last_gap=-10000
    for i,b in enumerate(bars):
        if i and (date.fromisoformat(b['time'])-date.fromisoformat(bars[i-1]['time'])).days>7:
            gaps.append({'before':bars[i-1]['time'],'after':b['time']});last_gap=i
        if i>=199:below[i]=b['close']<float(np.mean([x['close'] for x in bars[i-199:i+1]]))
        if i<219 or i-last_gap<219:continue
        if b['close']<=max(x['high'] for x in bars[i-40:i]):continue
        volumes=[x.get('volume') for x in bars[i-20:i+1]]
        if any(not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in volumes) or sum(volumes[:-1])<=0:continue
        if volumes[-1]<1.5*np.mean(volumes[:-1]):continue
        result=features(bars[max(0,i-259):i+1])
        if result['state']=='chart_confirmed' and CONSTRUCTIVE.intersection(result['matches']):
            signals[i]={'stop':result['rangeLow'],'score':pattern_score(result)['score'],'patterns':result['matches'],'signalDate':b['time'],'signalTS':b['closeTS']}
    return {**data,'signals':signals,'below':below,'gaps':gaps}

class FX:
    def __init__(self,data):
        self.bars=data['bars'];self.available=[b['openTS']+36*3600 for b in self.bars]
    def factor(self,currency,stamp):
        if currency=='USD':return 1.
        if currency not in ('GBP','GBp','GBX'):return None
        j=bisect_right(self.available,stamp)-1
        if j<0 or stamp-self.available[j]>5*86400:return None
        return self.bars[j]['close']*(.01 if currency in ('GBp','GBX') else 1.)

def metrics(nav,capital=100000):
    if not nav:return {'error':'No evaluation observations'}
    values=np.array([v for _,v in nav]);returns=np.diff(np.r_[capital,values])/np.r_[capital,values[:-1]]
    years=(date.fromisoformat(nav[-1][0])-date.fromisoformat(nav[0][0])).days/365.25
    sd=float(np.std(returns,ddof=1)) if len(returns)>1 else 0
    dd=values/np.maximum.accumulate(np.r_[capital,values])[1:]-1
    return {'start':nav[0][0],'end':nav[-1][0],'sessions':len(nav),'endNAV':float(values[-1]),'return':float(values[-1]/capital-1),
            'CAGR':float((values[-1]/capital)**(1/years)-1) if years>0 else None,
            'Sharpe':float(np.mean(returns)/sd*np.sqrt(252)) if sd>0 else None,'annualVol':sd*np.sqrt(252),'maxDD':float(-np.min(dd))}

def simulate(assets,fx,cost=.001,start='2017-01-01',capital=100000):
    events=[]
    for symbol,a in assets.items():
        for i,b in enumerate(a['bars']):
            if start<=b['time']<=SPEC['end']:events.extend([(b['openTS'],0,symbol,i),(b['closeTS'],1,symbol,i)])
    events.sort();cash=float(capital);positions={};trades=[];daily={};gross_daily={};fees=turnover=0.;blocks={};candidates=0
    def block(reason):blocks[reason]=blocks.get(reason,0)+1
    def nav():return cash+sum(p['qty']*p['mark'] for p in positions.values())
    def close(symbol,price,stamp,reason):
        nonlocal cash,fees,turnover
        p=positions.pop(symbol);value=p['qty']*price;fee=value*cost;cash+=value-fee;fees+=fee;turnover+=value
        trades.append({**{k:v for k,v in p.items() if k not in ('mark',)},'symbol':symbol,'exitUSD':price,'exitTS':stamp,'exitDate':datetime.fromtimestamp(stamp,timezone.utc).date().isoformat(),'exitReason':reason,'exitFee':fee,'netPnL':value-fee-p['entryValue']-p['entryFee'],'return':(value-fee)/(p['entryValue']+p['entryFee'])-1,'holdingDays':(stamp-p['entryTS'])/86400})
    for stamp,group in groupby(events,key=lambda e:e[0]):
        group=list(group);opens=[e for e in group if e[1]==0];closes=[e for e in group if e[1]==1]
        for _,_,symbol,i in opens:
            a=assets[symbol];b=a['bars'][i];factor=fx.factor(a['currency'],stamp)
            if symbol in positions and factor:
                positions[symbol]['mark']=b['open']*factor
                if b['open']<=positions[symbol]['stop']:close(symbol,b['open']*factor,stamp,'gap_stop')
                elif a['below'].get(i-1):close(symbol,b['open']*factor,stamp,'MA200_next_open')
        pending=[]
        for _,_,symbol,i in opens:
            signal=assets[symbol]['signals'].get(i-1)
            if signal and symbol not in positions:pending.append((signal['score'] or 0,symbol,i,signal))
        pending.sort(key=lambda x:(-x[0],x[1]))
        for _,symbol,i,signal in pending:
            candidates+=1;a=assets[symbol];b=a['bars'][i]
            if signal['signalTS']>=stamp:raise AssertionError('Lookahead signal')
            if stamp-signal['signalTS']>7*86400:block('signal_gap_over_7_days');continue
            factor=fx.factor(a['currency'],stamp)
            if factor is None:block('FX_unavailable');continue
            if b['open']<=signal['stop']:block('gap_invalidated_entry');continue
            price=b['open']*factor;stop=signal['stop']*factor;n=nav();gross=n-cash
            value=min(.005*n/(1-stop/price+2*cost),.05*n/(1+.05*cost),cash/(1+cost),max(0,(.5*n-gross)/(1+.5*cost)))
            if value<1:block('cash_or_gross_cap');continue
            fee=value*cost;cash-=value+fee;fees+=fee;turnover+=value
            positions[symbol]={'qty':value/price,'stop':signal['stop'],'mark':price,'entryUSD':price,'entryNative':b['open'],'entryStopUSD':stop,'entryNAV':n,'entryGrossBefore':gross,'entryValue':value,'entryFee':fee,'entryTS':stamp,'entryDate':b['time'],'signalDate':signal['signalDate'],'signalTS':signal['signalTS'],'patterns':signal['patterns'],'score':signal['score']}
            if cash<-.0001:raise AssertionError('Cash-funded cap violated')
        for _,_,symbol,i in closes:
            if symbol not in positions:continue
            a=assets[symbol];b=a['bars'][i];factor=fx.factor(a['currency'],stamp)
            if factor is None:block('held_FX_mark_unavailable');continue
            if b['low']<=positions[symbol]['stop']:
                # Opening gaps handled at the open. Intraday proceeds are only credited now.
                close(symbol,min(b['open'],positions[symbol]['stop'])*factor,stamp,'daily_low_stop_proceeds_at_close')
            else:positions[symbol]['mark']=b['close']*factor
        day=datetime.fromtimestamp(stamp,timezone.utc).date().isoformat();n=nav();daily[day]=n;gross_daily[day]=(n-cash)/n if n else 0
    return {'daily':sorted(daily.items()),'grossDaily':gross_daily,'trades':trades,'openPositions':[{**p,'symbol':s} for s,p in positions.items()],
            'feesUSD':fees,'turnoverUSD':turnover,'entryCandidates':candidates,'blocked':blocks,'costPerSide':cost}

def evaluate(run,benchmark,capital=100000):
    dates=[b['time'] for b in benchmark['bars'] if SPEC['evaluationStart']<=b['time']<=SPEC['end']]
    nav=dict(run['daily']);selected=[(d,nav[d]) for d in dates if d in nav]
    result=metrics(selected,capital);trades=run['trades'];wins=[t for t in trades if t['netPnL']>0]
    result.update(closedTrades=len(trades),openPositions=len(run['openPositions']),winRate=len(wins)/len(trades) if trades else None,
        avgHoldingDays=float(np.mean([t['holdingDays'] for t in trades])) if trades else None,
        profitFactor=sum(t['netPnL'] for t in wins)/-sum(t['netPnL'] for t in trades if t['netPnL']<0) if any(t['netPnL']<0 for t in trades) else None,
        feesUSD=run['feesUSD'],turnoverTimesInitialNAV=run['turnoverUSD']/capital,
        avgGross=float(np.mean([run['grossDaily'][d] for d,_ in selected])) if selected else 0,maxGross=max(run['grossDaily'].values(),default=0))
    return result,selected

def write_report(out,assets,coverage,runs,benchmark,fxdata,source_hash):
    results={};curves={}
    for label,run in runs.items():results[label],curves[label]=evaluate(run,benchmark)
    bars=[b for b in benchmark['bars'] if SPEC['evaluationStart']<=b['time']<=SPEC['end']]
    entry=bars[0]['open'];spy=[(b['time'],100000/(entry*1.001)*b['close']) for b in bars]
    results['SPY price buy-and-hold']=metrics(spy)
    results['Initial 50% SPY / 50% cash (unrebalanced)']=metrics([(d,50000+.5*v) for d,v in spy])
    baseline=runs['Primary 0.10%/side'];trades=baseline['trades'];by_symbol={};by_pattern={}
    for t in trades:
        row=by_symbol.setdefault(t['symbol'],{'trades':0,'netPnL':0,'wins':0});row['trades']+=1;row['netPnL']+=t['netPnL'];row['wins']+=t['netPnL']>0
        for pattern in t['patterns']:
            row=by_pattern.setdefault(pattern,{'trades':0,'netPnL':0,'wins':0});row['trades']+=1;row['netPnL']+=t['netPnL'];row['wins']+=t['netPnL']>0
    periods={}
    primary=curves['Primary 0.10%/side']
    for year in sorted({d[:4] for d,_ in primary}):
        selected=[(d,v) for d,v in primary if d.startswith(year)];previous=[v for d,v in primary if d<year+'-01-01'];periods[year]=metrics(selected,previous[-1] if previous else 100000)
    unrealized=sum(p['qty']*p['mark']-p['entryValue']-p['entryFee'] for p in baseline['openPositions'])
    residual=results['Primary 0.10%/side']['endNAV']-100000-sum(t['netPnL'] for t in trades)-unrealized
    all_positions=trades+baseline['openPositions']
    assert abs(residual)<1e-5,'Trade/NAV accounting mismatch'
    assert all(p['signalTS']<p['entryTS'] for p in all_positions),'Signal availability mismatch'
    assert all(p['entryValue']<=.05*p['entryNAV']+1e-6 for p in all_positions),'Name cap breach at entry'
    assert all(p['entryGrossBefore']+p['entryValue']<=.5*(p['entryNAV']-p['entryFee'])+1e-6 for p in all_positions),'Gross cap breach at entry'
    assert all(p['qty']*(p['entryUSD']-p['entryStopUSD']+2*.001*p['entryUSD'])<=.005*p['entryNAV']+1e-6 for p in all_positions),'Planned entry risk breach'
    summary={'spec':SPEC,'results':results,'yearly':periods,'perSymbol':by_symbol,'perPatternOverlapping':by_pattern,'coverage':coverage,
             'candidates':baseline['entryCandidates'],'blocked':baseline['blocked'],'closedRealizedPnL':sum(t['netPnL'] for t in trades),
             'openPositions':baseline['openPositions'],'unrealizedNetOfEntryFees':unrealized,'audit':{'accountingResidualUSD':residual,'signalBeforeEntry':True,'nameCapAtEntry':True,'grossCapAtEntry':True,'plannedRiskAtEntry':True},'strategySHA256':source_hash,'generatedAt':datetime.now(timezone.utc).isoformat()}
    dump(out/'summary.json',summary);dump(out/'data-manifest.json',{'assets':[{k:v for k,v in a.items() if k not in ('bars','signals','below')} for a in assets.values()],'FX':{k:v for k,v in fxdata.items() if k!='bars'}})
    for name,rows in [('trades.csv',trades),('daily-nav.csv',[{'date':d,'NAV_USD':v,'gross':baseline['grossDaily'][d]} for d,v in primary])]:
        with (out/name).open('w',newline='',encoding='utf-8-sig') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ['no_records']);writer.writeheader();writer.writerows(rows)
    def pct(v):return 'N/A' if v is None else f'{100*v:.2f}%'
    def num(v):return 'N/A' if v is None else f'{v:.3f}'
    rows=''.join('<tr><td>'+html.escape(k)+'</td>'+''.join('<td>'+f(v.get(field))+'</td>' for field,f in [('CAGR',pct),('Sharpe',num),('annualVol',pct),('maxDD',pct),('return',pct)])+'</tr>' for k,v in results.items())
    years=''.join(f'<tr><td>{k}</td><td>{pct(v["return"])}</td><td>{num(v["Sharpe"])}</td><td>{pct(v["maxDD"])}</td></tr>' for k,v in periods.items())
    top=''.join(f'<tr><td>{html.escape(k)}</td><td>{v["trades"]}</td><td>${v["netPnL"]:,.2f}</td></tr>' for k,v in sorted(by_symbol.items(),key=lambda x:-x[1]['netPnL'])[:15])
    base=results['Primary 0.10%/side']
    body=f'''<!doctype html><html><head><meta charset="utf-8"><title>Felix pattern backtest</title><style>body{{background:#050505;color:#ccc;font:14px/1.7 Consolas,monospace;max-width:1250px;margin:40px auto;padding:20px}}h1,h2{{color:#ffb000}}table{{width:100%;border-collapse:collapse}}td,th{{padding:9px;border-bottom:1px solid #333;text-align:right}}td:first-child,th:first-child{{text-align:left}}th{{background:#153955;color:white}}.warning{{border:1px solid #b97e00;padding:15px}}svg{{width:100%;background:#101010}}a{{color:#60c5ff}}</style></head><body><h1>FELIX / PATTERN STRATEGY BACKTEST</h1><p>{base['start']} — {base['end']} · USD research portfolio · {len(assets)} securities · prices retrieved retrospectively</p><p class="warning">CURRENT-UNIVERSE / SURVIVORSHIP BIAS. The 191-security list was chosen today, not reconstructed historically. This is a screening experiment, not a validated investable edge or a pristine out-of-sample result. No AURORA holdout or trading state was accessed.</p><h2>Performance / zero risk-free rate</h2><table><tr><th>Scenario</th><th>CAGR</th><th>Sharpe</th><th>Volatility</th><th>Max DD</th><th>Total return</th></tr>{rows}</table><p>Closed trades {base['closedTrades']} · open positions {base['openPositions']} · win rate {pct(base['winRate'])} · profit factor {num(base['profitFactor'])} · average holding {num(base['avgHoldingDays'])} calendar days · fees ${base['feesUSD']:,.2f}. Average gross {pct(base['avgGross'])}; maximum gross {pct(base['maxGross'])}. Entry caps can drift with price movements.</p><h2>NAV / $100,000 start</h2>CHART<h2>Calendar review / not independent validation</h2><table><tr><th>Year</th><th>Return</th><th>Sharpe</th><th>Max DD within year</th></tr>{years}</table><h2>Top realized contributors</h2><table><tr><th>Security</th><th>Closed trades</th><th>Net realized P&amp;L</th></tr>{top}</table><h2>Frozen rules</h2><pre>{html.escape(json.dumps(SPEC,indent=2))}</pre><h2>Execution and evidence limitations</h2><ul><li>Signals use only completed historical prefixes. The score ranks simultaneous entries; there is no optimized score threshold.</li><li>Daily stop prices are estimated from OHLC. Adverse opening gaps fill at the worse open; intraday stop cash is released only at session close. Intraday sequence, liquidity and spread variation are unknown.</li><li>Generic standard session closes are used; early-close days are deliberately treated as available later. Orders use actual observed opening timestamps.</li><li>UK prices are converted from GBp/GBP to USD with the latest FX daily observation at least 36 hours old, maximum five days stale. This conservative lag is an approximation, not executable FX.</li><li>Dividends, cash interest, taxes and borrow costs are excluded; long-only. Both SPY and strategy use price returns. SPY pays the primary entry fee; neither open strategy positions nor SPY are force-liquidated at the end.</li><li>No backfilled historical news, fundamentals, creator recommendations or AI sentiment gates. Historical business scores are unavailable.</li><li>Production kill-switch overlays are not included in this approved stop/MA200 rule test. 0.5% planned stop risk is not a guaranteed loss cap.</li><li>No synthetic price bars are created. Holdings are marked at last observed prices between sessions; gaps over seven days quarantine new signals until 220 subsequent observations. Inspect the manifest for IPO histories, missing ranges and source hashes.</li></ul><p><a href="summary.json">Full results JSON</a> · <a href="trades.csv">Trade log CSV</a> · <a href="daily-nav.csv">Daily NAV CSV</a> · <a href="data-manifest.json">Source manifest</a></p></body></html>'''
    values=[v for _,v in primary]+[v for _,v in spy];lo=min(values);hi=max(values);span=hi-lo or 1
    def line(series,color):
        return '<polyline fill="none" stroke="'+color+'" stroke-width="2" points="'+' '.join(f'{40+i/max(1,len(series)-1)*1020:.1f},{290-(v-lo)/span*250:.1f}' for i,(_,v) in enumerate(series))+'"/>'
    chart='<svg viewBox="0 0 1120 330" role="img" aria-label="Strategy and SPY price-return NAV"><text x="40" y="25" fill="#ffb000">Strategy</text><text x="180" y="25" fill="#60c5ff">SPY</text>'+line(primary,'#ffb000')+line(spy,'#60c5ff')+f'<text x="40" y="320" fill="#ccc">{primary[0][0]} to {primary[-1][0]} / range ${lo:,.0f}—${hi:,.0f}</text></svg>'
    (out/'REPORT.html').write_text(body.replace('CHART',chart),encoding='utf-8')
    return summary

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--offline',action='store_true');parser.add_argument('--universe');parser.add_argument('--out',default='outputs/felix-backtest-20261109');args=parser.parse_args()
    out=REPO/args.out;out.mkdir(parents=True,exist_ok=True)
    cache=Path(os.environ.get('LOCALAPPDATA',str(out)))/'MarketBriefDaily/Research/felix-backtest-20261109';cache.mkdir(parents=True,exist_ok=True)
    universe_path=Path(args.universe) if args.universe else out/'universe.json'
    if not universe_path.exists():
        universe_path.write_bytes((REPO/'config/equity-screen-universe.json').read_bytes())
    universe=json.loads(universe_path.read_text(encoding='utf-8'))['items'];coverage=[];assets={};failed=0
    dump(out/'frozen-spec.json',SPEC)
    for index,item in enumerate(universe):
        symbol=item['symbol']
        try:
            data=load_history(symbol,cache,args.offline)
            if data['currency'] not in ('USD','GBP','GBp','GBX'):raise ValueError('Unsupported quote currency')
            if len(data['bars'])<220:raise ValueError('Fewer than 220 completed daily bars')
            assets[symbol]=prepare(data);failed=0
            coverage.append({'symbol':symbol,'status':'included','bars':len(data['bars']),'first':data['bars'][0]['time'],'last':data['bars'][-1]['time'],'signals':len(assets[symbol]['signals']),'gapsOver7Days':len(assets[symbol]['gaps'])})
        except Exception as exc:
            failed+=1;coverage.append({'symbol':symbol,'status':'unavailable','reason':str(exc)[:200]})
            if isinstance(exc,HTTPError) and exc.code in (401,403,429):dump(out/'coverage.json',coverage);raise RuntimeError('Provider restricted requests; stopped without bypass') from exc
            if failed>=3:dump(out/'coverage.json',coverage);raise RuntimeError('Three consecutive source failures; stopping rather than silently excluding the universe')
        if (index+1)%10==0:print(json.dumps({'stage':'history_and_signals','processed':index+1,'total':len(universe),'included':len(assets)}),flush=True)
        if not args.offline:time.sleep(.25)
    dump(out/'coverage.json',coverage);fxdata=load_history('GBPUSD=X',cache,args.offline);fx=FX(fxdata)
    if 'SPY' not in assets:raise ValueError('SPY benchmark unavailable')
    runs={}
    for label,cost in [('Low 0.05%/side',.0005),('Primary 0.10%/side',.001),('High 0.20%/side',.002)]:
        print(json.dumps({'stage':'portfolio_replay','scenario':label}),flush=True);runs[label]=simulate(assets,fx,cost)
    source_hash=hashlib.sha256((Path(__file__).read_bytes()+(REPO/'scripts/hub_felix_scanner.py').read_bytes()+(REPO/'scripts/hub_pattern_score.py').read_bytes()+universe_path.read_bytes()+json.dumps(SPEC,sort_keys=True).encode())).hexdigest()
    summary=write_report(out,assets,coverage,runs,assets['SPY'],fxdata,source_hash)
    print(json.dumps({'report':str(out/'REPORT.html'),'results':summary['results']}),flush=True)

if __name__=='__main__':main()
