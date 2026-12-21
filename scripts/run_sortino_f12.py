import os, json, datetime as dt, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs')
O_, H_, L_, C_, dates = load_windows(H + '/gotobi-params/windows.npz')
n = len(dates); yrs = np.array([d.year for d in dates]); dow = np.array([d.weekday() for d in dates])
dom = np.array([d.day for d in dates])
daily = pd.read_csv(os.path.expanduser('~/mnt/i-wa/work/forex-significance-2026-10-22/daily-cache/USDJPY.csv'), parse_dates=['date'])
daily = daily[daily.usable].reset_index(drop=True)
daily['rng'] = (daily.high - daily.low) / daily.close; daily['ret'] = daily.close.pct_change()
daily['rank'] = daily.rng.rolling(250, min_periods=60).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True)
# entry 09:55 JST = 19:55/20:55 New York on date D-1, so that NY day is unfinished: use rows with date <= D-2 only
def prior(d):
    cut = pd.Timestamp(d) - pd.Timedelta(days=2)
    r = daily[daily.date <= cut]
    return r.iloc[-1] if len(r) else None
pr = [prior(d) for d in dates]
prng = np.array([p['rank'] if p is not None else np.nan for p in pr]); pret = np.array([p['ret'] if p is not None else np.nan for p in pr])
ovn = np.array([(O_[i, 410] - O_[i, 0]) / PIP if not (np.isnan(O_[i, 410]) or np.isnan(O_[i, 0])) else np.nan for i in range(n)])

def series(**kw):
    r = [simulate(O_, H_, L_, i, **kw) for i in range(n)]
    return np.array([a for a, _ in r]), [b for _, b in r]
base_p, base_how = series()
base = np.nan_to_num(base_p)
print('baseline trades', int((~np.isnan(base_p)).sum()), 'mean', np.nanmean(base_p).round(3), 'win', np.nanmean(base_p > 0).round(3))

# ---- loss anatomy
how = np.array([h or 'none' for h in base_how])
an = {'exit_counts': {k: int((how == k).sum()) for k in set(how)},
      'stop_share_of_trades': float((how == 'stop').mean()),
      'mean_pips_by_exit': {k: float(np.nanmean(base_p[how == k])) for k in set(how) if k != 'none'}}
dd2 = base[base < 0] ** 2
an['downside_dev_share_from_stops'] = float((base[how == 'stop'] ** 2).sum() / dd2.sum())
an['by_dow'] = {int(d): {'n': int((dow == d).sum()), 'mean': float(np.nanmean(base_p[dow == d])), 'stop_rate': float((how[dow == d] == 'stop').mean())} for d in range(5) if (dow == d).any()}
an['by_year'] = {int(y): {'n': int((yrs == y).sum()), 'mean': float(np.nanmean(base_p[yrs == y])), 'sortino': sortino(base[yrs == y]), 'maxdd_pips': maxdd(base[yrs == y])} for y in sorted(set(yrs))}
ok = ~np.isnan(ovn)
for nm, m in [('overnight_up>10', ovn > 10), ('overnight_dn<-10', ovn < -10), ('overnight_flat', (ovn >= -10) & (ovn <= 10))]:
    an[nm] = {'n': int(m.sum()), 'mean': float(np.nanmean(base_p[m])), 'stop_rate': float((how[m] == 'stop').mean())}
prev_stop = np.r_[False, (how[:-1] == 'stop')]
an['after_stop'] = {'n': int(prev_stop.sum()), 'mean': float(np.nanmean(base_p[prev_stop])), 'stop_rate': float((how[prev_stop] == 'stop').mean())}
an['after_nonstop'] = {'mean': float(np.nanmean(base_p[~prev_stop])), 'stop_rate': float((how[~prev_stop] == 'stop').mean())}
# worst drawdown episode
c = np.cumsum(base); pk = np.maximum.accumulate(c); ddv = pk - c; j = int(ddv.argmax()); i0 = int(c[:j + 1].argmax())
an['worst_dd'] = {'pips': float(ddv[j]), 'peak': str(dates[i0]), 'trough': str(dates[j]), 'trades': j - i0}
# longest streaks of stops
run = best = 0
for h in how:
    run = run + 1 if h == 'stop' else 0; best = max(best, run)
an['max_consecutive_stops'] = best
print(json.dumps(an, indent=1))

# ---- variants
V = {}
for s in (8, 10, 15, 20): V[f'stop {s}'] = series(stop=s)[0]
for t in (10, 15, 20, 30): V[f'take-profit {t}'] = series(tp=t)[0]
V['time exit 10:15'] = series(x=435)[0]; V['time exit 11:00'] = series(x=480)[0]
V['breakeven after +6'] = series(be=6)[0]; V['breakeven after +10'] = series(be=10)[0]
V['trail 8'] = series(trail=8)[0]; V['trail 12'] = series(trail=12)[0]
def skip(mask):
    v = base_p.copy(); v[mask] = np.nan; return v
fri1 = (dow == 4) & (dom <= 7)
V['skip Mondays'] = skip(dow == 0); V['skip Fridays'] = skip(dow == 4)
V['skip prior-day range top third'] = skip(np.nan_to_num(prng) > 2 / 3)
V['skip overnight > +10'] = skip(np.nan_to_num(ovn) > 10); V['skip overnight < -10'] = skip(np.nan_to_num(ovn) < -10)
V['skip after stop'] = skip(prev_stop)
V['skip prior-day move beyond 0.8%'] = skip(np.abs(np.nan_to_num(pret)) > 0.008)
V['skip first-Friday payrolls'] = skip(fri1)

IS = yrs <= 2022; OOS = ~IS
res = {}
def stats(x, m):
    x = x[m]; return {'sortino': sortino(x), 'maxdd': maxdd(x), 'total': float(x.sum()), 'n': int((x != 0).sum())}
for k, vp in V.items():
    v = np.nan_to_num(vp)
    # walk-forward 2021-2026: use variant in year Y only if its Sortino on prior years beats baseline's
    wf = base.copy()
    for Y in range(2021, 2027):
        pm = yrs < Y
        if sortino(v[pm]) > sortino(base[pm]): wf[yrs == Y] = v[yrs == Y]
    wm = yrs >= 2021
    ps, pdd, lo, hi = paired_p(base[OOS], v[OOS])
    res[k] = {'IS': stats(v, IS), 'OOS': stats(v, OOS), 'ALL': stats(v, np.ones(n, bool)),
              'p_sortino_oos': ps, 'p_dd_oos': pdd, 'ci_sortino_diff_oos': [lo, hi],
              'wf_sortino': sortino(wf[wm]), 'base_wf_sortino': sortino(base[wm])}
res['baseline'] = {'IS': stats(base, IS), 'OOS': stats(base, OOS), 'ALL': stats(base, np.ones(n, bool))}
pd.to_pickle({k: np.nan_to_num(v) for k, v in V.items()} | {'baseline': base, 'dates': dates}, H + '/sortino-study/f12-series.pkl')
json.dump({'anatomy': an, 'results': res}, open(H + '/sortino-study/f12-results.json', 'w'), indent=1)
b = res['baseline']
print('BASE  IS %.2f OOS %.2f ALL %.2f  dd %.0f total %.0f' % (b['IS']['sortino'], b['OOS']['sortino'], b['ALL']['sortino'], b['ALL']['maxdd'], b['ALL']['total']))
for k, r in res.items():
    if k == 'baseline': continue
    print('%-34s IS %5.2f OOS %5.2f ALL %5.2f dd %4.0f tot %5.0f pS %.3f pD %.3f wf %5.2f/%5.2f' % (k, r['IS']['sortino'], r['OOS']['sortino'], r['ALL']['sortino'], r['ALL']['maxdd'], r['ALL']['total'], r['p_sortino_oos'], r['p_dd_oos'], r['wf_sortino'], r['base_wf_sortino']))
