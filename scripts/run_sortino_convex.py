import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
S = pd.read_pickle(H + '/f12-series.pkl'); dates = S['dates']; base = S['baseline']
tr = np.array([x != 0 for x in base]); P = base[tr]; Y = np.array([d.year for d in dates])[tr]; ST = P <= -11.9; K = 0.01 / 158.0
# serial dependence on the real trade sequence
def acf(x, k=1): x = x - x.mean(); return float((x[:-k] * x[k:]).sum() / (x * x).sum())
rng = np.random.default_rng(3); a1 = acf(P); sh = [acf(rng.permutation(P)) for _ in range(5000)]
w = (P > 0).astype(float); print('lag-1 autocorr of net pips %.3f (shuffle 95%% band %.3f..%.3f); of win flag %.3f' % (a1, np.percentile(sh, 2.5), np.percentile(sh, 97.5), acf(w)))
print('P(win | prev 2 wins) %.3f  P(win | else) %.3f  P(win) %.3f' % (w[2:][(w[1:-1] == 1) & (w[:-2] == 1)].mean(), w[2:][~((w[1:-1] == 1) & (w[:-2] == 1))].mean(), w.mean()))

def rule(name, L):
    def f(t, p, eq, pk):  # returns leverage array
        B = eq.shape[0]; lev = np.full(B, float(L))
        if t < 12: return lev
        tm = p[:, t - 12:t].mean(1); w2 = (p[:, t - 1] > 0) & (p[:, t - 2] > 0)
        if name == 'plain': pass
        elif name == 'half_if_weak': lev = np.where(tm < 0, L * 0.5, lev)
        elif name == 'antimartingale': lev = np.where(w2, L * 1.5, lev)
        elif name == 'two_sided': lev = np.where(tm < 0, L * 0.5, np.where(tm > 3, L * 1.5, lev))
        elif name == 'profit_convex': lev = L * (0.6 + 0.8 * np.clip((eq - 1) / 0.5, 0, 1))
        elif name == 'weak_half_plus_throttle':
            dd = 1 - eq / pk; lev = np.where(tm < 0, L * 0.5, lev) * np.where(dd >= 0.4, 0.5, np.where(dd >= 0.2, 0.75, 1.0))
        return lev
    return f

def engine(p, f, warm):
    B, T = p.shape; eq = np.ones(B); pk = np.ones(B); mdd = np.zeros(B)
    for t in range(T):
        lev = f(t, p, eq, pk)
        if t >= warm:
            eq = eq * (1 + np.maximum(-1.0, lev * p[:, t] * K)); pk = np.maximum(pk, eq); mdd = np.maximum(mdd, 1 - eq / pk)
    return eq, mdd
def mc(scen, f, B=20000, seed=11):
    r = np.random.default_rng(seed); idx = np.concatenate([blocks(len(P), B, r, 6), blocks(len(P), B, r, 6)], axis=1)[:, :83]
    eq, mdd = engine(scen[idx], f, 12)
    return float((np.median(eq) - 1) * 100), float(np.median(np.log(eq))), float(np.median(mdd) * 100), float((mdd >= .5).mean() * 100)
cautious = np.where(ST, P - 2.0, P - 0.8)
cfg = [('plain', 50), ('plain', 75), ('plain', 100), ('plain', 125), ('half_if_weak', 100), ('half_if_weak', 125), ('antimartingale', 75), ('antimartingale', 100),
       ('two_sided', 100), ('profit_convex', 100), ('weak_half_plus_throttle', 100), ('weak_half_plus_throttle', 125)]
print('%-26s %4s | measured gain  logg  DD  P50 | cautious gain  logg  DD  P50 | hist IS logg OOS logg maxDD' % ('rule', 'x'))
out = {}
for nm, L in cfg:
    f = rule(nm, L); m = mc(P, f); c = mc(cautious, f)
    res = []
    for msk in (Y <= 2022, Y > 2022):
        eq, mdd = engine(P[msk][None, :], f, 0); res.append((float(np.log(eq[0])), float(mdd[0] * 100)))
    eq, mdd = engine(P[None, :], f, 0)
    out[f'{nm}@{L}'] = {'measured': m, 'cautious': c, 'hist': res, 'hist_maxdd': float(mdd[0] * 100)}
    print('%-26s %4d | %+6.0f%% %5.2f %3.0f%% %3.0f%% | %+6.0f%% %5.2f %3.0f%% %3.0f%% | %5.2f %5.2f %3.0f%%' % (nm, L, m[0], m[1], m[2], m[3], c[0], c[1], c[2], c[3], res[0][0], res[1][0], mdd[0] * 100))
json.dump(out, open(H + '/convex-results.json', 'w'), indent=1)
