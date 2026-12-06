import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
S = pd.read_pickle(H + '/f12-series.pkl'); dates = S['dates']; base = S['baseline']
tr = np.array([x != 0 for x in base]); P = base[tr]; D = np.array(dates)[tr]; Y = np.array([d.year for d in D]); K = 0.01 / 158.0; L0 = 75.0
GRID = [(n, f) for n in (1, 2, 3) for f in (1.25, 1.5, 2.0)]

def rule_lev(n, f, L=L0):
    def g(t, p):
        if t < n: return np.full(p.shape[0], float(L))
        return np.where(np.all(p[:, t - n:t] > 0, axis=1), L * f, float(L))
    return g
def engine(p, g, start=0):
    B, T = p.shape; eq = np.ones(B); pk = np.ones(B); mdd = np.zeros(B); ls = np.zeros(B); cnt = 0
    for t in range(T):
        lev = g(t, p) if callable(g) else g
        if t >= start:
            eq = eq * (1 + np.maximum(-1.0, lev * p[:, t] * K)); pk = np.maximum(pk, eq); mdd = np.maximum(mdd, 1 - eq / pk); ls += lev; cnt += 1
    return np.log(np.maximum(eq, 1e-9)), mdd, ls / cnt
def advantage(p, n, f, start=0):
    lr, dr, al = engine(p, rule_lev(n, f), start)
    lp, dp, _ = engine(p, al, start)   # matched plain: each path's own average leverage
    return lr - lp, dr - dp, al
def seg(P_, a, b): return P_[None, a:b]

def run_all(Ps, label):
    out = {}
    iis = np.where(Y <= 2022)[0]; i1 = iis[-1] + 1
    # selection on IS
    sel = {}
    for n, f in GRID:
        a, d, al = advantage(Ps[None, :i1], n, f); sel[(n, f)] = float(a[0])
    best = max(sel, key=sel.get)
    # OOS real: equity reset at 2023, history carried
    a, d, al = advantage(Ps[None, :], *best, start=i1)
    out['best_IS'] = best; out['IS_adv'] = sel[best]; out['OOS_adv'] = float(a[0]); out['OOS_dd_diff_pts'] = float(d[0] * 100); out['OOS_avg_lev'] = float(al[0])
    # all grid OOS (for transparency)
    out['grid_oos'] = {f'{n},{f}': float(advantage(Ps[None, :], n, f, start=i1)[0][0]) for n, f in GRID}
    # paired block bootstrap on OOS trades (3 warm-up trades from the same resample)
    po = Ps[i1:]; rng = np.random.default_rng(21); idx = blocks(len(po), 5000, rng, 6); idx = np.concatenate([idx, blocks(len(po), 5000, rng, 6)], axis=1)[:, :len(po) + 3]
    ab, db, _ = advantage(po[idx], *best, start=3)
    out['boot'] = {'mean': float(ab.mean()), 'p05': float(np.percentile(ab, 5)), 'p95': float(np.percentile(ab, 95)), 'share_pos': float((ab > 0).mean()), 'dd_diff_median_pts': float(np.median(db) * 100)}
    # shuffle-order null for the OOS trades (history of 3 warm-up trades also shuffled)
    perm = np.array([rng.permutation(po) for _ in range(5000)]); perm = np.concatenate([perm[:, :3], perm], axis=1)
    an, _, _ = advantage(perm, *best, start=3)
    out['perm_p'] = float((an >= a[0]).mean()); out['null_median'] = float(np.median(an))
    # walk-forward 2021-2026
    tot_r = 0.0; per = {}
    for yy in range(2021, 2027):
        pi = np.where(Y < yy)[0]; ti = np.where(Y == yy)[0]
        s2 = {g: float(advantage(Ps[None, :pi[-1] + 1], *g)[0][0]) for g in GRID}; g = max(s2, key=s2.get)
        a2 = advantage(Ps[None, :ti[-1] + 1], *g, start=ti[0])[0][0]; per[yy] = (g, float(a2)); tot_r += float(a2)
    out['wf_total_adv'] = tot_r; out['wf_by_year'] = per
    print(label, json.dumps({k: v for k, v in out.items() if k not in ('wf_by_year',)}, default=str))
    print('   walk-forward by year:', {y: (g, round(a, 3)) for y, (g, a) in per.items()})
    return out

res = {}
res['measured'] = run_all(P, 'MEASURED')
ST = P <= -11.9
res['cost+0.7'] = run_all(P - 0.7, 'COST +0.7 pips')
res['cautious'] = run_all(np.where(ST, P - 2.0, P - 0.8), 'CAUTIOUS')
# mechanism: does recent USD/JPY trend explain the clustering?
daily = pd.read_csv(os.path.expanduser('~/mnt/i-wa/work/forex-significance-2026-10-22/daily-cache/USDJPY.csv'), parse_dates=['date']); daily = daily[daily.usable].reset_index(drop=True)
daily['r20'] = daily.close.pct_change(20)
tr20 = []
for d in D:
    r = daily[daily.date <= pd.Timestamp(d) - pd.Timedelta(days=2)]; tr20.append(r.iloc[-1].r20 if len(r) else np.nan)
tr20 = np.array(tr20); ok = ~np.isnan(tr20)
from scipy.stats import spearmanr
rho, pv = spearmanr(tr20[ok], P[ok]); print('spearman(prior 20-day USDJPY change, trade pips) = %.3f p=%.3f' % (rho, pv))
up = tr20 > 0; print('mean pips when USDJPY up over prior 20d: %.2f (n=%d) vs down: %.2f (n=%d)' % (P[ok & up].mean(), (ok & up).sum(), P[ok & ~up].mean(), (ok & ~up).sum()))
json.dump(res, open(H + '/convex-oos-results.json', 'w'), indent=1, default=str)
