"""Backtest of felix-swings-v2 on the frozen 191-security universe used for the 9 Nov backtest.

Rules are frozen in SPEC below BEFORE the run; do not tune them after looking at the result.
Reuses the earlier backtest's data loader, FX handling, portfolio simulator and metrics so the two are
comparable (same costs, sizing, gross cap, next-open fills). Research only: no orders, no paid AI calls.

    python scripts/backtest_felix_v2.py            # downloads missing history (Yahoo, ~3 minutes first time)
    python scripts/backtest_felix_v2.py --offline  # cached history only
"""
import argparse, hashlib, json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import backtest_felix_patterns as old
import hub_felix_patterns_v2 as F

REPO = Path(__file__).resolve().parents[1]
SPEC = dict(version='felix-swings-v2-backtest-1', detector=F.VERSION, detectorRules=F.RULES, universe='outputs/felix-backtest-20261109/universe.json',
            evaluationStart=old.SPEC['evaluationStart'], end=old.SPEC['end'], capitalUSD=100000, riskFraction=.005, nameCap=.05, grossCap=.50,
            entry="Detector state 'entry_ready' on a completed daily bar; fill at the next observed open (no look-ahead).",
            stop="Detector stop (last swing low, or base floor for multiple bottoms); gap and intraday stop handling as before.",
            exits={'A_ma200': 'Stop, or next open after a close below the 200-day average (same as the 9 Nov backtest)',
                   'B_ma50': "Stop, or next open after a close below the 50-day average (closer to Felix's 'recovery' idea)"},
            costsPerSide=[.0005, .001, .002], periods={'development': ['2017-01-01', '2021-12-31'], 'later': ['2022-01-01', '2026-11-09']},
            caveats='Present-day universe (survivorship bias), retrospective vendor prices, dividends/tax excluded. Frozen before running.')


def signals_for(data):
    bars = data['bars']; sig = {}; below200 = {}; below50 = {}
    c = np.array([b['close'] for b in bars])
    for i in range(len(bars)):
        if i >= 199: below200[i] = c[i] < c[i - 199:i + 1].mean()
        if i >= 49: below50[i] = c[i] < c[i - 49:i + 1].mean()
    for i, r in enumerate(F.scan_history(bars), start=60):
        if r['state'] == 'entry_ready':
            sig[i] = dict(stop=r['stop'], score=r['shapeScore'], patterns=[r['formation']['type'], r['context']],
                          signalDate=bars[i]['time'], signalTS=bars[i]['closeTS'])
    return sig, below200, below50


def bench(spy):
    rows = [(b['time'], b['close']) for b in spy['bars'] if SPEC['evaluationStart'] <= b['time'] <= SPEC['end']]
    return old.metrics([(d, 100000 * v / rows[0][1]) for d, v in rows])


def period(selected, a, b):
    part = [(d, v) for d, v in selected if a <= d <= b]
    if len(part) < 2: return None
    return old.metrics([(d, 100000 * v / part[0][1]) for d, v in part])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--offline', action='store_true'); ap.add_argument('--out', default='outputs/felix-v2-backtest')
    args = ap.parse_args()
    out = REPO / args.out; out.mkdir(parents=True, exist_ok=True)
    cache = Path(os.environ.get('LOCALAPPDATA', str(out))) / 'MarketBriefDaily/Research/felix-backtest-20261109'; cache.mkdir(parents=True, exist_ok=True)
    old.dump(out / 'frozen-spec.json', SPEC)
    universe = json.loads((REPO / SPEC['universe']).read_text(encoding='utf-8'))['items']
    assets, coverage, fails = {}, [], 0
    for n, item in enumerate(universe, 1):
        sym = item['symbol']
        try:
            data = old.load_history(sym, cache, args.offline)
            if data['currency'] not in ('USD', 'GBP', 'GBp', 'GBX'): raise ValueError('Unsupported currency')
            if len(data['bars']) < 260: raise ValueError('Too little history')
            sig, b200, b50 = signals_for(data)
            assets[sym] = dict(data, signals=sig, below200=b200, below50=b50); fails = 0
            coverage.append(dict(symbol=sym, status='included', bars=len(data['bars']), signals=len(sig)))
        except Exception as e:
            fails += 1; coverage.append(dict(symbol=sym, status='unavailable', reason=str(e)[:160]))
            if fails >= 3 and not args.offline: raise RuntimeError('Three consecutive source failures; stopping (no bypass)')
        if n % 10 == 0: print(json.dumps(dict(stage='signals', processed=n, total=len(universe), included=len(assets))), flush=True)
        if not args.offline: time.sleep(.25)
    old.dump(out / 'coverage.json', coverage)
    fx = old.FX(old.load_history('GBPUSD=X', cache, args.offline))
    spy = assets['SPY']; results = {}; trades_out = {}
    for exit_name, key in (('A_ma200', 'below200'), ('B_ma50', 'below50')):
        run_assets = {s: dict(a, below=a[key]) for s, a in assets.items()}
        for cost in SPEC['costsPerSide']:
            label = '%s cost %.2f%%' % (exit_name, cost * 100)
            print(json.dumps(dict(stage='replay', scenario=label)), flush=True)
            run = old.simulate(run_assets, fx, cost)
            res, selected = old.evaluate(run, spy)
            res['periods'] = {k: period(selected, *v) for k, v in SPEC['periods'].items()}
            results[label] = res
            if cost == .001: trades_out[exit_name] = run['trades']
    spy_m = bench(spy); spy_m['periods'] = {k: period([(b['time'], b['close']) for b in spy['bars']], *v) for k, v in SPEC['periods'].items()}
    old9 = json.loads((REPO / 'outputs/felix-backtest-20261109/summary.json').read_text(encoding='utf-8'))['results'].get('Primary 0.10%/side')
    summary = dict(spec=SPEC, results=results, spyBuyAndHold=spy_m, previousDetector9Nov=old9,
                   signalsTotal=sum(len(a['signals']) for a in assets.values()), included=len(assets),
                   generatedAt=datetime.now(timezone.utc).isoformat(),
                   sourceSHA256=hashlib.sha256(Path(__file__).read_bytes() + Path(F.__file__).read_bytes()).hexdigest())
    old.dump(out / 'summary.json', summary)
    for k, t in trades_out.items(): old.dump(out / ('trades-%s.json' % k), t)
    pct = lambda x: '-' if x is None else '%.1f%%' % (100 * x)
    rows = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        k, pct(v['CAGR']), '%.2f' % (v['Sharpe'] or 0), pct(v['maxDD']), v['closedTrades'], pct(v['winRate']),
        ' / '.join(pct((v['periods'][p] or {}).get('CAGR')) for p in ('development', 'later'))) for k, v in results.items())
    sp = spy_m; o = old9 or {}
    html = ('<!doctype html><meta charset=utf-8><title>Felix v2 backtest</title><style>body{font:14px system-ui;background:#0b0f17;color:#ddd;padding:24px}'
            'td,th{padding:4px 10px;border-bottom:1px solid #333;text-align:right}td:first-child,th:first-child{text-align:left}</style>'
            '<h1>felix-swings-v2 backtest</h1><p>%s</p><table><tr><th>Scenario</th><th>CAGR</th><th>Sharpe</th><th>Max DD</th><th>Trades</th><th>Win rate</th><th>CAGR 2017-21 / 2022-26</th></tr>%s'
            '<tr><td>SPY buy and hold</td><td>%s</td><td>%.2f</td><td>%s</td><td></td><td></td><td>%s / %s</td></tr>'
            '<tr><td>Old detector (9 Nov), 0.10%%</td><td>%s</td><td>%.2f</td><td>%s</td><td>%s</td><td>%s</td><td></td></tr></table>'
            '<p>%s</p>') % (SPEC['entry'], rows, pct(sp['CAGR']), sp['Sharpe'] or 0, pct(sp['maxDD']),
                             pct((sp['periods']['development'] or {}).get('CAGR')), pct((sp['periods']['later'] or {}).get('CAGR')),
                             pct(o.get('CAGR')), o.get('Sharpe') or 0, pct(o.get('maxDD')), o.get('closedTrades', ''), pct(o.get('winRate')), SPEC['caveats'])
    (out / 'REPORT.html').write_text(html, encoding='utf-8')
    print(json.dumps(dict(report=str(out / 'REPORT.html'), primary={k: {m: v[m] for m in ('CAGR', 'Sharpe', 'maxDD', 'closedTrades')} for k, v in results.items() if '0.10' in k},
                          spy=dict(CAGR=sp['CAGR'], maxDD=sp['maxDD']))), flush=True)


if __name__ == '__main__':
    main()
