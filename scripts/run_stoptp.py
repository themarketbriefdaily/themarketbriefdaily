import os, time, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs'); O_, H_, L_, C_, dates = load_windows(H + '/gotobi-params/windows.npz')
yrs = np.array([d.year for d in dates]); n = len(dates); K = 0.01 / 158.0
STOPS = [6, 8, 10, 12, 14, 16, 20, 25, 30, None]; TPS = [None, 10, 15, 20, 30, 40, 50]
def growth(x, L=75.0):
    e = 1.0; pk = 1.0; mdd = 0.0
    for v in x:
        e *= 1 + max(-1.0, L * v * K); pk = max(pk, e); mdd = max(mdd, 1 - e / pk)
    return float(np.log(max(e, 1e-9))), mdd
R = {}; t0 = time.time()
for s in STOPS:
    for tp in TPS:
        res = [simulate(O_, H_, L_, i, stop=(s if s else 1000.0), tp=tp) for i in range(n)]
        p = np.array([a for a, _ in res]); how = np.array([b or '' for _, b in res]); ok = ~np.isnan(p)
        R[(s, tp)] = (p, how, ok)
print('sims done %.0fs' % (time.time() - t0))
pd.to_pickle(R, H + '/sortino-study/stoptp-sims.pkl')
IS = yrs <= 2022; OOS = ~IS
def stats(p, how, ok, m, slip=0.0):
    x = np.where(ok, p - slip * (how == 'stop'), 0.0)[m]; g, d = growth(x[ok[m]]); return g, d, sortino(x), float(np.nansum(x)), float(x[ok[m]].mean())
tab = {}
for k, (p, how, ok) in R.items():
    tab[k] = {'IS': stats(p, how, ok, IS), 'OOS': stats(p, how, ok, OOS), 'ALL': stats(p, how, ok, np.ones(n, bool)), 'OOS_slip': stats(p, how, ok, OOS, 1.0), 'IS_slip': stats(p, how, ok, IS, 1.0), 'stoprate': float((how[ok] == 'stop').mean())}
def grid(key, idx=0):
    print('rows = stop, cols = take-profit', ['none' if t is None else t for t in TPS])
    for s in STOPS: print('%5s ' % (s or 'none'), ' '.join('%6.2f' % tab[(s, tp)][key][idx] for tp in TPS))
print('\nlog growth at 75x, 2019-22 (in sample)'); grid('IS')
print('\nlog growth at 75x, 2023-26 (out of sample)'); grid('OOS')
print('\nOOS growth with 1 extra pip of stop slippage'); grid('OOS_slip')
print('\nmax drawdown % at 75x, full history'); 
for s in STOPS: print('%5s ' % (s or 'none'), ' '.join('%5.0f%%' % (tab[(s, tp)]['ALL'][1] * 100) for tp in TPS))
print('\nstop-hit rate %'); 
for s in STOPS: print('%5s ' % (s or 'none'), ' '.join('%5.0f%%' % (tab[(s, tp)]['stoprate'] * 100) for tp in TPS))
best = max(tab, key=lambda k: tab[k]['IS'][0]); d = (12, None)
print('\nIS-best:', best, 'IS %.2f OOS %.2f | default IS %.2f OOS %.2f' % (tab[best]['IS'][0], tab[best]['OOS'][0], tab[d]['IS'][0], tab[d]['OOS'][0]))
# walk-forward by year: pick by growth on prior years (compounded separately per year is awkward; use summed yearly log growth)
def yearg(k, y, slip=0.0):
    p, how, ok = R[k]; m = (yrs == y); x = np.where(ok, p - slip * (how == 'stop'), 0.0)[m]; return growth(x[ok[m]])[0]
YG = {k: {y: yearg(k, y) for y in range(2019, 2027)} for k in R}
tot = {'default': 0.0, 'wf': 0.0}; picks = {}
for y in range(2021, 2027):
    pk = max(R, key=lambda k: sum(YG[k][yy] for yy in range(2019, y))); picks[y] = pk
    tot['default'] += YG[d][y]; tot['wf'] += YG[pk][y]
print('walk-forward 2021-26 total yearly log growth: re-picked %.2f vs default %.2f' % (tot['wf'], tot['default'])); print('picks', picks)
print('yearly default', {y: round(YG[d][y], 2) for y in YG[d]})
json.dump({str(k): v for k, v in tab.items()}, open(H + '/sortino-study/stoptp-results.json', 'w'), default=float)
