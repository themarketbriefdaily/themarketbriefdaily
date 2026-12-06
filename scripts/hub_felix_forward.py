"""Frozen forward paper test of the Felix chart method. Research only: no orders, no broker, no paid AI, no capital.

Why this exists: the 2017-2026 backtest of felix-swings-v2 did not beat SPY, but a tight base after a big fall looked better
(a post-hoc observation, which a backtest cannot confirm). The only fair test is forward: rules frozen BEFORE any signal, every
signal from START_DATE onward logged once, nothing tuned afterwards. The spec hash is stored in the ledger and the program refuses
to run if SPEC is edited. To test different rules, start a new test (new version, new ledger).

Three arms are logged side by side:
  A_all            every felix-swings-v2 ENTRY READY (the control)
  B_after_decline  A plus the base formed after a prior decline of at least 20% (post-hoc hypothesis)
  C_felix_method   B plus his mechanical company checks: cash runway and revenue growth (institutional tailwind stays manual)

Run daily after refreshing the screen:   python scripts/hub_felix_forward.py            (update + report)
                                         python scripts/hub_felix_forward.py --report   (report only)
"""
import hashlib, json, math, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import hub_felix_patterns_v2 as F

SPEC = dict(version='felix-forward-v1', frozenOn='2026-11-15', startDate='2026-11-16', detector=F.VERSION, detectorRules=F.RULES,
            arms={'A_all': 'every ENTRY READY signal', 'B_after_decline': 'ENTRY READY and prior decline >= 20% (context after_decline)',
                  'C_felix_method': 'B and annual operating cash flow > 0 or rough runway >= 36 months, and annual revenue growth >= 10%'},
            entry='Next session open after the signal bar. Skipped if that open is at or below the stop.',
            stop='Detector stop (last swing low; base floor for multiple bottoms). Daily low at or below it exits at the stop, or at the open if gapped.',
            exit='Stop, or the next open after a completed close below the 50-day average.',
            costPerSide=0.001, notional='Equal size per trade; results are percentage returns in the security currency (no FX, no capital).',
            benchmark='SPY from the entry-day open to the exit-day close (last close if still open).',
            minClosedForVerdict=30, runwayMonths=36, minRevenueGrowth=0.10, bootstrap=dict(samples=5000, seed=11, level=0.90),
            rule='No rule, threshold or arm may change. A verdict needs at least 30 closed trades in an arm.')
SPEC_HASH = hashlib.sha256(json.dumps(SPEC, sort_keys=True, default=str).encode()).hexdigest()


def _empty():
    return dict(specHash=SPEC_HASH, specVersion=SPEC['version'], created=datetime.now(timezone.utc).isoformat(), signals={}, positions=[], runs=[])


def load_ledger(path):
    p = Path(path)
    if not p.exists():
        return _empty()
    led = json.loads(p.read_text(encoding='utf-8'))
    if led.get('specHash') != SPEC_HASH:
        raise ValueError('Forward-test rules changed since the ledger was created. Rules are frozen; start a new test instead.')
    return led


def save_ledger(path, led):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp'); tmp.write_text(json.dumps(led, indent=1), encoding='utf-8'); tmp.replace(p)


def company_checks(metrics):
    """Mechanical part of his three company checks. None means the data was unavailable (the arm then excludes the signal)."""
    if not metrics:
        return dict(available=False, passed=False)
    ocf, runway, growth = metrics.get('annualOperatingCashFlow'), metrics.get('roughOperatingCashRunwayMonths'), metrics.get('annualRevenueGrowth')
    if not isinstance(growth, (int, float)) or not isinstance(ocf, (int, float)):
        return dict(available=False, passed=False)
    cash_ok = ocf > 0 or (isinstance(runway, (int, float)) and runway >= SPEC['runwayMonths'])
    growth_ok = growth >= SPEC['minRevenueGrowth']
    return dict(available=True, cashRunway=cash_ok, revenueGrowth=growth_ok, institutionalTailwind='manual_unassessed', passed=bool(cash_ok and growth_ok), metrics=metrics)


def _arms(sig, fundamentals_fn, symbol):
    arms = ['A_all']
    if sig['context'] == 'after_decline':
        arms.append('B_after_decline')
        checks = company_checks(fundamentals_fn(symbol) if fundamentals_fn else None)
        sig['companyChecks'] = checks
        if checks['passed']:
            arms.append('C_felix_method')
    return arms


def _ma50(c, i):
    return float(np.mean(c[i - 49:i + 1])) if i >= 49 else None


def _settle(pos, sig, bars, c):
    """Advance one position using only completed bars. Entry at the open after the signal; stop and 50-day exits afterwards."""
    times = [b['time'] for b in bars]
    if pos['status'] == 'pending':
        nxt = next((i for i, t in enumerate(times) if t > sig['time']), None)
        if nxt is None:
            return
        b = bars[nxt]
        if b['open'] <= sig['stop']:
            pos.update(status='skipped_gap', note='Next open was at or below the stop')
            return
        pos.update(status='open', entryDate=b['time'], entry=b['open'], stop=sig['stop'], entryIndex=nxt)
    if pos['status'] == 'open':
        start = pos['entryIndex']
        if start >= len(times) or times[start] != pos['entryDate']:
            start = times.index(pos['entryDate']) if pos['entryDate'] in times else 0
        for i in range(start, len(bars)):
            b = bars[i]
            if i > start:
                m = _ma50(c, i - 1)
                if m is not None and c[i - 1] < m:
                    pos.update(status='closed', exitDate=b['time'], exit=b['open'], exitReason='ma50')
                    break
            if b['low'] <= pos['stop']:
                px = min(b['open'], pos['stop'])  # a gap below the stop fills at the open
                pos.update(status='closed', exitDate=b['time'], exit=px, exitReason='stop')
                break
        else:
            pos.update(lastDate=bars[-1]['time'], last=bars[-1]['close'])
        pos['entryIndex'] = start


def _spy_return(spy, a, b_date, closed):
    if not spy:
        return None
    times = [x['time'] for x in spy]
    if a not in times:
        return None
    i = times.index(a)
    j = times.index(b_date) if b_date in times else len(spy) - 1
    return spy[j]['close'] / spy[i]['open'] - 1


def update(bars_by_symbol, led, fundamentals_fn=None, spy_symbol='SPY'):
    """Log new signals and settle positions. Idempotent: running twice on the same data adds nothing."""
    new = 0
    for symbol, bars in bars_by_symbol.items():
        if len(bars) < 90 or bars[-1]['time'] < SPEC['startDate']:
            continue
        rows = F.scan_history(bars)
        c = np.array([b['close'] for b in bars])
        for r in rows:
            if r['state'] != 'entry_ready' or r['time'] < SPEC['startDate']:
                continue
            key = symbol + '|' + r['time']
            if key in led['signals']:
                continue
            busy = {p['arm'] for p in led['positions'] if p['symbol'] == symbol and p['status'] in ('pending', 'open')}
            sig = dict(key=key, symbol=symbol, time=r['time'], close=float(c[[b['time'] for b in bars].index(r['time'])]), trigger=r['trigger'],
                       stop=r['stop'], context=r['context'], shapeScore=r['shapeScore'], formation=r['formation']['type'],
                       sellingClimax=r['sellingClimax'], accumulation=r['accumulation'], relativeVolume=r['relativeVolume'])
            arms = [a for a in _arms(sig, fundamentals_fn, symbol) if a not in busy]
            sig['arms'] = arms
            led['signals'][key] = sig
            for a in arms:
                led['positions'].append(dict(arm=a, symbol=symbol, signal=key, status='pending'))
            new += 1
    for pos in led['positions']:
        if pos['status'] in ('pending', 'open'):
            bars = bars_by_symbol.get(pos['symbol'])
            if bars:
                _settle(pos, led['signals'][pos['signal']], bars, np.array([b['close'] for b in bars]))
    led['runs'].append(dict(at=datetime.now(timezone.utc).isoformat(), newSignals=new, symbols=len(bars_by_symbol)))
    led['runs'] = led['runs'][-60:]
    return new


def _bootstrap(values):
    b = SPEC['bootstrap']
    rng = np.random.default_rng(b['seed'])
    v = np.array(values)
    means = [rng.choice(v, len(v)).mean() for _ in range(b['samples'])]
    lo = (1 - b['level']) / 2
    return float(np.quantile(means, lo)), float(np.quantile(means, 1 - lo))


def report(led, bars_by_symbol=None):
    spy = (bars_by_symbol or {}).get('SPY')
    cost = 2 * SPEC['costPerSide']
    out = {}
    for arm in SPEC['arms']:
        ps = [p for p in led['positions'] if p['arm'] == arm]
        closed = [p for p in ps if p['status'] == 'closed']
        openp = [p for p in ps if p['status'] == 'open']
        ret = [p['exit'] / p['entry'] - 1 - cost for p in closed]
        exc = []
        for p, r in zip(closed, ret):
            s = _spy_return(spy, p['entryDate'], p['exitDate'], True)
            if s is not None:
                exc.append(r - s)
        o = dict(signals=len(ps), entered=len(closed) + len(openp), closed=len(closed), open=len(openp),
                 skippedGap=sum(p['status'] == 'skipped_gap' for p in ps), pending=sum(p['status'] == 'pending' for p in ps),
                 winRate=round(sum(r > 0 for r in ret) / len(ret), 3) if ret else None,
                 meanReturn=round(float(np.mean(ret)), 4) if ret else None, medianReturn=round(float(np.median(ret)), 4) if ret else None,
                 meanExcessVsSPY=round(float(np.mean(exc)), 4) if exc else None,
                 openMeanUnrealised=round(float(np.mean([p['last'] / p['entry'] - 1 for p in openp if 'last' in p])), 4) if any('last' in p for p in openp) else None)
        if len(closed) >= SPEC['minClosedForVerdict'] and exc:
            lo, hi = _bootstrap(exc)
            o['excessCI90'] = [round(lo, 4), round(hi, 4)]
            o['verdict'] = ('Beating SPY: the 90% interval for average excess return is above zero' if lo > 0 else
                            'Lagging SPY: the 90% interval is below zero' if hi < 0 else 'No demonstrated edge: the interval includes zero')
        else:
            o['verdict'] = 'Insufficient sample: %d of %d closed trades needed' % (len(closed), SPEC['minClosedForVerdict'])
        out[arm] = o
    return dict(spec=SPEC['version'], specHash=SPEC_HASH, startDate=SPEC['startDate'], generatedAt=datetime.now(timezone.utc).isoformat(),
                arms=out, caveat='Paper only. Post-hoc arms B and C are hypotheses; A is the control. Not investment advice.')


# ----------------------------------------------------------------------------- command line
def _saved_bars():
    import hub_equity_screener as screener
    out = {}
    for r in screener.records().values():
        if r.get('id') and r.get('eligibleForRanking'):
            try:
                out[r['symbol']] = screener.scanner.read(r['id'])['chart']
            except (OSError, ValueError, KeyError):
                pass
    return out


def _fundamentals(symbol):
    import hub_equity_screener as screener
    rec = screener.records().get(symbol)
    if not rec or not rec.get('id'):
        return None
    try:
        return screener.scanner.financial_filters(rec['id'])['metrics']
    except Exception:
        return None


def main(argv):
    import hub_felix_scanner as scanner
    path = scanner.ROOT / 'forward-test' / 'ledger.json'
    led = load_ledger(path)
    bars = _saved_bars()
    if '--report' not in argv:
        n = update(bars, led, _fundamentals)
        save_ledger(path, led)
        print(json.dumps(dict(newSignals=n, symbols=len(bars), ledger=str(path))))
    rep = report(led, bars)
    scanner.save(scanner.ROOT / 'forward-test' / 'report.json', rep)
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
