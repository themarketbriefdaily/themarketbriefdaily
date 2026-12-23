"""Costs that quant/strategy.py leaves out. The trading rules live in strategy.py and are not changed here.

Added 23 December 2026 after checking the modelled 3x fund against UPRO and SPXL: strategy.py charges the
fund's fee and a financing spread but not the interest rate itself, which overstated the fund by about twice
the Treasury bill rate (roughly 10% a year in 2023 and 2024).
  1. interest on the two borrowed units inside the 3x fund, at the 13-week Treasury bill rate
  2. interest earned on idle cash, at the same rate (previously zero)
  3. a 0.85% a year fee on the managed-futures proxy used before the real fund existed (May 2019)
  4. trades one day after the signal, and 11.6 basis points of turnover in spread costs
"""
import numpy as np
import pandas as pd

COST_BPS, MF_FEE, MF_START, HYST = 11.6, 0.0085, pd.Timestamp("2019-05-08"), 0.05


def assets(S, idx, base_ret, mf, tbill_pct):
    """Sterling returns of each sleeve after fund costs, plus cash. tbill_pct: ^IRX closes, in per cent."""
    ag = S.asset_returns_gbp(base_ret, idx, mf)
    rf = tbill_pct.reindex(idx.union(tbill_pct.index)).sort_index().ffill().reindex(idx).bfill().clip(lower=0) / 100 / S.TD
    ag["ndx3"] = ag["ndx3"] - 2 * rf
    ag["mf"] = ag["mf"] - np.where(idx < MF_START, MF_FEE / S.TD, 0.0)
    ag["cash"] = rf
    return ag


def backtest(W, ag, lag=1, fee=COST_BPS):
    V = W.shift(lag).fillna(0.0)
    a, r, c = V.to_numpy(), ag[V.columns].to_numpy(), ag["cash"].to_numpy()
    prev, out = np.zeros(a.shape[1]), np.zeros(len(a))
    for i in range(len(a)):
        t = np.where(np.abs(a[i] - prev) > HYST, a[i], prev)
        out[i] = t @ r[i] + max(0.0, 1 - t.sum()) * c[i] - fee / 1e4 * np.abs(t - prev).sum()
        prev = t
    return pd.Series(out, index=W.index)


def run(S, line, tbill_pct, lag=1, fee=COST_BPS):
    """Returns (net returns, weights before the lag, regime, sleeve returns, credit gate)."""
    idx, base_ret, mf = S._idx_for("2007-01-01")
    ag = assets(S, idx, base_ret, mf, tbill_pct)
    W, regime, credit = S.build_weights(idx, base_ret, line=line)
    if line != "v5":
        W = S.total_vol_cap(W, ag[W.columns])
    return backtest(W, ag, lag, fee), W, regime, ag, credit
