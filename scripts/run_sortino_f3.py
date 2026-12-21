import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs')
S = pd.read_pickle(H + '/sortino-study/f12-series.pkl'); dates = S['dates']; base = S['baseline']
O_, H_, L_, C_, d2 = load_windows(H + '/gotobi-params/windows.npz')
yrs = np.array([d.year for d in dates]); n = len(dates)
daily = pd.read_csv(os.path.expanduser('~/mnt/i-wa/work/forex-significance-2026-10-22/daily-cache/USDJPY.csv'), parse_dates=['date'])
daily = daily[daily.usable].reset_index(drop=True); daily['rng'] = (daily.high - daily.low) / daily.close
daily['med'] = daily.rng.rolling(250, min_periods=60).median().shift(1)
vm = np.ones(n)
for i, d in enumerate(dates):
    r = daily[daily.date <= pd.Timestamp(d) - pd.Timedelta(days=2)]
    if len(r) and not np.isnan(r.iloc[-1].med): vm[i] = np.clip(r.iloc[-1].med / r.iloc[-1].rng, 0.5, 1.5)
tr = np.array([x != 0 for x in base]); P = base[tr]; Y = yrs[tr]; VM = vm[tr]; ST = P <= -11.9
LEV = 100.0; K = 0.01 / 158.0

def run_hist(rule, P, ST, VM):
    eq = 1.0; pk = 1.0; capped = False; r = np.zeros(len(P)); hist = []; cool = 0; cons = 0
    for i, p in enumerate(P):
        dd = 1 - eq / pk; m = 1.0; lev = LEV
        if rule == 'invvol': m = VM[i]
        elif rule == 'trail12': m = 0.5 if len(hist) >= 12 and np.mean(hist[-12:]) < 0 else 1.0
        elif rule == 'twostops': m = 0.5 if cool > 0 else 1.0
        elif rule == 'throttle': m = 0.25 if dd >= 0.4 else (0.5 if dd >= 0.2 else 1.0)
        elif rule == 'cap50':
            if dd >= 0.30: capped = True
            lev = 50.0 if capped else LEV
        ret = max(-1.0, lev * m * p * K); r[i] = ret; eq *= 1 + ret
        if eq > pk: pk = eq; capped = False
        hist.append(p)
        if cool > 0: cool -= 1
        cons = cons + 1 if ST[i] else 0
        if cons >= 2: cool = 2; cons = 0
    return r

RULES = {'plain': 'plain', 'inverse-volatility sizing': 'invvol', 'half size when last 12 trades < 0': 'trail12',
         'half size after two stops in a row': 'twostops', 'drawdown throttle (-20%/-40%)': 'throttle', 'cap 50x after 30% drawdown': 'cap50'}
R = {k: run_hist(v, P, ST, VM) for k, v in RULES.items()}
IS = Y <= 2022; OOS = ~IS; r0 = R['plain']
def eqstats(r, m):
    x = r[m]; e = np.cumprod(1 + x); pk = np.maximum.accumulate(np.concatenate(([1.0], e)))[1:]
    return {'sortino': sortino(x), 'maxdd_pct': float((1 - e / pk).max() * 100), 'growth': float(np.log(e[-1]))}
res = {}
for k in RULES:
    if k == 'plain': continue
    r = R[k]; wf = r0.copy()
    for yy in range(2021, 2027):
        pm = Y < yy
        if sortino(r[pm]) > sortino(r0[pm]): wf[Y == yy] = r[Y == yy]
    ps, pdd, lo, hi = paired_p(r0[OOS], r[OOS])
    res[k] = {'IS': eqstats(r, IS), 'OOS': eqstats(r, OOS), 'ALL': eqstats(r, np.ones(len(r), bool)), 'p_sortino_oos': ps, 'p_dd_oos': pdd,
              'ci': [lo, hi], 'wf': sortino(wf[Y >= 2021]), 'base_wf': sortino(r0[Y >= 2021])}
res['plain'] = {'IS': eqstats(r0, IS), 'OOS': eqstats(r0, OOS), 'ALL': eqstats(r0, np.ones(len(r0), bool))}
print('plain ALL', res['plain']['ALL'], 'IS', res['plain']['IS']['sortino'], 'OOS', res['plain']['OOS']['sortino'])
for k, r in res.items():
    if k == 'plain': continue
    print('%-38s IS %.2f OOS %.2f ALL %.2f dd %.0f%% growth %.2f pS %.3f pD %.3f wf %.2f/%.2f' % (k, r['IS']['sortino'], r['OOS']['sortino'], r['ALL']['sortino'], r['ALL']['maxdd_pct'], r['ALL']['growth'], r['p_sortino_oos'], r['p_dd_oos'], r['wf'], r['base_wf']))

# ---- Monte Carlo account effect sizes at 100x (12 months = 71 trades after a 12-trade warm-up)
def mc(scen, rule, B=20000, seed=7):
    rng = np.random.default_rng(seed); idx = blocks(len(P), B, rng, 6)  # n=len(P) per path; take 83 trades window
    idx = np.concatenate([idx, blocks(len(P), B, rng, 6)], axis=1)[:, :83]
    p = scen[idx]; st = ST[idx]; vmm = VM[idx]
    eq = np.ones(B); pk = np.ones(B); mdd = np.zeros(B); cap = np.zeros(B, bool); cool = np.zeros(B, int); cons = np.zeros(B, int)
    for t in range(83):
        if t < 12:  # warm-up: signals only, account untouched
            ret = np.zeros(B)
        else:
            dd = 1 - eq / pk; m = np.ones(B); lev = np.full(B, LEV)
            if rule == 'invvol': m = vmm[:, t]
            elif rule == 'trail12': m = np.where(p[:, t - 12:t].mean(1) < 0, 0.5, 1.0)
            elif rule == 'twostops': m = np.where(cool > 0, 0.5, 1.0)
            elif rule == 'throttle': m = np.where(dd >= 0.4, 0.25, np.where(dd >= 0.2, 0.5, 1.0))
            elif rule == 'cap50': cap |= dd >= 0.30; lev = np.where(cap, 50.0, LEV)
            ret = np.maximum(-1.0, lev * m * p[:, t] * K)
            eq = eq * (1 + ret); pk = np.maximum(pk, eq); mdd = np.maximum(mdd, 1 - eq / pk); cap &= eq < pk
        cool = np.maximum(cool - 1, 0); cons = np.where(st[:, t], cons + 1, 0); hit = cons >= 2; cool = np.where(hit, 2, cool); cons = np.where(hit, 0, cons)
    return {'median_maxdd': float(np.median(mdd) * 100), 'p_dd50': float((mdd >= .5).mean() * 100), 'median_gain': float((np.median(eq) - 1) * 100)}
cautious = np.where(ST, P - 2.0, P - 0.8)
mcres = {}
for k, v in RULES.items():
    mcres[k] = {'measured': mc(P, v), 'cautious': mc(cautious, v)}
    print('%-38s measured DD %.0f%% P50 %.0f%% gain %+.0f%% | cautious DD %.0f%% P50 %.0f%% gain %+.0f%%' % (k, *mcres[k]['measured'].values(), *mcres[k]['cautious'].values()))
json.dump({'hist': res, 'mc': mcres}, open(H + '/sortino-study/f3-results.json', 'w'), indent=1)
