import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
S = pd.read_pickle(H + '/f12-series.pkl'); base = S['baseline']; P = base[base != 0]; ST = P <= -11.9; K = 0.01 / 158.0
SC = {'measured': P, 'cautious': np.where(ST, P - 2.0, P - 0.8), 'no edge': np.where(ST, (P - P.mean()) - 2.0, P - P.mean())}
def levfn(kind, L):
    def f(t, p, eq, pk):
        lev = np.full(p.shape[0], float(L))
        if kind == 'throttle': dd = 1 - eq / pk; lev = lev * np.where(dd >= .4, .25, np.where(dd >= .2, .5, 1.0))
        elif kind == 'convex' and t >= 3: lev = np.where(np.all(p[:, t - 3:t] > 0, axis=1), L * 2.0, lev)
        return lev
    return f
def run(scen, f, B=20000, seed=17):
    r = np.random.default_rng(seed); idx = np.concatenate([blocks(len(P), B, r, 6), blocks(len(P), B, r, 6)], axis=1)[:, :74]; p = scen[idx]
    eq = np.ones(B); pk = np.ones(B)
    for t in range(74):
        lev = f(t, p, eq, pk)
        if t >= 3: eq = eq * (1 + np.maximum(-1.0, lev * p[:, t] * K)); pk = np.maximum(pk, eq)
    pr = (eq - 1) * 2000; return [float(np.percentile(pr, q)) for q in (10, 50, 90)] + [float((eq < 0.5).mean() * 100)]
rows = [('plain', 25), ('plain', 50), ('plain', 75), ('plain', 100), ('plain', 150), ('plain', 200), ('throttle', 100), ('convex', 75)]
out = {}
for kind, L in rows:
    out[f'{kind}{L}'] = {s: run(v, levfn(kind, L)) for s, v in SC.items()}
    print(kind, L, {s: [round(x) for x in r[:3]] + [round(r[3])] for s, r in out[f'{kind}{L}'].items()})
json.dump(out, open(H + '/matrix-results.json', 'w'))
