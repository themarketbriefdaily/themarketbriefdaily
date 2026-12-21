#!/usr/bin/env python3
"""Noise-area intraday momentum backtest (paper only, research).

Rules frozen from the video BEFORE any result was looked at:
  * Day open = open of the 09:30 New York bar. Prior close = last close of the previous session.
  * For each minute-of-day m, sigma_m = mean over the previous 14 valid sessions of |close_m / open - 1|.
  * Upper band = max(open, prior close) * (1 + sigma_m); lower band = min(open, prior close) * (1 - sigma_m).
  * Checks every 30 minutes from 10:00 to 15:30 New York time, using the price known at that instant
    (the close of the minute bar that ended then). Orders fill at the OPEN of the next bar.
  * Flat: buy if price > upper band, sell short if price < lower band.
  * Long exits when price < max(upper band, VWAP); short exits when price > min(lower band, VWAP).
    A same-direction re-entry on the same check is not allowed; reversal into the opposite side is.
  * Always flat at the 16:00 close (last bar close).
  * Cost: round-turn cost in basis points of price, charged half on each fill.
Everything else (delay, grid, lookback, band multiplier, costs) is a sensitivity, never a selection.
"""
import argparse, glob, gzip, json, math, os, sys
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

NY = 'America/New_York'
RTH = 390  # 09:30..15:59 minute bars


@dataclass(frozen=True)
class Params:
    lookback: int = 14
    step: int = 30          # entry grid, minutes
    mult: float = 1.0       # band-width multiplier
    first_check: int = 30   # 10:00
    last_entry: int = 360   # 15:30
    delay: int = 0          # minutes between signal and fill (0 = open of the bar that starts at the signal time)
    exit_step: int = 30     # exit-check grid, minutes
    cost_bps: float = 0.0   # round turn
    vwap_exit: bool = True
    reverse: bool = True
    stateless: bool = False  # entry also requires price beyond VWAP
    fade: bool = False       # opposite direction (diagnostic)


# ----------------------------------------------------------------------------- data
class Days:
    pass


def make_days(df):
    """df: index tz-aware (any tz), columns o,h,l,c,v. Returns Days on a 390-minute NY grid."""
    df = df.copy()
    df.index = df.index.tz_convert(NY)
    df = df[~df.index.duplicated()].sort_index()
    mod = df.index.hour * 60 + df.index.minute - 570
    keep = (mod >= 0) & (mod < RTH)
    df = df[keep]
    mod = np.asarray(mod)[keep]
    dates = np.array(df.index.date)
    o_, h_, l_, c_, v_ = (df[k].to_numpy(float) for k in 'ohlcv')
    out = {k: [] for k in ('date', 'O', 'H', 'L', 'C', 'V', 'ok', 'nreal')}
    for d in pd.unique(dates):
        sel = dates == d
        mm = mod[sel]
        O = np.full(RTH, np.nan); H = O.copy(); L = O.copy(); C = O.copy(); V = np.zeros(RTH)
        O[mm] = o_[sel]; H[mm] = h_[sel]; L[mm] = l_[sel]; C[mm] = c_[sel]; V[mm] = v_[sel]
        real = ~np.isnan(C)
        n = int(real.sum())
        first = int(np.argmax(real)); last = RTH - 1 - int(np.argmax(real[::-1]))
        # fill gaps: no trade in a minute = price unchanged, no volume
        Cs = pd.Series(C).ffill().to_numpy(copy=True)
        Cs[:first] = O[first]
        prev = np.concatenate(([Cs[0]], Cs[:-1]))
        O = np.where(np.isnan(O), prev, O); H = np.where(np.isnan(H), prev, H)
        L = np.where(np.isnan(L), prev, L)
        ok = n >= 300 and first <= 5 and last >= 385
        for k, v in (('date', d), ('O', O), ('H', H), ('L', L), ('C', Cs), ('V', V), ('ok', ok), ('nreal', n)):
            out[k].append(v)
    D = Days()
    D.dates = np.array(out['date'])
    for k in ('O', 'H', 'L', 'C', 'V'):
        setattr(D, k, np.vstack(out[k]))
    D.ok = np.array(out['ok'], bool)
    D.nreal = np.array(out['nreal'])
    D.open_px = D.O[:, 0]
    D.prev_close = np.concatenate(([np.nan], D.C[:-1, -1]))
    tp = (D.H + D.L + D.C) / 3.0
    cv = np.cumsum(D.V, axis=1)
    pv = np.cumsum(tp * D.V, axis=1)
    D.vwap = np.where(cv > 0, pv / np.where(cv > 0, cv, 1), D.C)
    D.absmove = np.abs(D.C / D.open_px[:, None] - 1.0)
    return D


def sigma_matrix(D, lookback):
    """sigma[d, m] = mean of absmove[d', m] over the previous `lookback` valid sessions (excluding d)."""
    n = len(D.dates)
    sig = np.full((n, RTH), np.nan)
    idx = np.flatnonzero(D.ok)
    A = D.absmove[idx]
    cs = np.vstack([np.zeros((1, RTH)), np.cumsum(A, axis=0)])
    for j in range(lookback, len(idx)):
        sig[idx[j]] = (cs[j] - cs[j - lookback]) / lookback
    return sig


# ----------------------------------------------------------------------------- strategy
def run(D, p, sig=None, day_sig_map=None):
    """Returns trades DataFrame. sig precomputed for p.lookback unless given.
    day_sig_map: optional array mapping day -> day whose sigma row is used (placebo)."""
    if sig is None:
        sig = sigma_matrix(D, p.lookback)
    h = p.cost_bps / 2e4
    entry_grid = set(range(p.first_check, p.last_entry + 1, p.step))
    exit_grid = set(range(p.first_check, RTH, p.exit_step))
    checks = sorted(entry_grid | exit_grid)
    rows = []
    for d in np.flatnonzero(D.ok):
        srow = sig[d if day_sig_map is None else day_sig_map[d]]
        if np.isnan(srow[0]) or math.isnan(D.prev_close[d]):
            continue
        base_hi = max(D.open_px[d], D.prev_close[d]); base_lo = min(D.open_px[d], D.prev_close[d])
        C = D.C[d]; O = D.O[d]; W = D.vwap[d]
        pos = 0; ent_i = ent_px = None
        for m in checks:
            if m + p.delay > RTH - 1:
                break
            is_entry = m in entry_grid; is_exit = m in exit_grid
            price = C[m - 1]; s = srow[m - 1] * p.mult; vw = W[m - 1]
            ub = base_hi * (1 + s); lb = base_lo * (1 - s)
            f = m + p.delay
            fill = O[f]
            exited = 0
            if pos == 1 and is_exit and price < (max(ub, vw) if p.vwap_exit else ub):
                rows.append((d, 1, ent_i, f, ent_px, fill)); pos = 0; exited = 1
            elif pos == -1 and is_exit and price > (min(lb, vw) if p.vwap_exit else lb):
                rows.append((d, -1, ent_i, f, ent_px, fill)); pos = 0; exited = -1
            if pos == 0 and is_entry:
                long_ok = price > ub and (not p.stateless or price > vw)
                short_ok = price < lb and (not p.stateless or price < vw)
                if long_ok and exited != 1 and not (exited == -1 and not p.reverse):
                    pos = 1; ent_i = f; ent_px = fill
                elif short_ok and exited != -1 and not (exited == 1 and not p.reverse):
                    pos = -1; ent_i = f; ent_px = fill
        if pos != 0:
            rows.append((d, pos, ent_i, RTH - 1, ent_px, C[RTH - 1]))
    t = pd.DataFrame(rows, columns=['day', 'side', 'ei', 'xi', 'entry', 'exit'])
    if t.empty:
        t['gross'] = []; t['net'] = []; t['date'] = []
        return t
    side = t['side'].to_numpy() * (-1 if p.fade else 1)
    t['side'] = side
    long = side == 1
    e_adj = np.where(long, t['entry'] * (1 + h), t['entry'] * (1 - h))
    x_adj = np.where(long, t['exit'] * (1 - h), t['exit'] * (1 + h))
    t['gross'] = side * (t['exit'] - t['entry']) / t['entry']
    t['net'] = side * (x_adj - e_adj) / e_adj
    t['date'] = D.dates[t['day'].to_numpy()]
    return t


def daily_returns(D, t):
    s = pd.Series(0.0, index=pd.Index(D.dates[D.ok]))
    if len(t):
        g = t.groupby('date')['net'].sum()
        s.loc[g.index] = g.values
    return s


# ----------------------------------------------------------------------------- statistics
def max_dd(eq):
    peak = np.maximum.accumulate(eq)
    dd = eq / peak - 1
    under = 0; longest = 0
    for a, b in zip(eq, peak):
        under = under + 1 if a < b else 0
        longest = max(longest, under)
    return float(dd.min()), int(longest)


def block_bootstrap(x, n=4000, mean_block=5, seed=11):
    rng = np.random.default_rng(seed)
    N = len(x)
    out = np.empty(n)
    pr = 1.0 / mean_block
    for i in range(n):
        idx = np.empty(N, int)
        j = rng.integers(N)
        for k in range(N):
            idx[k] = j
            j = rng.integers(N) if rng.random() < pr else (j + 1) % N
        out[i] = x[idx].mean()
    return out


def summarize(D, t, p, lev=1.0, boot=True):
    r = daily_returns(D, t)
    N = len(r)
    out = dict(sessions=int(N), trades=int(len(t)), days_traded=int((r != 0).sum()))
    if len(t) == 0 or N < 30:
        return out
    net = t['net'].to_numpy()
    out['mean_bps_per_trade'] = float(net.mean() * 1e4)
    out['gross_bps_per_trade'] = float(t['gross'].mean() * 1e4)
    out['tstat_trade'] = float(net.mean() / (net.std(ddof=1) / math.sqrt(len(net)))) if len(net) > 2 else None
    out['win_rate'] = float((net > 0).mean())
    w = net[net > 0]; l = net[net < 0]
    out['avg_win_bps'] = float(w.mean() * 1e4) if len(w) else None
    out['avg_loss_bps'] = float(l.mean() * 1e4) if len(l) else None
    out['profit_factor'] = float(w.sum() / -l.sum()) if len(l) and l.sum() != 0 else None
    x = r.to_numpy()
    out['mean_bps_per_session'] = float(x.mean() * 1e4)
    out['tstat_session'] = float(x.mean() / (x.std(ddof=1) / math.sqrt(N)))
    out['sharpe_ann'] = float(x.mean() / x.std(ddof=1) * math.sqrt(252)) if x.std() > 0 else None
    eq = np.cumprod(1 + lev * x)
    yrs = N / 252.0
    out['cagr_lev%g' % lev] = float(eq[-1] ** (1 / yrs) - 1)
    dd, long_uw = max_dd(eq)
    out['max_drawdown_lev%g' % lev] = dd
    out['longest_underwater_sessions'] = long_uw
    top = np.sort(x)[::-1]
    out['mean_bps_session_ex_top10'] = float(np.sort(x)[:-10].mean() * 1e4)
    out['share_of_profit_from_top10'] = float(top[:10].sum() / x.sum()) if x.sum() > 0 else None
    out['long_trades'] = int((t['side'] == 1).sum()); out['short_trades'] = int((t['side'] == -1).sum())
    out['long_mean_bps'] = float(t.loc[t.side == 1, 'net'].mean() * 1e4) if (t.side == 1).any() else None
    out['short_mean_bps'] = float(t.loc[t.side == -1, 'net'].mean() * 1e4) if (t.side == -1).any() else None
    by_year = {}
    for y in sorted(set(pd.Index(r.index).map(lambda d: d.year))):
        ry = r[[d.year == y for d in r.index]].to_numpy()
        by_year[int(y)] = dict(sessions=int(len(ry)), mean_bps_session=float(ry.mean() * 1e4), total_pct=float((np.prod(1 + ry) - 1) * 100))
    out['by_year'] = by_year
    if boot:
        bs = block_bootstrap(x)
        out['boot_mean_bps_session_ci95'] = [float(np.percentile(bs, 2.5) * 1e4), float(np.percentile(bs, 97.5) * 1e4)]
        out['boot_prob_mean_le_0'] = float((bs <= 0).mean())
    return out


def direction_placebo(t, reps=2000, seed=5, cost_bps=0.0):
    """Same trades, same times, directions randomly reassigned (long share preserved)."""
    rng = np.random.default_rng(seed)
    raw = ((t['exit'] - t['entry']) / t['entry']).to_numpy()
    side = t['side'].to_numpy()
    h = cost_bps / 2e4
    actual = float((side * raw).mean() - cost_bps / 1e4)
    sims = np.empty(reps)
    for i in range(reps):
        s = rng.permutation(side)
        sims[i] = (s * raw).mean() - cost_bps / 1e4
    return dict(actual_bps=actual * 1e4, placebo_mean_bps=float(sims.mean() * 1e4),
                p_value_ge_actual=float((sims >= actual).mean()))


def sigma_placebo(D, p, reps=100, seed=3):
    rng = np.random.default_rng(seed)
    sig = sigma_matrix(D, p.lookback)
    base = run(D, p, sig)['net'].mean() * 1e4
    valid = np.flatnonzero(D.ok & ~np.isnan(sig[:, 0]))
    sims = []
    for _ in range(reps):
        m = np.arange(len(D.dates))
        m[valid] = rng.permutation(valid)
        sims.append(run(D, p, sig, day_sig_map=m)['net'].mean() * 1e4)
    sims = np.array(sims)
    return dict(actual_bps=float(base), placebo_mean_bps=float(sims.mean()), p_value_ge_actual=float((sims >= base).mean()))


# ----------------------------------------------------------------------------- loaders
def load_alpaca_symbol(folder, symbol):
    frames = []
    for f in sorted(glob.glob(os.path.join(folder, f'{symbol}-*.json.gz'))):
        rows = json.load(gzip.open(f, 'rt'))
        if rows:
            frames.append(pd.DataFrame(rows))
    if not frames:
        return None
    d = pd.concat(frames)
    d['t'] = pd.to_datetime(d['t'], utc=True)
    d = d.set_index('t')[['o', 'h', 'l', 'c', 'v']]
    return d[~d.index.duplicated()].sort_index()


def load_mt5_csv(path, broker_tz='Europe/Athens'):
    """MetaTrader 5 'Export bars' file: tab separated <DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> ..."""
    d = pd.read_csv(path, sep='\t')
    d.columns = [c.strip('<>').lower() for c in d.columns]
    ts = pd.to_datetime(d['date'].astype(str) + ' ' + d['time'].astype(str))
    d.index = ts.dt.tz_localize(broker_tz, ambiguous='NaT', nonexistent='NaT')
    d = d[d.index.notna()]
    d = d.rename(columns={'open': 'o', 'high': 'h', 'low': 'l', 'close': 'c', 'tickvol': 'v'})
    return d[['o', 'h', 'l', 'c', 'v']]


def session_check(df):
    """Fail loudly if the clock is wrong: volume must peak at the 09:30 New York bar."""
    x = df.copy(); x.index = x.index.tz_convert(NY)
    mod = np.asarray(x.index.hour * 60 + x.index.minute - 570)
    m = (mod >= -30) & (mod < RTH)          # exclude the 16:00 closing-auction print
    vol = pd.Series(x['v'].to_numpy()[m], index=mod[m]).groupby(level=0).mean()
    pk = int(vol.idxmax())
    # the open must be a volume spike, far above mid-session and above the minute before it
    mid = float(vol.loc[60:330].median())
    open_v = float(vol.loc[0:2].max()) if len(vol.loc[0:2]) else 0.0
    pre = float(vol.loc[-5:-1].max()) if len(vol.loc[-5:-1]) else 0.0
    return pk, bool(open_v > 2 * mid and open_v > pre)


def minute_spacing(df):
    """Most common gap between consecutive bars in minutes (1 = true one-minute data)."""
    return float(pd.Series(df.index[1:] - df.index[:-1]).dt.total_seconds().div(60).round().mode().iloc[0])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--alpaca-dir'); ap.add_argument('--symbols', nargs='*')
    ap.add_argument('--csv'); ap.add_argument('--broker-tz', default='Europe/Athens')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    print('use run_noise_area.py for full runs')
