import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
R = pd.read_pickle(H + '/stoptp-sims.pkl'); S = pd.read_pickle(H + '/f12-series.pkl'); dates = np.array(S['dates']); K = 0.01 / 158.0
ok = R[(12, None)][2]; Y = np.array([d.year for d in dates])[ok]
STOPS = [6, 8, 10, 12]
def scen(name):
    A = {}
    for s in STOPS:
        p, how, o = R[(s, None)]; p = p[ok]; st = (how[ok] == 'stop')
        if name == 'measured': A[s] = p.copy()
        elif name == 'cautious': A[s] = np.where(st, p - 2.0, p - 0.8)
        else: d = p - p.mean(); A[s] = np.where(st, d - 2.0, d)
    return np.stack([A[s] for s in STOPS])   # (4, T)
def pick_idx(dd, plan):  # plan: list of (ddthreshold, stop) ascending; default stop 12 -> index 3
    idx = np.full(dd.shape, 3)
    for thr, s in plan: idx = np.where(dd >= thr, STOPS.index(s), idx)
    return idx
def eng(A, ids, plan, L, f, thr_size, start, paths=None):
    B, T = ids.shape; eq = np.ones(B); pk = np.ones(B); mdd = np.zeros(B); hist = np.zeros((B, T))
    for t in range(T):
        dd = 1 - eq / pk; si = pick_idx(dd, plan); p = A[si, ids[:, t]]; hist[:, t] = p
        lev = np.full(B, float(L))
        if f > 1 and t >= 3: lev = np.where(np.all(hist[:, t - 3:t] > 0, axis=1), L * f, lev)
        if thr_size: lev = lev * np.where(dd >= .4, .25, np.where(dd >= .2, .5, 1.0))
        if t >= start: eq = eq * (1 + np.maximum(-1.0, lev * p * K)); pk = np.maximum(pk, eq); mdd = np.maximum(mdd, 1 - eq / pk)
    return eq, mdd
def mc(name, plan, L, f, thr, B=20000, seed=31):
    A = scen(name); T = A.shape[1]; r = np.random.default_rng(seed)
    idx = np.concatenate([blocks(T, B, r, 6), blocks(T, B, r, 6)], axis=1)[:, :74]
    eq, mdd = eng(A, idx, plan, L, f, thr, 3); pr = (eq - 1) * 2000
    return [round(float(np.percentile(pr, q))) for q in (10, 50, 90)] + [round(float(np.median(mdd) * 100)), round(float((mdd >= .5).mean() * 100))]
V = {'100x x2, stop 12 always': ([], 100, 2, False), '100x x2, stop 12 always + size throttle': ([], 100, 2, True),
     '100x x2, stop 12 -> 8 at -20% -> 6 at -40%': ([(0.2, 8), (0.4, 6)], 100, 2, False), '100x x2, stop 12 -> 10 at -20% -> 8 at -40%': ([(0.2, 10), (0.4, 8)], 100, 2, False),
     '100x x2, stop 8 always': ([(0.0, 8)], 100, 2, False), '100x plain, stop 12 -> 8 -> 6': ([(0.2, 8), (0.4, 6)], 100, 1, False), '100x plain, stop 12 always': ([], 100, 1, False)}
out = {}
for k, (plan, L, f, thr) in V.items():
    out[k] = {s: mc(s, plan, L, f, thr) for s in ('measured', 'cautious', 'no edge')}
    print(k); [print('   %-9s p10 %6d median %6d p90 %6d | median worst DD %d%%  P(DD>=50%%) %d%%' % ((s,) + tuple(v))) for s, v in out[k].items()]
    A = scen('measured'); T = A.shape[1]; eq, mdd = eng(A, np.arange(T)[None, :], plan, L, f, thr, 0); print('   real history from £2,000: final £%.0f, worst DD %.0f%%' % (eq[0] * 2000, mdd[0] * 100))
json.dump(out, open(H + '/tightstop-results.json', 'w'))
