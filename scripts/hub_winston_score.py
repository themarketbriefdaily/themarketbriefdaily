"""Winston-style 0-100 business score, rebuilt to match Felix Prehn's Winston app.

Structure (from Winston's own score pages):
  Quality 30   gross margin 10, operating margin 10, ROCE 10
  Growth 20    sales YoY 5, EPS YoY 5, EPS consistency (8 quarters) 10
  Cash Flow 10 cash conversion 6, FCF margin 4
  Stability 10 debt/equity 5, interest cover 5
  Valuation 10 P/E 6, trailing-minus-forward P/E 4
  Ownership 15 insider ownership 10, institutional 5
  Dividends 5  yield 3, dividend growth 2   (left out when no dividend is paid)
Score = points earned / points of the included pillars x 100.

The point thresholds were read off Winston's published per-metric points for
554 stocks (snapshot 15 Nov 2026) and are checked in test_winston_score.py.
Inputs come from free Yahoo data, which is not Winston's provider (Financial
Modeling Prep), so individual numbers can still differ. Banks use a different
Winston rubric (ROE, NIM, efficiency, NPLs) that Yahoo cannot supply; they are
scored with the general rubric and flagged.
"""
import math

VERSION = 'winston-replica-1'

# (metric, max, steps, points below the first step, lower_is_better)
# Checked against Winston's own per-metric points for 552 stocks: 8,154 of 8,154 match
# (general rubric; Winston's separate bank metrics are not covered).
RULES = {
    'quality': [
        ('grossMargin', 10, [(15, 2), (25, 4), (40, 6), (55, 8), (70, 10)], 1, False),
        ('operatingMargin', 10, [(0, 2), (6, 4), (12, 6), (20, 8), (30, 10)], 0, False),
        ('roce', 10, [(0, 1), (5, 2), (8, 3), (12, 5), (15, 7), (20, 9), (25, 10)], 0, False),
    ],
    'growth': [
        ('salesYoY', 5, [(0, 1), (3, 2), (7, 3), (12, 4), (20, 5)], 0, False),
        ('epsYoY', 5, [(0, 1), (3, 2), (8, 3), (15, 4), (25, 5)], 0, False),
        ('epsConsistency', 10, [(25, 2), (50, 3), (62.5, 5), (75, 7), (87.5, 9), (100, 10)], 1, False),
    ],
    'cashflow': [
        ('cashConversion', 6, [(20, 1), (40, 2), (60, 3), (80, 4), (95, 5), (110, 6)], 0, False),
        ('fcfMargin', 4, [(0, 1), (6, 2), (12, 3), (20, 4)], 0, False),
    ],
    'stability': [
        ('debtToEquity', 5, [(3.0, 1), (2.0, 2), (1.0, 3), (0.6, 4), (0.3, 5)], 0, 'negative_is_best'),
        ('interestCover', 5, [(1, 1), (2, 2), (4, 3), (8, 4), (15, 5)], 0, False),
    ],
    'valuation': [
        ('pe', 6, [(45, 2), (30, 3), (20, 4), (15, 5), (9.999, 6)], 1, True),
        ('peDiff', 4, [(0, 1), (1, 2), (3, 3), (6, 4)], 0, False),
    ],
    'ownership': [
        ('insider', 10, [(0, 1), (0.3, 2), (1, 4), (2, 6), (5, 8), (10, 10)], 0, False),
        ('institutional', 5, [], 0, False),   # Winston currently reports N/A for this metric
    ],
    'dividends': [
        ('dividendYield', 3, [(0, 1), (2, 2), (4, 3)], 0, False),
        ('dividendGrowth', 2, [(3, 1), (10, 2)], 0, False),
    ],
}
PILLAR_MAX = {p: sum(r[1] for r in rs) for p, rs in RULES.items()}

def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)

def points(value, steps, base, lower_is_better):
    """Step function. Missing value -> 0. Lower-is-better metrics need value >= 0
    (negative P/E or negative equity earn nothing)."""
    if not _finite(value): return 0
    if lower_is_better:                       # steps are (cap, points) with caps getting tighter
        if value < 0: return steps[-1][1] if lower_is_better == 'negative_is_best' else 0
        got = base
        for cap, p in steps:
            if value <= cap: got = p
        return got
    got = base
    for threshold, p in steps:
        if value >= threshold: got = p
    return got

def score(facts):
    """facts: metric -> value (percent units, e.g. 45.2 for 45.2%), plus optional
    'paysDividend' and 'isBank'.  Returns Winston-shaped breakdown."""
    pillars, earned, available = [], 0, 0
    for pillar, rules in RULES.items():
        if pillar == 'dividends' and not facts.get('paysDividend'): included = False
        elif pillar == 'ownership' and not _finite(facts.get('insider')): included = False
        else: included = True
        metrics = {}
        raw = 0
        for name, mx, steps, base, lower in rules:
            p = points(facts.get(name), steps, base, lower)
            metrics[name] = {'value': facts.get(name), 'points': p, 'max': mx}
            raw += p
        pillars.append({'key': pillar, 'raw': raw, 'max': PILLAR_MAX[pillar], 'included': included, 'metrics': metrics})
        if included: earned += raw; available += PILLAR_MAX[pillar]
    return {'version': VERSION, 'score': round(100 * earned / available) if available else None,
            'total': earned, 'rawMax': available, 'pillars': pillars, 'isBank': bool(facts.get('isBank')),
            'scope': 'Replica of the Winston Score structure and thresholds from free Yahoo data; not Winston\'s own number. Banks are scored with the general rubric.'}


# ---------------------------------------------------------------- inputs from Yahoo
def _row(frame, *names):
    if frame is None or getattr(frame, 'empty', True): return None
    for n in names:
        if n in frame.index:
            vals = [float(v) if _finite(_f(v)) else None for v in frame.loc[n].tolist()]
            return vals
    return None

def _f(v):
    try: return float(v)
    except (TypeError, ValueError): return None

def _ttm(vals, start=0):
    if not vals or len(vals) < start + 4: return None
    part = vals[start:start + 4]
    return sum(part) if all(v is not None for v in part) else None

def _pct(a, b):
    return (a / b - 1) * 100 if _finite(a) and _finite(b) and b > 0 else None

def facts(symbol):
    """Collect the Winston inputs for one symbol from Yahoo (yfinance). Percent units."""
    import yfinance as yf
    t = yf.Ticker(symbol)
    try: info = t.get_info() or {}
    except Exception: info = {}
    qi = t.quarterly_income_stmt; qb = t.quarterly_balance_sheet; qc = t.quarterly_cashflow
    ai = t.income_stmt
    rev = _row(qi, 'Total Revenue', 'Operating Revenue'); gp = _row(qi, 'Gross Profit')
    op = _row(qi, 'Operating Income'); ebit = _row(qi, 'EBIT') or op
    ni = _row(qi, 'Net Income', 'Net Income Common Stockholders')
    intexp = _row(qi, 'Interest Expense', 'Interest Expense Non Operating')
    ocf = _row(qc, 'Operating Cash Flow'); capex = _row(qc, 'Capital Expenditure'); fcf = _row(qc, 'Free Cash Flow')
    # Yahoo often leaves a NaN in one of the last four quarters; use the latest annual report when that happens.
    ac = t.cashflow
    def T(q, *names, frame=ai):
        v = _ttm(q)
        if v is not None: return v
        a = _row(frame, *names)
        return a[0] if a and _finite(a[0]) else None
    R = T(rev, 'Total Revenue', 'Operating Revenue'); G = T(gp, 'Gross Profit')
    O = T(op, 'Operating Income'); E = T(ebit, 'EBIT', 'Operating Income'); N = T(ni, 'Net Income', 'Net Income Common Stockholders')
    if G is None and _finite(_f(info.get('grossMargins'))) and _finite(R): G = _f(info['grossMargins']) * R
    if O is None and _finite(_f(info.get('operatingMargins'))) and _finite(R): O = _f(info['operatingMargins']) * R
    out = {}
    out['grossMargin'] = G / R * 100 if _finite(G) and _finite(R) and R > 0 else None
    out['operatingMargin'] = O / R * 100 if _finite(O) and _finite(R) and R > 0 else None
    assets = (_row(qb, 'Total Assets') or [None])[0]; curl = (_row(qb, 'Current Liabilities') or [None])[0]
    cap = assets - curl if _finite(assets) and _finite(curl) else None
    out['roce'] = E / cap * 100 if _finite(E) and _finite(cap) and cap > 0 else None
    # Growth: trailing 4 quarters vs the 4 before; fall back to the last two annual reports.
    out['salesYoY'] = _pct(R, _ttm(rev, 4)) if _ttm(rev, 4) else _pct(*(_row(ai, 'Total Revenue') or [None, None])[:2])
    eps = []
    try:
        ed = t.get_earnings_dates(limit=24)
        if ed is not None and not ed.empty and 'Reported EPS' in ed:
            eps = [float(v) for v in ed['Reported EPS'].dropna().tolist()]   # newest first
    except Exception: pass
    if len(eps) >= 8: out['epsYoY'] = _pct(sum(eps[:4]), sum(eps[4:8])) if sum(eps[4:8]) > 0 else None
    else: out['epsYoY'] = _pct(*((_row(ai, 'Diluted EPS') or [None, None])[:2]))
    if len(eps) >= 9:
        n = min(8, len(eps) - 4)
        out['epsConsistency'] = 100 * sum(eps[i] > eps[i + 4] for i in range(n)) / n
    O_cf = T(ocf, 'Operating Cash Flow', frame=ac)
    if O_cf is None and _finite(_f(info.get('operatingCashflow'))): O_cf = _f(info['operatingCashflow'])
    out['cashConversion'] = O_cf / N * 100 if _finite(O_cf) and _finite(N) and N > 0 else None
    F = T(fcf, 'Free Cash Flow', frame=ac)
    if F is None:
        cx = T(capex, 'Capital Expenditure', frame=ac)
        F = O_cf - abs(cx) if _finite(O_cf) and cx is not None else _f(info.get('freeCashflow'))
    out['fcfMargin'] = F / R * 100 if _finite(F) and _finite(R) and R > 0 else None
    debt = (_row(qb, 'Total Debt') or [None])[0]; eq = (_row(qb, 'Stockholders Equity', 'Common Stock Equity') or [None])[0]
    out['debtToEquity'] = (debt or 0) / eq if _finite(eq) and eq > 0 else None
    I = T(intexp, 'Interest Expense', 'Interest Expense Non Operating')
    out['interestCover'] = 100.0 if not I else (min(E / abs(I), 1000) if _finite(E) else None)
    tpe, fpe = _f(info.get('trailingPE')), _f(info.get('forwardPE'))
    out['pe'] = tpe if _finite(tpe) and tpe > 0 else None
    out['peDiff'] = tpe - fpe if _finite(tpe) and _finite(fpe) and tpe > 0 and fpe > 0 else None
    ins = _f(info.get('heldPercentInsiders'))
    out['insider'] = ins * 100 if _finite(ins) else None
    try:
        div = t.dividends
        price = _f(info.get('currentPrice') or info.get('regularMarketPrice'))
        if div is not None and len(div):
            import pandas as pd
            end = div.index.max(); last = div[div.index > end - pd.Timedelta(days=365)].sum()
            prev = div[(div.index <= end - pd.Timedelta(days=365)) & (div.index > end - pd.Timedelta(days=730))].sum()
            recent = (pd.Timestamp.now(tz=end.tz) - end).days < 400
            out['paysDividend'] = bool(recent and last > 0)
            out['dividendYield'] = last / price * 100 if out['paysDividend'] and _finite(price) and price > 0 else None
            out['dividendGrowth'] = _pct(last, prev) if out['paysDividend'] else None
        else: out['paysDividend'] = False
    except Exception: out['paysDividend'] = False
    out['isBank'] = 'bank' in str(info.get('industry', '')).lower()
    return out

def score_symbol(symbol):
    f = facts(symbol); s = score(f); s['symbol'] = symbol; s['facts'] = f
    return s


# ---------------------------------------------------------------- compare with a Winston snapshot
def compare(snapshot=None, limit=None, pause=0.3):
    """Score the snapshot's stocks with the replica (Yahoo inputs) and report how close
    each pillar and the total land to Winston's own numbers."""
    import json, statistics, time
    from pathlib import Path
    try: from hub_research import RUNTIME
    except Exception: RUNTIME = Path.home() / 'AppData/Local/MarketBriefDaily/InvestmentHub'
    snapshot = snapshot or sorted((RUNTIME / 'winston').glob('winston-scores-*.json'))[-1]
    d = json.loads(Path(snapshot).read_text())
    keys = d['columns'][6]
    rows = [r for r in d['rows'] if r[1] is not None and not r[5]][:limit]      # banks excluded
    diffs, pillar_diff, out = [], {k: [] for k in keys}, []
    for k, r in enumerate(rows, 1):
        try: s = score_symbol(r[0])
        except Exception as exc: out.append({'symbol': r[0], 'error': str(exc)[:120]}); continue
        mine = {p['key']: p['raw'] for p in s['pillars']}
        for key, w in zip(keys, r[6]):
            if w and w[2]: pillar_diff[key].append(mine[key] - w[0])
        if s['score'] is not None: diffs.append(s['score'] - r[1])
        out.append({'symbol': r[0], 'winston': r[1], 'replica': s['score'], 'facts': s['facts']})
        if k % 25 == 0: print(f'{k}/{len(rows)} scored')
        time.sleep(pause)
    a = [abs(x) for x in diffs]
    report = {'stocks': len(diffs), 'meanAbsDiff': statistics.mean(a) if a else None,
              'within5': sum(x <= 5 for x in a) / len(a) if a else None, 'within10': sum(x <= 10 for x in a) / len(a) if a else None,
              'pillarMeanAbsDiff': {k: statistics.mean(map(abs, v)) if v else None for k, v in pillar_diff.items()}}
    (RUNTIME / 'winston' / 'replica-compare.json').write_text(json.dumps({'report': report, 'rows': out}, default=str, indent=1))
    return report

if __name__ == '__main__':
    import argparse, json
    ap = argparse.ArgumentParser(description='Winston-replica score')
    ap.add_argument('symbols', nargs='*'); ap.add_argument('--compare', action='store_true'); ap.add_argument('--limit', type=int)
    a = ap.parse_args()
    if a.compare:
        r = compare(limit=a.limit)
        print(f"\nReplica vs Winston on {r['stocks']} stocks: average gap {r['meanAbsDiff']:.1f} points; "
              f"within 5 points {r['within5']*100:.0f}%, within 10 points {r['within10']*100:.0f}%")
        for k, v in r['pillarMeanAbsDiff'].items(): print(f"  {k:10} average gap {v:.1f}" if v is not None else f"  {k:10} n/a")
    for s in a.symbols:
        x = score_symbol(s); print(s, x['score'], {p['key']: f"{p['raw']}/{p['max']}{'' if p['included'] else ' (n/a)'}" for p in x['pillars']})
