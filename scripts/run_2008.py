"""Gotobi USD/JPY rule on 2008 (HistData one-minute bid). Research only."""
import os, io, zipfile, json, datetime as dt, numpy as np, pandas as pd, jpholiday
from sortino_lib import simulate, sortino, maxdd, blocks
Z = os.path.expanduser('~/mnt/Downloads/HISTDATA_COM_ASCII_USDJPY_M12008.zip'); OUT = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
zf = zipfile.ZipFile(Z); name = [n for n in zf.namelist() if n.endswith('.csv')][0]
raw = pd.read_csv(io.BytesIO(zf.read(name)), sep=';', header=None, names=['t', 'o', 'h', 'l', 'c', 'v'])
stamp = pd.to_datetime(raw['t'], format='%Y%m%d %H%M%S')
print('rows', len(raw), 'first', stamp.min(), 'last', stamp.max(), 'price range %.2f - %.2f' % (raw.l.min(), raw.h.max()), 'bad bars (h<l):', int((raw.h < raw.l).sum()), 'dup stamps:', int(stamp.duplicated().sum()))
print('minutes with a bar per weekday (of ~1440): median', int(stamp.dt.floor('D').value_counts().median()))
# ---- which clock is it? US payrolls (08:30 New York) on first Fridays: look at the label of the biggest 1-minute move
raw['ret'] = (raw.c - raw.o).abs(); raw['stamp'] = stamp
nfp = [dt.date(2008, 4, 4), dt.date(2008, 5, 2), dt.date(2008, 6, 6), dt.date(2008, 8, 1), dt.date(2008, 9, 5), dt.date(2008, 10, 3)]  # summer (US DST) payroll days
win = [dt.date(2008, 1, 4), dt.date(2008, 2, 1), dt.date(2008, 3, 7), dt.date(2008, 11, 7), dt.date(2008, 12, 5)]
def top_label(days):
    m = raw[raw.stamp.dt.date.isin(days)]; m = m[(m.stamp.dt.hour >= 5) & (m.stamp.dt.hour <= 11)]
    g = m.groupby(m.stamp.dt.strftime('%H:%M')).ret.mean().sort_values(ascending=False); return g.head(3).round(3).to_dict()
print('biggest-move stamps on summer payroll days (US DST):', top_label(nfp)); print('biggest-move stamps on winter payroll days:', top_label(win))

# ---- clean minute grid in UTC (New York wall time with DST, confirmed above); missing minutes carry the last price forward
raw['ts'] = stamp.dt.tz_localize('America/New_York', ambiguous='NaT', nonexistent='NaT').dt.tz_convert('UTC').dt.tz_localize(None)
df = raw.dropna(subset=['ts']).drop_duplicates('ts').set_index('ts').sort_index()[['o', 'h', 'l', 'c']]
full = df.reindex(pd.date_range(df.index[0], df.index[-1], freq='min')); real = full.o.notna().to_numpy()
prev = full.c.ffill().shift(1)
for col in ('o', 'h', 'l', 'c'): full[col] = full[col].where(full[col].notna(), prev)
def biz(d): return d.weekday() < 5 and not jpholiday.is_holiday(d) and (d.month, d.day) not in ((12, 31), (1, 1), (1, 2), (1, 3))
def gotobi(year, month):
    last = (dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)).day; out = set()
    for day in (5, 10, 15, 20, 25, 30 if last >= 30 else last):
        d = dt.date(year, month, day)
        while not biz(d): d -= dt.timedelta(days=1)
        out.add(d)
    return out
GOT = set(d for m in range(1, 13) for d in gotobi(2008, m))
days = [d for d in (dt.date(2008, 1, 1) + dt.timedelta(days=i) for i in range(366)) if biz(d) and d >= dt.date(2008, 1, 8)]
W = 570; O, H, L, C, RB = [], [], [], [], []
for d in days:
    t0 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 3, 0) - dt.timedelta(hours=9)); idx = pd.date_range(t0, periods=W, freq='min')
    seg = full.reindex(idx)
    if seg.o.isna().any(): O.append(None); continue
    O.append(seg.o.to_numpy()); H.append(seg.h.to_numpy()); L.append(seg.l.to_numpy()); C.append(seg.c.to_numpy())
    RB.append(real[full.index.get_indexer(idx)][415:450].mean())
keep = [d for d, o in zip(days, O) if o is not None]; O = np.array([o for o in O if o is not None]); H, L, C = map(np.array, (H, L, C)); RB = np.array(RB)
isg = np.array([d in GOT for d in keep])
print('\nGotobi days in 2008:', int(isg.sum()), '| non-Gotobi weekdays:', int((~isg).sum()), '| share of real (non-filled) bars in the 09:55-10:30 window: Gotobi %.0f%%, all %.0f%%' % (RB[isg].mean() * 100, RB.mean() * 100))
# anomaly signature: run-up into 09:55 and fall after, Gotobi vs ordinary days (pips of USD/JPY)
run = (O[:, 415] - O[:, 0]) / 0.01; post = (O[:, 450] - O[:, 415]) / 0.01
for nm, m in (('Gotobi', isg), ('ordinary', ~isg)): print('%-9s mean move 03:00->09:55 %+5.1f pips | 09:55->10:30 %+5.2f pips (n=%d)' % (nm, run[m].mean(), post[m].mean(), m.sum()))
rng = np.random.default_rng(1); a, b = post[isg], post[~isg]
diff = [a[rng.integers(0, len(a), len(a))].mean() - b[rng.integers(0, len(b), len(b))].mean() for _ in range(20000)]
print('Gotobi minus ordinary 09:55->10:30 move: %+.2f pips, 95%% bootstrap interval %.2f to %.2f' % (a.mean() - b.mean(), np.percentile(diff, 2.5), np.percentile(diff, 97.5)))
# the strategy at several all-in costs (stop 12, close 10:30, short at 09:55)
res = {}
K = 0.01 / 110.0   # USD/JPY was about 90-112 in 2008: use 105 for the pip value of notional
K = 0.01 / 105.0
for cost in (1.3, 2.0, 3.0, 4.0):
    out = [simulate(O, H, L, i, stop=12.0, sp=cost) for i in range(len(keep))]
    p = np.array([x for x, _ in out]); how = np.array([h or '' for _, h in out]); g = isg & ~np.isnan(p); x = p[g]
    res[cost] = x
    print('cost %.1f pips: trades %d  mean %+.2f pips  win %.0f%%  stopped %.0f%%  total %+.0f pips  Sortino %.2f  max DD %.0f pips' % (cost, g.sum(), x.mean(), (x > 0).mean() * 100, (how[g] == 'stop').mean() * 100, x.sum(), sortino(x), maxdd(x)))
    po = p[(~isg) & ~np.isnan(p)]; print('            same rule on ordinary days: mean %+.2f pips (n=%d)' % (po.mean(), len(po)))
# account on 2,000 through 2008 (real sequence), plain and convex+throttle variants
def acct(x, L, f, thr):
    eq = pk = 1.0; mdd = 0.0; h = []
    for t, v in enumerate(x):
        dd = 1 - eq / pk; lev = L * (f if (f > 1 and t >= 3 and all(q > 0 for q in h[-3:])) else 1)
        if thr: lev *= 0.25 if dd >= .4 else (0.5 if dd >= .2 else 1)
        eq *= 1 + max(-1.0, lev * v * K); pk = max(pk, eq); mdd = max(mdd, 1 - eq / pk); h.append(v)
    return eq * 2000, mdd * 100
print('\n£2,000 through 2008, trade by trade (pip value at USD/JPY 105):')
for cost in (1.3, 3.0):
    for nm, args in (('75x plain', (75, 1, False)), ('100x plain', (100, 1, False)), ('B: 75x, x2 after 3 wins + throttle', (75, 2, True)), ('A: 100x, x2 after 3 wins + throttle', (100, 2, True))):
        e, d = acct(res[cost], *args); print('  cost %.1f  %-38s final £%7.0f  worst drawdown %.0f%%' % (cost, nm, e, d))
# by quarter for the 1.3-pip case
q = np.array([ (d.month - 1) // 3 + 1 for d in keep])
out = [simulate(O, H, L, i, stop=12.0, sp=1.3)[0] for i in range(len(keep))]; p = np.array(out)
print('\nby quarter (cost 1.3): ', {int(k): (int((isg & (q == k)).sum()), round(float(np.nanmean(p[isg & (q == k)])), 2)) for k in (1, 2, 3, 4)}, '(trades, mean net pips)')
