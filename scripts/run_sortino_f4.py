import os, io, glob, zipfile, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs'); RAW = os.path.expanduser('~/mnt/i-wa/work/ga-mssr-2020-2026/raw')
COST = {'EURUSD': 1.2, 'GBPUSD': 1.6}; PIPSZ = 0.0001

def load(pair):
    fr = []
    for z in sorted(glob.glob(f'{RAW}/{pair}-*.zip')):
        with zipfile.ZipFile(z) as zf:
            nm = [x for x in zf.namelist() if x.endswith('.csv')][0]
            fr.append(pd.read_csv(io.BytesIO(zf.read(nm)), sep=';', header=None, names=['t', 'o', 'h', 'l', 'c', 'v'], usecols=[0, 1]))
    df = pd.concat(fr); df['t'] = pd.to_datetime(df['t'], format='%Y%m%d %H%M%S').dt.tz_localize('America/New_York', ambiguous='NaT', nonexistent='NaT')
    df = df.dropna(subset=['t']); df['t'] = df['t'].dt.tz_convert('UTC'); return df.drop_duplicates('t').set_index('t')['o'].sort_index()

S = pd.read_pickle(H + '/sortino-study/f12-series.pkl'); gd = S['dates']; gb = S['baseline']
# Gotobi daily return series on a calendar of all weekdays (return on notional at equal weight; 158 = USD/JPY level)
cal = pd.bdate_range('2019-01-02', '2026-10-30')
gser = pd.Series(0.0, index=cal)
for d, v in zip(gd, gb): 
    ts = pd.Timestamp(d)
    if ts in gser.index: gser[ts] += v * 0.01 / 158.0

def leg(px, pair, tz, hh, mm, monthend):
    out = {}
    for d in cal:
        if monthend and (d + pd.offsets.BMonthEnd(0)) != d: continue
        loc = pd.Timestamp(d.year, d.month, d.day, hh, mm).tz_localize(tz, ambiguous='NaT', nonexistent='NaT')
        if loc is pd.NaT: continue
        e = loc.tz_convert('UTC'); x = e + pd.Timedelta(minutes=30)
        if e in px.index and x in px.index:
            gross = (px[x] - px[e]) / PIPSZ  # buy EUR/GBP, bid bars
            out[d] = (gross - COST[pair]) * PIPSZ / px[e]
    return pd.Series(out)

px = {p: load(p) for p in COST}
LEGS = {'EURUSD buy 16:00 London': ('EURUSD', 'Europe/London', 16, 0, False), 'GBPUSD buy 16:00 London': ('GBPUSD', 'Europe/London', 16, 0, False),
        'EURUSD buy 14:15 Frankfurt': ('EURUSD', 'Europe/Berlin', 14, 15, False), 'GBPUSD buy 14:15 Frankfurt': ('GBPUSD', 'Europe/Berlin', 14, 15, False),
        'EURUSD month-end 16:00 London': ('EURUSD', 'Europe/London', 16, 0, True), 'GBPUSD month-end 16:00 London': ('GBPUSD', 'Europe/London', 16, 0, True)}
PER_D = 252.0
yrs = np.array(cal.year); IS = yrs <= 2022; OOS = ~IS
g = gser.to_numpy(); res = {}
print('Gotobi daily: Sortino(252) ALL %.2f IS %.2f OOS %.2f' % (sortino(g, PER_D), sortino(g[IS], PER_D), sortino(g[OOS], PER_D)))
def dstats(x, m): x = x[m]; return {'sortino': sortino(x, PER_D), 'maxdd': maxdd(x) * 100, 'total': float(x.sum() * 100)}
for k, (pair, tz, hh, mm, me) in LEGS.items():
    s = leg(px[pair], pair, tz, hh, mm, me).reindex(cal).fillna(0.0).to_numpy()
    nz = s != 0; gross_mean = None
    corr = float(np.corrcoef(g, s)[0, 1]) if s.std() > 0 else float('nan')
    out = {'trades': int(nz.sum()), 'mean_net_pips': float(s[nz].mean() * 1e4 * 1.1 if nz.any() else 0), 'leg_sortino_IS': sortino(s[IS], PER_D), 'leg_sortino_OOS': sortino(s[OOS], PER_D), 'leg_total_pct': float(s.sum() * 100), 'corr_with_gotobi': corr}
    for w in (0.5, 1.0):
        c = g + w * s
        ps, pdd, lo, hi = paired_p(g[OOS], c[OOS], block=20)
        out[f'combo_w{w}'] = {'IS': dstats(c, IS), 'OOS': dstats(c, OOS), 'ALL': dstats(c, np.ones(len(c), bool)), 'p_sortino_oos': ps, 'p_dd_oos': pdd, 'ci': [lo, hi]}
    res[k] = out
    c = out['combo_w0.5']
    print('%-30s n=%4d legSortino IS %5.2f OOS %5.2f total %+6.1f%% corr %+.3f | combo.5 IS %.2f OOS %.2f ALL %.2f dd %.1f%% pS %.3f pD %.3f' % (k, out['trades'], out['leg_sortino_IS'], out['leg_sortino_OOS'], out['leg_total_pct'], corr, c['IS']['sortino'], c['OOS']['sortino'], c['ALL']['sortino'], c['ALL']['maxdd'], c['p_sortino_oos'], c['p_dd_oos']))
res['gotobi_only'] = {'IS': dstats(g, IS), 'OOS': dstats(g, OOS), 'ALL': dstats(g, np.ones(len(g), bool))}
print('gotobi-only', res['gotobi_only']['ALL'])
json.dump(res, open(H + '/sortino-study/f4-results.json', 'w'), indent=1)
