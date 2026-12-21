import sys, math, json, os, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
R=os.path.expanduser("~/mnt/themarketbriefdaily5")
sys.path.insert(0,R+"/quant"); import strategy as S
px=pd.read_parquet(R+"/cache/quant_prices.parquet")
S.load({k:px[k].dropna() for k in px.columns})
A=252
idx,base_ret,mf=S._idx_for("2007-01-01")
W,_,_=S.build_weights(idx,base_ret,line="v5c")
ag=S.asset_returns_gbp(base_ret,idx,mf)
W=S.total_vol_cap(W,ag).shift(1).fillna(0.0)
FEE=float(sys.argv[1]) if len(sys.argv)>1 else 11.6
r=S.backtest(W,ag,fee_bps=FEE); r0=S.backtest(W,ag,fee_bps=0)
spy=ag["ndx1"].reindex(r.index)
r=r[r.index>="2008-01-01"]; spy=spy.reindex(r.index); r0=r0.reindex(r.index)
def sr(x): x=np.asarray(x); return float(x.mean()/x.std(ddof=1)*math.sqrt(A))
def mdd(x): n=np.cumprod(1+np.asarray(x)); return float((n/np.maximum.accumulate(n)-1).min())
def cagr(x): x=np.asarray(x); return float(np.prod(1+x)**(A/len(x))-1)
def st(a,b):
    return dict(cagr=cagr(a),vol=float(np.std(a,ddof=1)*math.sqrt(A)),sharpe=sr(a),mdd=mdd(a),
                b_cagr=cagr(b),b_vol=float(np.std(b,ddof=1)*math.sqrt(A)),b_sharpe=sr(b),b_mdd=mdd(b))
out={"start":str(r.index[0].date()),"end":str(r.index[-1].date()),"n":len(r)}
out["all"]=st(r.values,spy.values)
for k,y in (("10y",10),("5y",5),("3y",3)):
    s=r.index[-1]-pd.DateOffset(years=y); m=r.index>s
    out[k]=st(r.values[m],spy.values[m])
# turnover / cost
Wv=W.to_numpy(); prev=np.zeros(Wv.shape[1]); to=0
for w in Wv:
    t=np.where(np.abs(w-prev)>0.05,w,prev); to+=np.abs(t-prev).sum(); prev=t
yrs=len(W)/A; out["turnover_per_yr"]=float(to/yrs)
out["cost_drag_pa"]=float(cagr(r0.values)-cagr(r.values))
# weekly nav series
nav=(1+r).cumprod(); bn=(1+spy).cumprod()
wk=nav.resample("W-FRI").last().dropna(); bw=bn.reindex(wk.index)
out["weekly"]={"d":[str(d.date()) for d in wk.index],"v":[round(float(x),4) for x in wk],"b":[round(float(x),4) for x in bw]}
dd=(nav/nav.cummax()-1).resample("W-FRI").min(); bd=(bn/bn.cummax()-1).resample("W-FRI").min()
out["dd"]={"v":[round(float(x),4) for x in dd.reindex(wk.index)],"b":[round(float(x),4) for x in bd.reindex(wk.index)]}
# calendar years
cy=[]; 
for y in sorted(set(r.index.year)):
    m=r.index.year==y; cy.append(dict(y=int(y),v=float(np.prod(1+r.values[m])-1),b=float(np.prod(1+spy.values[m])-1),partial=bool(y==r.index[-1].year)))
out["years"]=cy
# rolling 3y sharpe monthly
rs=[];ds=[]
for i in range(A*3,len(r),21):
    rs.append(sr(r.values[i-A*3:i])); ds.append(str(r.index[i].date()))
out["roll"]={"d":ds,"v":[round(x,3) for x in rs],"b":[round(sr(spy.values[i-A*3:i]),3) for i in range(A*3,len(r),21)]}
# drawdown episodes (top5 strategy)
d=(nav/nav.cummax()-1).values; ep=[];i=0;ix=r.index
while i<len(d):
    if d[i]<0:
        j=i
        while j<len(d) and d[j]<0: j+=1
        seg=d[i:j]; k=int(seg.argmin())+i
        ep.append(dict(peak=str(ix[max(i-1,0)].date()),trough=str(ix[k].date()),rec=str(ix[min(j,len(d)-1)].date()) if j<len(d) else None,depth=float(d[k]),bdepth=float((bn.iloc[i:j]/bn.cummax().iloc[i:j]-1).min())))
        i=j
    else:i+=1
out["episodes"]=sorted(ep,key=lambda e:e["depth"])[:6]
json.dump(out,open(R+"/_build-v2/data/audited.json","w"))
print(json.dumps({k:out[k] for k in ("start","end","n","all","10y","5y","3y","turnover_per_yr","cost_drag_pa")},indent=1))
print(out["episodes"][:3]); print([ (c["y"],round(c["v"]*100,1),round(c["b"]*100,1)) for c in cy])
