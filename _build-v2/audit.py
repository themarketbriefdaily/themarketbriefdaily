import sys,math,json,warnings;warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
sys.path.insert(0,"/mnt/user-data/uploads/themarketbriefdaily5/quant");import strategy as S
px=pd.read_parquet("/mnt/user-data/uploads/themarketbriefdaily5/cache/quant_prices.parquet");S.load({k:px[k].dropna() for k in px.columns})
A=252
idx,br,mf=S._idx_for("2007-01-01");W0,_,_=S.build_weights(idx,br,line="v5c");ag=S.asset_returns_gbp(br,idx,mf);W0=S.total_vol_cap(W0,ag)
def run(lag,fee):
    W=W0.shift(lag).fillna(0.0) if lag else W0
    r=S.backtest(W,ag,fee_bps=fee);return r[r.index>="2008-01-01"]
sr=lambda x:float(x.mean()/x.std(ddof=1)*math.sqrt(A))
cg=lambda x:float(np.prod(1+x.values)**(A/len(x))-1)
out={}
for k,(l,f) in {"pub":(0,0),"lag":(1,0),"cost":(1,11.6)}.items():
    r=run(l,f);out[k]=dict(sharpe=sr(r),cagr=cg(r))
print(json.dumps(out,indent=1));json.dump(out,open("/tmp/audit.json","w"))
