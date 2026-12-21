"""PRE-REGISTERED (written before looking at results):
Hypothesis (Gao, Han, Li, Zhou 2018 'intraday momentum'): the direction of the first-half-hour return (prior close -> 10:00) and of the
12th half hour (15:00 -> 15:30) predicts the return of the last half hour (15:30 -> 16:00).
Rule: S = r1 + r12 ; long QQQ 15:30->16:00 if S>0, short if S<0. One round trip a day. No free parameters, no thresholds.
Trials declared: 2 (V1 = r1 only, V2 = r1 + r12). Primary = V2. Costs tested at 0.5/1/2 bp per side. Windows: 2016-19, 2020-22, 2023-26."""
import numpy as np, pandas as pd, json
from scipy import stats
rng=np.random.default_rng(42)
D=pd.read_csv('qqq_daily_intraday.csv',parse_dates=['day'],index_col='day')
D['r1']=D.p1000/D.pclose-1; D['r12']=D.p1530/D.p1500-1; D['rl']=D.close/D.p1530-1
D['S1']=D.r1; D['S2']=D.r1+D.r12
def nw_t(x,y,lags=5):
    X=np.c_[np.ones(len(x)),x]; b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b; n=len(y)
    Xe=X*e[:,None]; S=Xe.T@Xe/n
    for l in range(1,lags+1):
        w=1-l/(lags+1); G=Xe[l:].T@Xe[:-l]/n; S+=w*(G+G.T)
    A=np.linalg.inv(X.T@X/n); V=A@S@A/n; se=np.sqrt(np.diag(V)); r2=1-e.var()/y.var()
    return b[1],b[1]/se[1],r2
def sharpe(r): return r.mean()/r.std(ddof=1)*np.sqrt(252)
def stat_boot(r,B=5000,block=10):
    n=len(r); out=[]; p=1/block
    for _ in range(B):
        idx=np.empty(n,int); idx[0]=rng.integers(n)
        jump=rng.random(n)<p; new=rng.integers(0,n,n)
        for i in range(1,n): idx[i]=new[i] if jump[i] else (idx[i-1]+1)%n
        out.append(sharpe(r[idx]))
    return np.percentile(out,[2.5,97.5])
def dsr(r,n_trials=2):
    sr=r.mean()/r.std(ddof=1); T=len(r); sk=stats.skew(r); ku=stats.kurtosis(r,fisher=False)
    emax=(1-np.euler_gamma)*stats.norm.ppf(1-1/n_trials)+np.euler_gamma*stats.norm.ppf(1-1/(n_trials*np.e)) if n_trials>1 else 0
    sr0=emax*np.sqrt(1/T)   # trials' SR variance approx 1/T
    z=(sr-sr0)*np.sqrt(T-1)/np.sqrt(1-sk*sr+(ku-1)/4*sr**2); return stats.norm.cdf(z)
res={}
periods={'all':(2016,2026),'2016_2019':(2016,2019),'2020_2022':(2020,2022),'2023_2026':(2023,2026)}
for name,(a,b) in periods.items():
    d=D[(D.index.year>=a)&(D.index.year<=b)]; R={'days':len(d)}
    for v in ('S1','S2'):
        beta,t,r2=nw_t(d[v].values,d.rl.values); R[v+'_beta']=round(beta,3); R[v+'_NW_t']=round(t,2); R[v+'_R2pct']=round(r2*100,2)
    pos=np.sign(d.S2)*d.rl; R['hit_rate']=round(float((pos>0).mean()),3); R['binom_p']=round(float(stats.binomtest(int((pos>0).sum()),len(pos),0.5).pvalue),4)
    R['gross_bp_per_trade']=round(pos.mean()*1e4,2); R['avg_abs_last30_move_bp']=round(d.rl.abs().mean()*1e4,1)
    res[name]=R
d=D.copy(); gross=(np.sign(d.S2)*d.rl)
# permutation test (shuffle which day's last-30 return pairs with which signal)
obs=gross.mean(); perm=np.array([ (np.sign(d.S2.values)*rng.permutation(d.rl.values)).mean() for _ in range(20000)])
res['permutation_p_gross']=round(float((perm>=obs).mean()),4)
# costs
for c in (0,0.5,1,2):
    net=gross-2*c/1e4; r={'avg_bp':round(net.mean()*1e4,2),'sharpe':round(sharpe(net),2),'t':round(float(net.mean()/net.std(ddof=1)*np.sqrt(len(net))),2),
        'ann_return_pct_unlev':round(float(net.mean()*252*100),1),'maxdd_pct':round(float(((1+net).cumprod()/(1+net).cumprod().cummax()-1).min()*100),1)}
    res[f'cost_{c}bp']=r
res['breakeven_bp_per_side']=round(float(gross.mean()*1e4/2),2)
g=gross.values; res['gross_sharpe_CI95']=[round(x,2) for x in stat_boot(g)]; 
net1=(gross-2/1e4).values; res['net1bp_sharpe_CI95']=[round(x,2) for x in stat_boot(net1)]
res['deflated_sharpe_prob_gross']=round(float(dsr(g,2)),3); res['deflated_sharpe_prob_net1bp']=round(float(dsr(net1,2)),3)
# placebo: same rule applied to a window where no effect should exist (15:00->15:30 predicted by r1 alone)
pl=D.r12; b,t,r2=nw_t(D.r1.values,pl.values); res['placebo_r1_to_r12_NW_t']=round(t,2)
# unconditional drift of last 30 min
res['last30_unconditional_bp']=round(float(D.rl.mean()*1e4),2)
# volatility context: regression strongest when previous-day vol high? (descriptive only, not traded)
json.dump(res,open('quant_results.json','w'),indent=1); print(json.dumps(res,indent=1))
pd.DataFrame({'gross':gross}).to_csv('quant_gross.csv')
