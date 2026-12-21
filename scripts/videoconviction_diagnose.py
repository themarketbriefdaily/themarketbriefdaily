"""Why do some VideoConviction calls have no price? Classifies every ticker and writes a CSV.

    python scripts/videoconviction_diagnose.py

Reasons: ok, transient (failed once, worked on retry = rate limit), no_data (Yahoo has nothing: delisted, renamed or bad symbol),
late_start (first price is after the call), ends_early (price history stops before the 3-month mark: delisted or taken over).
"""
import csv, time
from collections import Counter, defaultdict
from pathlib import Path

import creator_scorecard as cs
import videoconviction_import as vc

H3 = cs.HORIZONS['3m']


def fetch(sym, tries=3):
    import yfinance as yf
    first_ok = None
    for k in range(tries):
        try:
            df = yf.Ticker(sym).history(period='max', auto_adjust=True)
            bars = [(i.date().isoformat(), float(c)) for i, c in zip(df.index, df['Close'])]
        except Exception:
            bars = []
        if bars:
            return bars, ('transient' if k else 'ok')
        time.sleep(1.5 * (k + 1))
    return [], 'no_data'


def classify(bars, fetched, pub):
    if not bars:
        return 'no_data'
    day = pub[:10]
    if bars[0][0] > day:
        return 'late_start'
    idx = next((k for k, (d, _) in enumerate(bars) if d > day), None)
    if idx is None or idx + H3 >= len(bars):
        return 'ends_early'
    return 'transient' if fetched == 'transient' else 'ok'


def main():
    rows = vc.load_rows()
    calls = []
    for r in rows:
        action = vc.norm_action(r.get('action'))
        sym = str(r.get('ticker_name') or '').strip().upper().lstrip('$')
        sym = vc.RENAMED.get(sym, sym).replace('.', '-')
        pub = str(r.get('publishedAt') or '')
        if action and vc.SYMBOL.match(sym) and pub:
            calls.append((vc.OURS.get(r.get('channelId')) or 'vc-' + vc.slug(r.get('channelTitle')), sym, pub[:10]))
    syms = sorted({c[1] for c in calls})
    print(f'{len(calls)} calls, {len(syms)} distinct tickers; checking each on Yahoo (a few minutes)...')
    data = {s: fetch(s) for s in syms}
    why = Counter(); per_creator = defaultdict(Counter); per_ticker = defaultdict(Counter)
    for creator, sym, day in calls:
        bars, fetched = data[sym]
        reason = classify(bars, fetched, day)
        why[reason] += 1; per_creator[creator][reason] += 1; per_ticker[sym][reason] += 1
    print('\nAll calls by reason:', dict(why))
    print('\nPer creator (ok / no_data / ends_early / late_start / transient):')
    for c, cnt in sorted(per_creator.items(), key=lambda kv: -sum(kv[1].values())):
        n = sum(cnt.values())
        print(f"  {c:<42} n={n:<3} ok {cnt['ok'] + cnt['transient']:<3} no_data {cnt['no_data']:<3} ends_early {cnt['ends_early']:<3} late_start {cnt['late_start']:<3} -> unusable {100 * (n - cnt['ok'] - cnt['transient']) // n}%")
    out = Path(cs.RUNTIME / 'copy-research'); out.mkdir(parents=True, exist_ok=True)
    with open(out / 'videoconviction-missing.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['ticker', 'calls', 'reasons', 'first_price', 'last_price'])
        for s in syms:
            bars = data[s][0]
            w.writerow([s, sum(per_ticker[s].values()), dict(per_ticker[s]), bars[0][0] if bars else '', bars[-1][0] if bars else ''])
    bad = [s for s in syms if not data[s][0]]
    print(f'\n{len(bad)} tickers have no Yahoo data at all:', ' '.join(bad))
    print('Full list saved to', out / 'videoconviction-missing.csv')


if __name__ == '__main__':
    main()
