#!/usr/bin/env python3
"""Run the frozen noise-area test.

  index mode  : python run_noise_area.py index  --alpaca-dir DIR --symbol QQQ --out OUT
                python run_noise_area.py index  --csv FILE.csv --broker-tz Europe/Athens --out OUT   (MT5 export)
  basket mode : python run_noise_area.py basket --alpaca-dir DIR --out OUT          (plumbing check on stocks)
"""
import argparse, json, math, os, sys
from dataclasses import replace
import numpy as np
import pandas as pd
import noise_area as na

BASE = na.Params()
COSTS = [0.0, 0.5, 1.0, 2.0, 4.0]       # round-turn bps of price
REF_COST = 1.0


def series_stats(r, lev=1.0):
    x = r.to_numpy(float); N = len(x)
    if N < 30 or x.std(ddof=1) == 0:
        return dict(sessions=N)
    eq = np.cumprod(1 + lev * x)
    dd, uw = na.max_dd(eq)
    bs = na.block_bootstrap(x, n=2000)
    by_year = {}
    for y in sorted({d.year for d in r.index}):
        ry = r[[d.year == y for d in r.index]].to_numpy()
        by_year[int(y)] = dict(sessions=len(ry), mean_bps=float(ry.mean() * 1e4), total_pct=float((np.prod(1 + ry) - 1) * 100))
    return dict(sessions=N, mean_bps_session=float(x.mean() * 1e4), tstat=float(x.mean() / (x.std(ddof=1) / math.sqrt(N))),
                sharpe=float(x.mean() / x.std(ddof=1) * math.sqrt(252)), cagr=float(eq[-1] ** (252 / N) - 1),
                max_dd=dd, longest_underwater=uw, ex_top10_mean_bps=float(np.sort(x)[:-10].mean() * 1e4),
                top10_share=float(np.sort(x)[::-1][:10].sum() / x.sum()) if x.sum() > 0 else None,
                ci95_bps=[float(np.percentile(bs, 2.5) * 1e4), float(np.percentile(bs, 97.5) * 1e4)],
                p_mean_le_0=float((bs <= 0).mean()), by_year=by_year)


def battery(D, tag, out, light=False):
    """Everything on one instrument. Nothing is selected: every variant is reported."""
    res = {}
    sig = {lb: na.sigma_matrix(D, lb) for lb in (10, 14, 20, 30)}
    # 1. costs
    res['costs'] = {}
    for c in COSTS:
        t = na.run(D, replace(BASE, cost_bps=c), sig[14])
        res['costs'][str(c)] = na.summarize(D, t, BASE, boot=(c in (0.0, REF_COST)))
        if c == REF_COST:
            t.to_csv(os.path.join(out, f'{tag}-trades-cost{c}.csv'), index=False)
            na.daily_returns(D, t).to_csv(os.path.join(out, f'{tag}-daily-cost{c}.csv'), header=['ret'])
    ref = na.run(D, replace(BASE, cost_bps=REF_COST), sig[14])
    # 2. sensitivities at the reference cost (reported, not chosen)
    variants = {
        'delay1min': replace(BASE, delay=1), 'delay2min': replace(BASE, delay=2),
        'exit_every_minute': replace(BASE, exit_step=1), 'stateless_entry': replace(BASE, stateless=True),
        'no_reversal': replace(BASE, reverse=False), 'no_vwap_exit': replace(BASE, vwap_exit=False),
        'fade_the_rules': replace(BASE, fade=True),
    }
    for lb in (10, 20, 30):
        variants[f'lookback{lb}'] = replace(BASE, lookback=lb)
    for st in (15, 60):
        variants[f'step{st}'] = replace(BASE, step=st, exit_step=st)
    for mu in (0.8, 1.2):
        variants[f'band_x{mu}'] = replace(BASE, mult=mu)
    res['variants'] = {}
    for k, p in variants.items():
        t = na.run(D, replace(p, cost_bps=REF_COST), sig[p.lookback])
        s = na.summarize(D, t, p, boot=False)
        res['variants'][k] = {x: s.get(x) for x in ('trades', 'mean_bps_per_trade', 'tstat_trade', 'win_rate', 'mean_bps_per_session', 'tstat_session', 'sharpe_ann', 'max_drawdown_lev1', 'cagr_lev1')}
    # 3. placebos
    if len(ref):
        res['placebo_direction'] = na.direction_placebo(ref, cost_bps=REF_COST)
        if not light:
            res['placebo_sigma'] = na.sigma_placebo(D, replace(BASE, cost_bps=REF_COST), reps=60)
    # 4. long vs short, entry time buckets
    if len(ref):
        ref = ref.copy(); ref['entry_clock'] = (570 + ref['ei']).map(lambda m: f'{m // 60:02d}:{(m // 30) * 30 % 60:02d}')
        res['by_entry_half_hour'] = {k: dict(n=int(len(g)), mean_bps=float(g['net'].mean() * 1e4)) for k, g in ref.groupby('entry_clock')}
    res['sessions_ok'] = int(D.ok.sum()); res['sessions_total'] = int(len(D.dates))
    res['first'] = str(D.dates[D.ok][0]); res['last'] = str(D.dates[D.ok][-1])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['index', 'basket'])
    ap.add_argument('--alpaca-dir'); ap.add_argument('--symbol', default='QQQ')
    ap.add_argument('--csv'); ap.add_argument('--broker-tz', default='Europe/Athens')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.mode == 'index':
        df = na.load_mt5_csv(a.csv, a.broker_tz) if a.csv else na.load_alpaca_symbol(a.alpaca_dir, a.symbol)
        pk, ok = na.session_check(df)
        print('volume peaks at minute', pk, 'after 09:30 NY ->', 'clock OK' if ok else 'CLOCK LOOKS WRONG: stop')
        if not ok:
            sys.exit(2)
        D = na.make_days(df)
        res = battery(D, a.symbol, a.out)
        res['clock_peak_minute'] = pk
        json.dump(res, open(os.path.join(a.out, f'{a.symbol}-results.json'), 'w'), indent=1, default=str)
        print(json.dumps({k: res['costs'][k] for k in ('0.0', '1.0', '2.0')}, indent=1, default=str)[:3000])
        return
    # basket: per-symbol results are cached so the run can resume in short chunks
    import pickle, time
    t0 = time.time(); budget = float(os.environ.get('NA_BUDGET', '150'))
    syms = sorted({f.split('-')[0] for f in os.listdir(a.alpaca_dir) if f.endswith('.json.gz')})
    cache = os.path.join(a.out, 'cache'); os.makedirs(cache, exist_ok=True)
    for s in syms:
        f = os.path.join(cache, s + '.pkl')
        if os.path.exists(f):
            continue
        if time.time() - t0 > budget:
            print('budget reached; rerun to continue'); return
        df = na.load_alpaca_symbol(a.alpaca_dir, s)
        pk, ok = na.session_check(df)
        if not ok:
            pickle.dump(dict(skipped=True, peak=pk), open(f, 'wb')); print('SKIP', s, pk, flush=True); continue
        D = na.make_days(df)
        sig = na.sigma_matrix(D, 14)
        rec = dict(daily={}, trades={})
        for c in (0.0, 1.0, 2.0, 4.0):
            t = na.run(D, replace(BASE, cost_bps=c), sig)
            rec['daily'][c] = na.daily_returns(D, t)
            sm = na.summarize(D, t, BASE, boot=False)
            rec['trades'][c] = {k: sm.get(k) for k in ('trades', 'mean_bps_per_trade', 'tstat_trade', 'win_rate')}
        rec['sessions'] = int(D.ok.sum())
        pickle.dump(rec, open(f, 'wb')); print('done', s, rec['sessions'], flush=True)
    recs = {s: pickle.load(open(os.path.join(cache, s + '.pkl'), 'rb')) for s in syms}
    recs = {s: r for s, r in recs.items() if not r.get('skipped')}
    res = {'symbols': list(recs), 'per_symbol_at_1bp': {s: r['trades'][1.0] for s, r in recs.items()}}
    for c in (0.0, 1.0, 2.0, 4.0):
        pan = pd.DataFrame({s: r['daily'][c] for s, r in recs.items()})
        r = pan.mean(axis=1, skipna=True)
        res[f'basket_cost{c}'] = series_stats(r)
        if c == REF_COST:
            r.to_csv(os.path.join(a.out, 'basket-daily-cost1.csv'), header=['ret'])
    res['symbols_positive_at_1bp'] = int(sum(1 for r in recs.values() if (r['trades'][1.0]['mean_bps_per_trade'] or 0) > 0))
    json.dump(res, open(os.path.join(a.out, 'basket-results.json'), 'w'), indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k.startswith('basket')}, indent=1, default=str)[:4000])
    print('positive at 1bp:', res['symbols_positive_at_1bp'], 'of', len(recs))


if __name__ == '__main__':
    main()
