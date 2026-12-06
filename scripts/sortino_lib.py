"""Shared pieces for the Gotobi Sortino study (research only)."""
import datetime as dt
from pathlib import Path
import numpy as np, pandas as pd

PIP = 0.01; SP = 1.3; E = 415; X = 450; PER = 71.4
WIN = Path('../outputs/gotobi-params/windows.npz'); DAILY = Path('/mnt/i-wa-daily')  # replaced at runtime


def load_windows(path):
    z = np.load(path, allow_pickle=True)
    dates = np.array([dt.date.fromisoformat(s) for s in z['dates']])
    return z['O'], z['H'], z['L'], z['C'], dates


def simulate(O, H, L, d, e=E, x=X, stop=12.0, tp=None, be=None, trail=None, sp=SP):
    """Short at the open of minute e, flat at the open of minute x. Bid bars: buy back at the ask (bid + spread).
    All arithmetic in integer ticks (0.001 yen) so exact ties are decided by the rule, not by float noise:
    a stop level touched exactly counts as hit; a take-profit level touched exactly does not fill.
    Stop is checked before target in the same minute (conservative). Returns (net pips, how) or (nan, None)."""
    t = lambda v: int(round(v * 1000))
    if np.isnan(O[d, e]) or np.isnan(O[d, x]): return np.nan, None
    entry = t(O[d, e]); s = int(round(sp * 10)); stop_lvl = entry + int(round(stop * 10)); best = 10 ** 9
    for m in range(e, x):
        if np.isnan(H[d, m]) or np.isnan(L[d, m]) or np.isnan(O[d, m]): continue
        h, l, o = t(H[d, m]), t(L[d, m]), t(O[d, m])
        if h + s >= stop_lvl:
            return (entry - max(stop_lvl, o + s)) / 10.0, 'stop'
        if tp is not None and (l + s) < entry - int(round(tp * 10)):
            return float(tp), 'tp'
        best = min(best, l + s)
        if be is not None and entry - best >= int(round(be * 10)): stop_lvl = min(stop_lvl, entry)
        if trail is not None: stop_lvl = min(stop_lvl, best + int(round(trail * 10)))
    return (entry - (t(O[d, x]) + s)) / 10.0, 'time'


def sortino(x, per=PER):
    x = np.asarray(x, float)
    dd = np.sqrt(np.mean(np.minimum(x, 0.0) ** 2))
    return float(x.mean() / dd * np.sqrt(per)) if dd > 0 else float('nan')


def maxdd(x):
    c = np.cumsum(x); return float((np.maximum.accumulate(np.concatenate(([0.0], c)))[1:] - c).max())


def blocks(n, B, rng, block=6):
    nb = -(-n // block)
    st = rng.integers(0, n, (B, nb))
    return ((st[:, :, None] + np.arange(block)) % n).reshape(B, -1)[:, :n]


def paired_p(base, var, B=5000, seed=1, block=6):
    """One-sided paired moving-block bootstrap: P(variant not better) for Sortino and for max drawdown."""
    rng = np.random.default_rng(seed); idx = blocks(len(base), B, rng, block)
    bb, vv = base[idx], var[idx]
    def so(a):
        dn = np.sqrt(np.mean(np.minimum(a, 0.0) ** 2, axis=1)); return np.where(dn > 0, a.mean(1) / np.where(dn > 0, dn, 1), 0)
    def md(a):
        c = np.cumsum(a, axis=1); pk = np.maximum.accumulate(np.concatenate([np.zeros((len(a), 1)), c], axis=1), axis=1)[:, 1:]; return (pk - c).max(1)
    ds = so(vv) - so(bb); dm = md(bb) - md(vv)
    ps = float((ds <= 0).mean()); pd_ = float((dm <= 0).mean())
    return ps, pd_, float(np.percentile(ds, 5) * np.sqrt(PER)), float(np.percentile(ds, 95) * np.sqrt(PER))


def holm(pvals, alpha=0.10):
    ks = sorted(pvals, key=lambda k: pvals[k]); m = len(ks); adj = {}; run = 0.0
    for i, k in enumerate(ks):
        run = max(run, min(1.0, (m - i) * pvals[k])); adj[k] = run
    return adj
