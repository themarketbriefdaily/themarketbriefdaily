import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
S = pd.read_pickle(H + '/f12-series.pkl'); dates = S['dates']; base = S['baseline']
tr = np.array([x != 0 for x in base]); P = base[tr]; Y = np.array([d.year for d in dates])[tr]; ST = P <= -11.9; K = 0.01 / 158.0
def acf(x): x = x - x.mean(); return float((x[:-1] * x[1:]).sum() / (x * x).sum())
print('lag-1 autocorr  2019-22 %.3f  2023-26 %.3f  (n %d / %d)' % (acf(P[Y <= 2022]), acf(P[Y > 2022]), (Y <= 2022).sum(), (Y > 2022).sum()))
def lev_fn(L, n, fac):
    def f(t, p):
        if t < n: return np.full(p.shape[0], float(L))
        up = np.all(p[:, t - n:t] > 0, axis=1); return np.where(up, L * fac, float(L))
    return f
def engine(p, f, warm=0):
    B, T = p.shape; eq = np.ones(B); pk = np.ones(B); mdd = np.zeros(B)
    for t in range(T):
        lev = f(t, p)
        if t >= warm: eq = eq * (1 + np.maximum(-1.0, lev * p[:, t] * K)); pk = np.maximum(pk, eq); mdd = np.maximum(mdd, 1 - eq / pk)
    return eq, mdd
# permutation test: does size-up-after-wins add log growth over plain 75x beyond what shuffled (no-dependence) sequences give?
rng = np.random.default_rng(5); Bn = 3000
perm = np.array([rng.permutation(P) for _ in range(Bn)])
f_a = lev_fn(75, 2, 1.5); f_p = lev_fn(75, 2, 1.0)
ea, _ = engine(perm, f_a); ep, _ = engine(perm, f_p); null = np.log(ea) - np.log(ep)
ra, _ = engine(P[None, :], f_a); rp, _ = engine(P[None, :], f_p); obs = float(np.log(ra[0]) - np.log(rp[0]))
print('size-up-after-2-wins (1.5x) vs plain at 75x: real log-growth gain %.3f; shuffled median %.3f, 95th pct %.3f; p = %.4f' % (obs, np.median(null), np.percentile(null, 95), (null >= obs).mean()))
# robustness grid at 75x
def mc(scen, f, B=15000, seed=11):
    r = np.random.default_rng(seed); idx = np.concatenate([blocks(len(P), B, r, 6), blocks(len(P), B, r, 6)], axis=1)[:, :83]
    eq, mdd = engine(scen[idx], f, 12); return (np.median(eq) - 1) * 100, np.median(mdd) * 100, (mdd >= .5).mean() * 100
cautious = np.where(ST, P - 2.0, P - 0.8)
print('streak n, factor |  hist IS logg  OOS logg | measured gain DD P50 | cautious gain DD P50   (plain 75x: IS 1.46 OOS 2.21; +56%/29%/6% ; +10%/38%/22%)')
grid = {}
for n in (1, 2, 3):
    for fac in (1.25, 1.5, 2.0):
        f = lev_fn(75, n, fac); r = []
        for m in (Y <= 2022, Y > 2022): e, _ = engine(P[m][None, :], f); r.append(float(np.log(e[0])))
        a = mc(P, f); c = mc(cautious, f); grid[f'{n},{fac}'] = (r, a, c)
        print('   %d  x%.2f       |   %.2f   %.2f    | %+4.0f%% %3.0f%% %3.0f%% | %+4.0f%% %3.0f%% %3.0f%%' % (n, fac, r[0], r[1], *a, *c))
json.dump({'obs': obs, 'null95': float(np.percentile(null, 95)), 'p': float((null >= obs).mean()), 'grid': {k: v for k, v in grid.items()}}, open(H + '/convex2-results.json', 'w'), indent=1)
