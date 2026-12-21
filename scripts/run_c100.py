import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
S = pd.read_pickle(H + '/f12-series.pkl'); base = S['baseline']; dates = np.array(S['dates']); tr = base != 0; P = base[tr]; D = dates[tr]; Y = np.array([d.year for d in D]); ST = P <= -11.9; K = 0.01 / 158.0
SC = {'measured': P, 'cautious': np.where(ST, P - 2.0, P - 0.8), 'no edge': np.where(ST, (P - P.mean()) - 2.0, P - P.mean())}
def mk(L, f, thr):
    def g(t, p, eq, pk):
        lev = np.full(p.shape[0], float(L))
        if f > 1 and t >= 3: lev = np.where(np.all(p[:, t - 3:t] > 0, axis=1), L * f, lev)
        if thr: dd = 1 - eq / pk; lev = lev * np.where(dd >= .4, .25, np.where(dd >= .2, .5, 1.0))
        return lev
    return g
def eng(p, g, start):
    B, T = p.shape; eq = np.ones(B); pk = np.ones(B); mdd = np.zeros(B)
    for t in range(T):
        lev = g(t, p, eq, pk)
        if t >= start: eq = eq * (1 + np.maximum(-1.0, lev * p[:, t] * K)); pk = np.maximum(pk, eq); mdd = np.maximum(mdd, 1 - eq / pk)
    return eq, mdd
def mc(scen, g, B=20000, seed=23):
    r = np.random.default_rng(seed); idx = np.concatenate([blocks(len(P), B, r, 6), blocks(len(P), B, r, 6)], axis=1)[:, :74]
    eq, mdd = eng(scen[idx], g, 3); pr = (eq - 1) * 2000
    return [round(float(np.percentile(pr, q))) for q in (10, 50, 90)] + [round(float(np.median(mdd) * 100)), round(float((mdd >= .5).mean() * 100)), round(float((eq < .5).mean() * 100))]
cfgs = {'100x plain': mk(100, 1, False), '75x x2 after 3 wins': mk(75, 2, False), '100x x2 after 3 wins': mk(100, 2, False), '100x x2 after 3 wins + throttle': mk(100, 2, True), '100x x1.5 after 3 wins': mk(100, 1.5, False)}
for k, g in cfgs.items():
    print(k)
    for s, v in SC.items(): print('   %-9s p10 %6d median %6d p90 %6d | median worst DD %d%%  P(DD>=50%%) %d%%  P(end<-50%%) %d%%' % ((s,) + tuple(mc(v, g))))
    eq, mdd = eng(P[None, :], g, 0); i1 = np.where(Y <= 2022)[0][-1] + 1; e2, m2 = eng(P[None, :], g, i1)
    print('   real history 2019-26 from 2,000: final £%.0f, worst DD %.0f%% | 2023-26 reset: final £%.0f, worst DD %.0f%%' % (eq[0] * 2000, mdd[0] * 100, e2[0] * 2000, m2[0] * 100))
