"""Noise-filtered intraday trend strategy on Nasdaq-100 (rules from the shared document), plus the stress tests from the video.
Usage:  python nas100_trend.py --csv FILE [--fmt mt5|ohlc] [--broker-tz Europe/Athens] [--tick 0.5] [--out DIR]
        python nas100_trend.py --synthetic            (plumbing check on random data, NOT a result)
Data: 1- or 5-minute bars. MT5 export = tab-separated <DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> ... ; 'ohlc' = datetime,open,high,low,close.
Assumptions the document did not fully pin down are parameters (see P). Entry is at the NEXT bar's open (no look-ahead)."""
import argparse, json, os, sys, itertools
import numpy as np, pandas as pd
P=dict(ema=16, ema_lag=3, brk=8, er_n=20, er_min=0.40, atr_n=14, stop_atr=2.0, trail_atr=3.5, noise_days=14,
       t_start='09:40', t_end='15:00', t_flat='15:55', max_per_day=1, slip=0.5, comm=0.0, exit_mode='trail')

def load(path, fmt, tz):
    if fmt=='mt5':
        d=pd.read_csv(path, sep=r'\s+|\t', engine='python', header=0)
        d.columns=[c.strip('<>').lower() for c in d.columns]
        ts=pd.to_datetime(d['date'].astype(str).str.replace('.','-')+' '+d['time'].astype(str))
        d=pd.DataFrame({'open':d['open'],'high':d['high'],'low':d['low'],'close':d['close']}, index=ts)
    else:
        d=pd.read_csv(path); d.columns=[c.lower() for c in d.columns]
        d=d.set_index(pd.to_datetime(d[d.columns[0]]))[['open','high','low','close']]
    d=d.sort_index(); d=d[~d.index.duplicated()]
    d.index=d.index.tz_localize(tz, ambiguous='NaT', nonexistent='shift_forward')
    d=d[d.index.notna()].tz_convert('America/New_York').tz_localize(None)
    return d

def to_m5(d):
    return d.resample('5min',label='left',closed='left').agg({'open':'first','high':'max','low':'min','close':'last'}).dropna()

def prep(d, p):
    d=d.copy(); c=d.close
    d['ema']=c.ewm(span=p['ema'],adjust=False).mean()
    d['ema_l']=d['ema'].shift(p['ema_lag'])
    pc=c.shift(1); tr=pd.concat([d.high-d.low,(d.high-pc).abs(),(d.low-pc).abs()],axis=1).max(axis=1)
    d['atr']=tr.ewm(alpha=1/p['atr_n'],adjust=False).mean()
    d['hh']=d.high.shift(1).rolling(p['brk']).max(); d['ll']=d.low.shift(1).rolling(p['brk']).min()
    n=p['er_n']; d['er']=(c-c.shift(n)).abs()/c.diff().abs().rolling(n).sum()
    d['day']=d.index.normalize(); d['tod']=d.index.strftime('%H:%M')
    rth=d[(d.tod>='09:30')&(d.tod<='15:55')]
    o=rth.groupby('day').open.first(); lastc=rth.groupby('day').close.last(); prevc=lastc.shift(1)
    d['dopen']=d.day.map(o); d['pclose']=d.day.map(prevc)
    d['move']=(d.close/d.dopen-1).abs()
    piv=d[d.tod.between('09:30','15:55')].pivot_table(index='day',columns='tod',values='move')
    sig=piv.rolling(p['noise_days']).mean().shift(1)         # prior sessions only
    d['sigma']=[sig.at[a,b] if (a in sig.index and b in sig.columns) else np.nan for a,b in zip(d.day,d.tod)]
    base_hi=np.maximum(d.dopen,d.pclose); base_lo=np.minimum(d.dopen,d.pclose)
    d['ub']=base_hi*(1+d.sigma); d['lb']=base_lo*(1-d.sigma)
    return d

def trades(d, p, direction=None, rng=None):
    out=[]; 
    for day,g in d.groupby('day'):
        g=g[g.tod.between('09:30','15:55')]
        if len(g)<30: continue
        idx=g.index; a=g.to_dict('list'); n=len(g); i=0; cnt=0
        tod=a['tod']
        while i<n-1 and cnt<p['max_per_day']:
            if not(p['t_start']<=tod[i]<=p['t_end']): i+=1; continue
            c,e,el,hh,ll,er,at,ub,lb=(a[k][i] for k in('close','ema','ema_l','hh','ll','er','atr','ub','lb'))
            if any(np.isnan(x) for x in(c,e,el,hh,ll,er,at,ub,lb)): i+=1; continue
            long_=c>e and e>el and c>hh and er>p['er_min'] and c>ub
            short_=c<e and e<el and c<ll and er>p['er_min'] and c<lb
            if not(long_ or short_): i+=1; continue
            side=1 if long_ else -1
            if direction=='random': side=rng.choice([-1,1])
            entry=a['open'][i+1]; risk=p['stop_atr']*at
            stop=entry-side*risk; best=entry; j=i+1; exit_px=None
            while j<n:
                if tod[j]>=p['t_flat']: exit_px=a['open'][j]; break
                hi,lo=a['high'][j],a['low'][j]
                if side==1:
                    if lo<=stop: exit_px=min(stop,a['open'][j]); break
                    best=max(best,hi)
                    if p['exit_mode']=='trail' and p['trail_atr']: stop=max(stop,best-p['trail_atr']*at)
                else:
                    if hi>=stop: exit_px=max(stop,a['open'][j]); break
                    best=min(best,lo)
                    if p['exit_mode']=='trail' and p['trail_atr']: stop=min(stop,best+p['trail_atr']*at)
                j+=1
            if exit_px is None: exit_px=a['close'][n-1]; j=n-1
            gross=side*(exit_px-entry); cost=2*p['slip']+p['comm']
            out.append((idx[i+1],side,entry,exit_px,risk,gross/risk,(gross-cost)/risk))
            cnt+=1; i=j+1
    return pd.DataFrame(out,columns=['t','side','entry','exit','risk','R_gross','R'])

def stats(t):
    if len(t)==0: return dict(n=0)
    r=t.R.values; eq=np.cumsum(r); dd=(np.maximum.accumulate(eq)-eq).max()
    w=r[r>0].sum(); l=-r[r<0].sum(); yrs=t.groupby(t.t.dt.year).R.sum()
    ts=pd.Series(r,index=t.t); tops=int(max(1,round(0.05*len(r)))); trim=np.sort(r)[:-tops].sum()
    best_high=np.argmax(eq); new_hi=np.flatnonzero(eq>=np.maximum.accumulate(eq)-1e-12)
    return dict(n=len(r),totalR=round(r.sum(),1),mean_R=round(r.mean(),3),pf=round(w/l,2) if l>0 else None,win=round((r>0).mean(),3),
                maxDD_R=round(dd,1),max_losing_streak=int(max((len(list(g)) for k,g in itertools.groupby(r<0) if k),default=0)),
                R_without_top5pct=round(trim,1),by_year={int(k):round(v,1) for k,v in yrs.items()},
                t_stat=round(r.mean()/(r.std(ddof=1)/np.sqrt(len(r))),2) if len(r)>2 else None)

def battery(d0, tag, out):
    res={}; base=prep(d0,P); t=trades(base,P); res['base']=stats(t); t.to_csv(f'{out}/{tag}-trades.csv',index=False)
    # 1 luck: same signals, random direction
    rng=np.random.default_rng(1); rs=[trades(base,P,'random',rng).R.sum() for _ in range(100)]
    res['random_direction_100']=dict(median=round(float(np.median(rs)),1),best=round(float(np.max(rs)),1),
        n_beating_strategy=int(sum(x>=res['base'].get('totalR',0) for x in rs)))
    # 2 overfitting grid
    grid=[]
    for b,er,tr in itertools.product([6,8,10,12],[0.3,0.4,0.5],[None,3.5,4.5]):
        p=dict(P,brk=b,er_min=er,trail_atr=tr); dd=prep(d0,p) if b!=P['brk'] else base
        s=stats(trades(dd,p)); grid.append(dict(brk=b,er=er,trail=tr,totalR=s.get('totalR'),n=s.get('n')))
    res['grid']=dict(combos=len(grid),positive=sum(1 for g in grid if g['totalR'] and g['totalR']>0),worst=min(g['totalR'] or 0 for g in grid),best=max(g['totalR'] or 0 for g in grid))
    # 3 costs: 1 tick slip each side, then 4x
    for k,m in (('cost_1x',1),('cost_4x',4)): res[k]=stats(trades(base,dict(P,slip=P['slip']*m*2)))
    # 4 exit: stop + out at 15:55
    res['exit_stop_only']=stats(trades(base,dict(P,exit_mode='stop_only')))
    # 5 halves
    h=len(t)//2; res['first_half_R']=round(t.R.iloc[:h].sum(),1); res['second_half_R']=round(t.R.iloc[h:].sum(),1)
    return res

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--csv'); ap.add_argument('--fmt',default='mt5'); ap.add_argument('--broker-tz',default='Europe/Athens')
    ap.add_argument('--tick',type=float,default=None); ap.add_argument('--out',default='out'); ap.add_argument('--synthetic',action='store_true'); ap.add_argument('--tag',default='nas100')
    a=ap.parse_args(); os.makedirs(a.out,exist_ok=True)
    if a.synthetic:
        rng=np.random.default_rng(7); days=pd.bdate_range('2020-01-02','2024-12-31'); rows=[]
        px=10000.0
        for d in days:
            tt=pd.date_range(d+pd.Timedelta(hours=4),d+pd.Timedelta(hours=20),freq='5min'); r=rng.normal(0,0.0007,len(tt)); p=px*np.exp(np.cumsum(r)); o=np.r_[px,p[:-1]]
            h=np.maximum(o,p)*(1+abs(rng.normal(0,0.0002,len(tt)))); l=np.minimum(o,p)*(1-abs(rng.normal(0,0.0002,len(tt))))
            rows.append(pd.DataFrame({'open':o,'high':h,'low':l,'close':p},index=tt)); px=p[-1]
        d0=pd.concat(rows)
    else:
        d0=to_m5(load(a.csv,a.fmt,a.broker_tz))
    if a.tick: P['slip']=a.tick
    print('bars',len(d0),d0.index.min(),d0.index.max())
    r=battery(d0,a.tag,a.out); json.dump(r,open(f'{a.out}/{a.tag}-results.json','w'),indent=1,default=str); print(json.dumps(r,indent=1,default=str)[:3500])
