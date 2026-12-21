"""Parameter study for the Gotobi USD/JPY rule. Research only: no orders, no broker.
Same data, clock, costs and stop logic as backtest_gotobi.py (HistData one-minute BID bars, New York wall time with DST,
all-in cost 1.3 pips: buy back at the ask, stop triggers on bid high + spread). Short USD/JPY on Gotobi days.
Grid (all reported, none hidden): entry time, exit time, stop, run-up filter, Monday exclusion.
Selection uses 2019-2022 only; 2023-2026 is never used to choose. Also an expanding-window walk-forward.
    python gotobi_params.py RAW_DIR OUT_DIR
"""
import sys, zipfile, io, json, datetime as dt, itertools
from pathlib import Path
import numpy as np, pandas as pd, jpholiday

RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
PIP = 0.01; SPREAD = 1.3
CACHE = OUT / 'windows.npz'
W = 570   # minutes from 03:00 to 12:30 Tokyo


def biz(d):
    return d.weekday() < 5 and not jpholiday.is_holiday(d) and (d.month, d.day) not in ((12, 31), (1, 1), (1, 2), (1, 3))


def gotobi(year, month):
    last = (dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)).day
    out = set()
    for day in (5, 10, 15, 20, 25, 30 if last >= 30 else last):
        d = dt.date(year, month, day)
        while not biz(d): d -= dt.timedelta(days=1)
        out.add(d)
    return out


def load():
    frames = []
    for z in sorted(RAW.glob('USDJPY-*.zip')):
        with zipfile.ZipFile(z) as zf:
            name = next(n for n in zf.namelist() if n.endswith('.csv') or n.endswith('.txt'))
            frames.append(pd.read_csv(io.BytesIO(zf.read(name)), sep=';', header=None, names=['t', 'o', 'h', 'l', 'c', 'v']))
    df = pd.concat(frames).drop_duplicates('t')
    ts = pd.to_datetime(df['t'], format='%Y%m%d %H%M%S').dt.tz_localize('America/New_York', ambiguous='NaT', nonexistent='NaT')
    df['ts'] = ts.dt.tz_convert('UTC').dt.tz_localize(None)
    df = df.dropna(subset=['ts']).set_index('ts').sort_index()
    return df[~df.index.duplicated()]


if CACHE.exists():
    z = np.load(CACHE, allow_pickle=True)
    O, H, L, C = z['O'], z['H'], z['L'], z['C']; dates = np.array([dt.date.fromisoformat(s) for s in z['dates']])
else:
    df = load()
    first, last = df.index[0].date(), df.index[-1].date()
    days = sorted(d for y in range(first.year, last.year + 1) for m in range(1, 13) for d in gotobi(y, m) if first + dt.timedelta(days=5) < d < last)
    O, H, L, C, keep = [], [], [], [], []
    for d in days:
        t0 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 3, 0) - dt.timedelta(hours=9))   # 03:00 JST in UTC
        idx = pd.date_range(t0, periods=W, freq='min')
        seg = df.reindex(idx)
        if seg['o'].notna().sum() < 300: continue
        O.append(seg['o'].to_numpy()); H.append(seg['h'].to_numpy()); L.append(seg['l'].to_numpy()); C.append(seg['c'].to_numpy()); keep.append(d)
    O, H, L, C = map(np.array, (O, H, L, C)); dates = np.array(keep)
    np.savez(CACHE, O=O, H=H, L=L, C=C, dates=np.array([d.isoformat() for d in dates]))
n = len(dates); wd = np.array([d.weekday() for d in dates]); yr = np.array([d.year for d in dates]); AR = np.arange(n)


def evaluate(e, x, stop, ref, nomon):
    """Short at the open of minute e, close at the open of minute x (minutes from 03:00 JST). Returns mask and net pips."""
    entry = O[:, e]; ok = ~np.isnan(entry) & ~np.isnan(O[:, x])
    if ref is not None: ok &= ~np.isnan(O[:, ref]) & (C[:, e - 1] > O[:, ref])        # price rose into the entry since `ref`
    if nomon: ok &= wd != 0
    out = (entry - (O[:, x] + SPREAD * PIP)) / PIP
    if stop is not None:
        lvl = entry + stop * PIP
        hit = (H[:, e:x] + SPREAD * PIP) >= lvl[:, None]
        anyhit = hit.any(1); f = hit.argmax(1)
        bo = O[AR, e + f] + SPREAD * PIP
        px = np.where(bo >= lvl, bo, lvl)
        out = np.where(anyhit, (entry - px) / PIP, out)
    return ok, out


def stats(v):
    k = len(v)
    if k < 5: return dict(n=k, mean=float('nan'), t=float('nan'), win=float('nan'))
    s = v.std(ddof=1)
    return dict(n=k, mean=float(v.mean()), t=float(v.mean() / (s / np.sqrt(k))) if s > 0 else float('nan'), win=float((v > 0).mean()))


ENT = {'09:50': 410, '09:55': 415, '10:00': 420, '10:05': 425}
EXT = {'10:15': 435, '10:30': 450, '11:00': 480, '11:30': 510, '12:00': 540}
STP = {'none': None, '8': 8, '12': 12, '20': 20, '30': 30}
REF = {'none': None, 'rose since 03:00': 0, 'rose since 08:00': 300, 'rose since 09:00': 360}
MON = {'all days': False, 'no Mondays': True}
grid = {}
for (en, e), (xn, x), (sn, s), (rn, r), (mn, m) in itertools.product(ENT.items(), EXT.items(), STP.items(), REF.items(), MON.items()):
    ok, v = evaluate(e, x, s, r, m)
    grid[(en, xn, sn, rn, mn)] = (ok, v)
DEF = ('09:55', '10:30', '12', 'none', 'all days')
ok, v = grid[DEF]
print('days', n, '| default rule: trades', int(ok.sum()), 'mean net pips', round(float(v[ok].mean()), 3), '(earlier backtest at this cost: 1.65)')
assert abs(float(v[ok].mean()) - 1.65) < 0.1, 'default does not reproduce the earlier backtest: stop'

IS = yr <= 2022; OS = yr >= 2023
rows = []
for k, (ok, v) in grid.items():
    a = stats(v[ok & IS]); b = stats(v[ok & OS])
    rows.append(dict(params=k, is_n=a['n'], is_mean=a['mean'], is_t=a['t'], os_n=b['n'], os_mean=b['mean'], os_t=b['t'], os_win=b['win']))
R = pd.DataFrame(rows)
Rv = R[R.is_n >= 60].copy(); Rv['is_rank'] = Rv['is_t'].rank(ascending=False)
dflt = Rv[Rv.params == DEF].iloc[0]
top = Rv.sort_values('is_t', ascending=False).head(10)
print('\nGrid:', len(R), 'combinations,', len(Rv), 'with >=60 in-sample trades')
print('DEFAULT in-sample: mean %.2f t %.2f rank %d of %d | out-of-sample: n %d mean %.2f t %.2f' % (dflt.is_mean, dflt.is_t, dflt.is_rank, len(Rv), dflt.os_n, dflt.os_mean, dflt.os_t))
print('\nTOP 10 by in-sample t (2019-2022) and what they did in 2023-2026:')
for _, r in top.iterrows():
    print('  %-62s IS n %3d mean %5.2f t %4.2f | OOS n %3d mean %5.2f t %5.2f' % (' / '.join(r.params), r.is_n, r.is_mean, r.is_t, r.os_n, r.os_mean, r.os_t))
print('\nSelected winner IS->OOS: %.2f -> %.2f pips; default IS->OOS: %.2f -> %.2f' % (top.iloc[0].is_mean, top.iloc[0].os_mean, dflt.is_mean, dflt.os_mean))
c = Rv[['is_mean', 'os_mean']].dropna().corr().iloc[0, 1]
print('Correlation of in-sample mean with out-of-sample mean across all combos: %.2f' % c)
Rv['dec'] = pd.qcut(Rv.is_t.rank(method='first'), 10, labels=False)
print('Average OOS mean pips by in-sample decile (0=worst .. 9=best):', [round(float(x), 2) for x in Rv.groupby('dec').os_mean.mean()])
print('Share of top-decile IS combos whose OOS mean beats the default OOS mean: %.0f%%' % (100 * (Rv[Rv.dec == 9].os_mean > dflt.os_mean).mean()))

# marginal effect of each setting (average over all other settings), IS and OOS
names = ['entry', 'exit', 'stop', 'filter', 'mondays']
marg = {}
print('\nAverage net pips per trade by single setting (IS 2019-22 | OOS 2023-26):')
for i, nm in enumerate(names):
    g = Rv.assign(level=[p[i] for p in Rv.params]).groupby('level')[['is_mean', 'os_mean']].mean()
    marg[nm] = g.round(3).to_dict('index')
    print(' ', nm, {k: (round(a, 2), round(b, 2)) for k, (a, b) in g.iterrows()})

# expanding-window walk-forward: pick the best in-sample t-stat before each year, trade that year
wf_sel, wf_def = [], []
for Y in range(2021, 2027):
    best, bt = None, -9
    for k, (ok, v) in grid.items():
        m = ok & (yr < Y); s = stats(v[m])
        if s['n'] >= 40 and s['t'] > bt: bt, best = s['t'], k
    ok, v = grid[best]; sel = v[ok & (yr == Y)]; wf_sel += list(sel)
    ok2, v2 = grid[DEF]; d2 = v2[ok2 & (yr == Y)]; wf_def += list(d2)
    print('  walk-forward %d: chose %s -> %d trades, %.2f pips/trade | default %d trades, %.2f' % (Y, ' / '.join(best), len(sel), np.mean(sel) if len(sel) else float('nan'), len(d2), np.mean(d2) if len(d2) else float('nan')))
a, b = stats(np.array(wf_sel)), stats(np.array(wf_def))
print('WALK-FORWARD 2021-2026  optimised each year: n %d mean %.2f t %.2f win %.2f | default rule: n %d mean %.2f t %.2f win %.2f' % (a['n'], a['mean'], a['t'], a['win'], b['n'], b['mean'], b['t'], b['win']))
json.dump({'default': DEF, 'combos': len(R), 'top10': [{**{k: v for k, v in r.items() if k != 'params'}, 'params': list(r.params)} for _, r in top.iterrows()],
           'walkforward': {'optimised': a, 'default': b}, 'marginals': marg}, open(OUT / 'params-results.json', 'w'), indent=1, default=str)
