"""PRE-REGISTERED candidate B (declared before running): classic trend filter on SPY, one parameter fixed at the textbook value.
Rule: at each close, hold SPY next day if close > 200-day simple moving average, else hold cash (0% return, conservative).
Cost 1 bp per side on each switch. Compare to buy-and-hold. Total trials declared across the whole exercise: 3 (S1, S2, B).
Judged on: Sharpe difference, max drawdown, subperiods, bootstrap CI of Sharpe difference, deflated Sharpe, sensitivity (100/150/250 shown, NOT used to choose)."""
import numpy as np, pandas as pd, json
from scipy import stats
rng=np.random.default_rng(7)
P=pd.read_parquet('/mnt/user-data/uploads/themarketbriefdaily5/cache/quant_prices.parquet')['SPY'].dropna()
r=P.pct_change().dropna()
def strat(n,cost=1.0):
    sma=P.rolling(n).mean(); pos=(P>sma).astype(float).shift(1).reindex(r.index).fillna(0)
    sw=pos.diff().abs().fillna(0); return pos*r-sw*cost/1e4, pos
def sh(x): return x.mean()/x.std(ddof=1)*np.sqrt(252)
def cagr(x): return (np.prod(1+x))**(252/len(x))-1
def mdd(x): e=(1+x).cumprod(); return (e/e.cummax()-1).min()
s,pos=strat(200); bh=r.loc[s.index]
start=P.rolling(200).mean().first_valid_index(); s=s.loc[start:]; bh=bh.loc[start:]; pos=pos.loc[start:]
def row(x): return dict(sharpe=round(sh(x),2),cagr_pct=round(cagr(x)*100,1),maxdd_pct=round(mdd(x)*100,1),vol_pct=round(x.std()*np.sqrt(252)*100,1))
res={'period':[str(s.index[0].date()),str(s.index[-1].date())],'trend200':row(s),'buy_hold':row(bh),'time_in_market_pct':round(pos.mean()*100,1),'switches_per_year':round(pos.diff().abs().sum()/(len(s)/252),1)}
for name,(a,b) in {'2007_2012':(2007,2012),'2013_2019':(2013,2019),'2020_2026':(2020,2026)}.items():
    m=(s.index.year>=a)&(s.index.year<=b); res[name]={'trend':row(s[m]),'bh':row(bh[m])}
# paired stationary bootstrap of Sharpe difference and of max-drawdown difference
n=len(s); diffs=[]; dd=[]; blk=20
for _ in range(4000):
    idx=np.empty(n,int); idx[0]=rng.integers(n); jump=rng.random(n)<1/blk; new=rng.integers(0,n,n)
    for i in range(1,n): idx[i]=new[i] if jump[i] else (idx[i-1]+1)%n
    a=s.values[idx]; b=bh.values[idx]; diffs.append(sh(pd.Series(a))-sh(pd.Series(b))); dd.append(mdd(pd.Series(a))-mdd(pd.Series(b)))
res['sharpe_diff']=round(sh(s)-sh(bh),2); res['sharpe_diff_CI95']=[round(x,2) for x in np.percentile(diffs,[2.5,97.5])]; res['sharpe_diff_gt0_prob']=round(float((np.array(diffs)>0).mean()),3)
res['maxdd_improvement_pp_CI95']=[round(x*100,1) for x in np.percentile(dd,[2.5,97.5])]
# Sharpe CI of strategy itself + deflated sharpe (3 trials)
srd=s.mean()/s.std(ddof=1); T=len(s); sk=stats.skew(s); ku=stats.kurtosis(s,fisher=False); N=3
emax=(1-np.euler_gamma)*stats.norm.ppf(1-1/N)+np.euler_gamma*stats.norm.ppf(1-1/(N*np.e)); sr0=emax*np.sqrt(1/T)
res['deflated_sharpe_prob']=round(float(stats.norm.cdf((srd-sr0)*np.sqrt(T-1)/np.sqrt(1-sk*srd+(ku-1)/4*srd**2))),3)
# permutation test of the timing: shuffle position blocks (keep time-in-market), compare mean return
obs=s.mean(); bl=20; perm=[]
for _ in range(3000):
    k=rng.integers(0,len(pos)); posr=np.roll(pos.values,k); perm.append((posr*bh.values).mean())
res['timing_permutation_p_mean_return']=round(float((np.array(perm)>=(pos.values*bh.values).mean()).mean()),3)
res['sensitivity']={str(n):row(strat(n)[0].loc[start:]) for n in (100,150,250)}
json.dump(res,open('quant_results_b.json','w'),indent=1); print(json.dumps(res,indent=1))
