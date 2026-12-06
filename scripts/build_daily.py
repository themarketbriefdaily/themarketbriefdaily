import json,gzip,glob,pandas as pd,numpy as np
rows=[]
for f in sorted(glob.glob('/mnt/user-data/uploads/themarketbriefdaily5/outputs/qqq-1min/QQQ-*.json.gz')): rows+=json.load(gzip.open(f))
d=pd.DataFrame(rows); d.index=pd.to_datetime(d['t'],utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
d=d[~d.index.duplicated()].sort_index()[['o','h','l','c','v']]
d=d[(d.index.strftime('%H:%M')>='09:30')&(d.index.strftime('%H:%M')<='15:59')]
day=d.index.normalize(); out=[]
for k,g in d.groupby(day):
    if len(g)<200: continue                     # drop half days / sparse days
    def px(hhmm,which='c'):                      # last print at or before hh:mm (close of the minute before)
        h=g[g.index<=k+pd.Timedelta(hours=int(hhmm[:2]),minutes=int(hhmm[3:])-1)]
        return h.c.iloc[-1] if len(h) else np.nan
    out.append(dict(day=k,open=g.o.iloc[0],p1000=px('10:00'),p1500=px('15:00'),p1530=px('15:30'),close=g.c.iloc[-1],n=len(g),vol=g.v.sum()))
D=pd.DataFrame(out).set_index('day'); D['pclose']=D.close.shift(1)
D=D.dropna(); D.to_csv('qqq_daily_intraday.csv'); print(D.shape, D.index.min(), D.index.max()); print(D.n.describe().round(0))
