import os, json, numpy as np, pandas as pd
from sortino_lib import *
H = os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/sortino-study')
f12 = json.load(open(H + '/f12-results.json'))['results']; f3 = json.load(open(H + '/f3-results.json'))['hist']; f4 = json.load(open(H + '/f4-results.json'))
rows = []
for k, r in f12.items():
    if k == 'baseline': continue
    b = f12['baseline']
    rows.append(dict(test=k, fam='F1' if k.split()[0] in ('stop', 'take-profit', 'time', 'breakeven', 'trail') else 'F2', pS=r['p_sortino_oos'], pD=r['p_dd_oos'],
        isd=r['IS']['sortino'] - b['IS']['sortino'], oosd=r['OOS']['sortino'] - b['OOS']['sortino'], pips=r['ALL']['total'] / b['ALL']['total'],
        wf=r['wf_sortino'] - r['base_wf_sortino'], so=r['ALL']['sortino'], dd=r['ALL']['maxdd'], ddb=b['ALL']['maxdd']))
b3 = f3['plain']
for k, r in f3.items():
    if k == 'plain': continue
    rows.append(dict(test=k, fam='F3', pS=r['p_sortino_oos'], pD=r['p_dd_oos'], isd=r['IS']['sortino'] - b3['IS']['sortino'], oosd=r['OOS']['sortino'] - b3['OOS']['sortino'],
        pips=r['ALL']['growth'] / b3['ALL']['growth'], wf=r['wf'] - r['base_wf'], so=r['ALL']['sortino'], dd=r['ALL']['maxdd_pct'], ddb=b3['ALL']['maxdd_pct']))
g = f4['gotobi_only']
for k, r in f4.items():
    if k == 'gotobi_only': continue
    c = r['combo_w0.5']
    rows.append(dict(test=k, fam='F4', pS=c['p_sortino_oos'], pD=c['p_dd_oos'], isd=c['IS']['sortino'] - g['IS']['sortino'], oosd=c['OOS']['sortino'] - g['OOS']['sortino'],
        pips=c['ALL']['total'] / g['ALL']['total'], wf=np.nan, so=c['ALL']['sortino'], dd=c['ALL']['maxdd'], ddb=g['ALL']['maxdd']))
df = pd.DataFrame(rows); assert len(df) == 33, len(df)
def holm_adj(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for i, j in enumerate(o): run = max(run, min(1, (m - i) * p[j])); adj[j] = run
    return adj
df['pS_holm'] = holm_adj(df.pS); df['pE'] = np.minimum(1, 2 * df[['pS', 'pD']].min(axis=1)); df['pE_holm'] = holm_adj(df.pE)
df['same_sign'] = df.isd > 0; df['keeps_profit'] = df.pips >= 0.75
df['adopt_primary'] = (df.pS_holm < .10) & df.same_sign & df.keeps_profit & (df.wf.fillna(-1) > 0)
df['adopt_either'] = (df.pE_holm < .10) & df.keeps_profit & (df.wf.fillna(-1) > 0) & ((df.isd > 0) | (df.fam == 'F3'))
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(df.sort_values('pS')[['test', 'fam', 'pS', 'pS_holm', 'pD', 'pE_holm', 'isd', 'oosd', 'pips', 'wf', 'adopt_primary', 'adopt_either']].round(3).head(14).to_string(index=False))
print('adopted primary:', df[df.adopt_primary].test.tolist(), '| either:', df[df.adopt_either].test.tolist())
print('count raw pS<0.10:', int((df.pS < .1).sum()), 'of 33; expected by chance ~3.3')
df.to_csv(H + '/all-33-tests.csv', index=False)

# ---- independent recompute (different code path) of two variants from raw bars
O, Hh, L, C, dates = load_windows(os.path.expanduser('~/mnt/themarketbriefdaily5/outputs/gotobi-params/windows.npz'))
def indep(exit_min=None, trail=None):
    out = []
    for i in range(len(dates)):
        o = O[i]; h = Hh[i]; l = L[i]
        if np.isnan(o[415]): out.append(np.nan); continue
        ask_hi = h + 0.013; ask_lo = l + 0.013; sell = o[415]; stopp = sell + 0.12; best = 1e9; res = None
        xm = exit_min or 450
        for m in range(415, xm):
            if np.isnan(ask_hi[m]): continue
            if ask_hi[m] >= stopp - 1e-12: res = (sell - max(stopp, o[m] + 0.013)) / 0.01; break
            best = min(best, ask_lo[m])
            if trail: stopp = min(stopp, best + trail * 0.01)
        if res is None: res = (sell - (o[xm] + 0.013)) / 0.01 if not np.isnan(o[xm]) else np.nan
        out.append(res)
    return np.array(out)
S = pd.read_pickle(H + '/f12-series.pkl')
for nm, a in (('time exit 10:15', indep(exit_min=435)), ('trail 8', indep(trail=8))):
    a = np.nan_to_num(a); print(nm, 'indep sortino %.3f total %.1f | main %.3f total %.1f | max abs diff %.2e' % (sortino(a), a.sum(), sortino(S[nm]), S[nm].sum(), np.abs(a - S[nm]).max()))
