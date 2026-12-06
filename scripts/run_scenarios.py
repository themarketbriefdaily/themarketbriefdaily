import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
S = pd.read_pickle(H + '/f12-series.pkl'); base = S['baseline']; dates = np.array(S['dates']); tr = base != 0; P = base[tr]; Y = np.array([d.year for d in dates])[tr]; ST = P <= -11.9; K = 0.01 / 158.0
T = 74; B = 15000; rng = np.random.default_rng(41)
def draw(src, blk=6, n=T):
    idx = np.concatenate([blocks(len(src), B, rng, blk) for _ in range(-(-n // len(src)) + 1)], axis=1)[:, :n]; return src[idx]
caut = np.where(ST, P - 2.0, P - 0.8); noedge = np.where(ST, (P - P.mean()) - 2.0, P - P.mean())
def gap_stops(src):
    x = src.copy(); st = x <= -11.9; x = np.where(st, x - 2.0, x); return x
SC = {}
SC['1 Measured (backtest as is)'] = draw(P)
SC['2 Cautious (edge halved, stops 2 pips worse)'] = draw(caut)
SC['3 No edge'] = draw(noedge)
SC['4 Costs 1 pip worse per trade'] = draw(P - 1.0)
SC['5 A 2021-style year (worst year)'] = draw(P[Y == 2021])
SC['6 A 2023-26-style year (strong regime)'] = draw(P[Y >= 2023])
a = draw(P, n=T); b = draw(noedge, n=T); SC['7 Edge fades at month 6'] = np.concatenate([a[:, :40], b[:, 40:]], axis=1)
x = draw(P); g = (rng.random(x.shape) < 0.05) & (x <= -11.9); SC['8 Stop slippage: 2 pips worse, 1 in 20 stops gaps 20 pips'] = np.where(g, gap_stops(x) - 20.0, gap_stops(x))
SC['9 Win streaks vanish (shuffled order)'] = draw(P, blk=1)
x = draw(P); t = rng.integers(3, T, B); x[np.arange(B), t] = -40.0; SC['10 One 40-pip gap loss through the stop'] = x
STRAT = {'A 100x, x2 after 3 wins + throttle': (100, 2, True), 'B 75x, x2 after 3 wins + throttle': (75, 2, True), 'ref 100x plain': (100, 1, False), 'ref 75x plain': (75, 1, False)}
def eng(p, L, f, thr):
    eq = np.ones(B); pk = np.ones(B); mdd = np.zeros(B)
    for t in range(T):
        dd = 1 - eq / pk; lev = np.full(B, float(L))
        if f > 1 and t >= 3: lev = np.where(np.all(p[:, t - 3:t] > 0, axis=1), L * f, lev)
        if thr: lev = lev * np.where(dd >= .4, .25, np.where(dd >= .2, .5, 1.0))
        if t >= 3: eq = eq * (1 + np.maximum(-1.0, lev * p[:, t] * K)); pk = np.maximum(pk, eq); mdd = np.maximum(mdd, 1 - eq / pk)
    return eq, mdd
out = {}
for sn, p in SC.items():
    out[sn] = {}
    for kn, (L, f, thr) in STRAT.items():
        eq, mdd = eng(p, L, f, thr); pr = (eq - 1) * 2000
        out[sn][kn] = [round(float(np.percentile(pr, q))) for q in (10, 50, 90)] + [round(float((mdd >= .5).mean() * 100)), round(float((eq < .5).mean() * 100)), round(float(np.median(mdd) * 100))]
    print(sn); [print('   %-36s p10 %6d med %6d p90 %6d | P(DD>=50%%) %3d%%  P(end<-50%%) %3d%%  medDD %d%%' % ((k,) + tuple(v))) for k, v in out[sn].items()]
json.dump(out, open(H + '/scenario-results.json', 'w'))
