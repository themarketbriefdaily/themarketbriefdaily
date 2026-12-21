"""Score the public VideoConviction dataset (Georgia Tech, CC BY-NC 4.0) with the same method as the creator scorecard.

Why: it holds stock recommendations from 22 YouTube finance channels (2018 to 2024), labelled by human experts, so there is no
YouTube scraping and no IP block. It is small (about 687 labelled segments in total) and ends in December 2024.

    python scripts/videoconviction_import.py --list          # which channels are in it, and which of ours
    python scripts/videoconviction_import.py                 # score every BUY/SELL call vs VWRP and rank the channels
    python scripts/videoconviction_import.py --file data.parquet   # use a downloaded copy instead of the Hugging Face download

Needs:  pip install datasets yfinance   (datasets is only needed without --file). Research only; no orders.
"""
import argparse, csv, json, re
from datetime import datetime, timezone
from pathlib import Path

import creator_scorecard as cs

try:
    import creators_config
    OURS = {v['id']: k for k, v in creators_config.CREATORS.items()}
except Exception:  # pragma: no cover
    OURS = {}
SYMBOL = re.compile(r'^[A-Z][A-Z0-9.\-]{0,6}$')


def norm_action(a):
    a = str(a or '').strip().lower()
    return 'BUY' if a.startswith('buy') else ('SELL' if a.startswith('sell') else None)


def slug(title):
    return re.sub(r'[^a-z0-9]+', '-', str(title or 'unknown').lower()).strip('-') or 'unknown'


def load_rows(file=None):
    if file:
        p = Path(file)
        if p.suffix == '.json':
            data = json.loads(p.read_text(encoding='utf-8'))
            return data if isinstance(data, list) else list(data.get('rows', []))
        if p.suffix == '.csv':
            with open(p, newline='', encoding='utf-8') as f:
                return list(csv.DictReader(f))
        import pandas as pd
        return pd.read_parquet(p).to_dict('records')
    from datasets import load_dataset
    ds = load_dataset('gtfintechlab/VideoConviction')
    return [dict(r) for split in ds.values() for r in split]


def channel_table(rows):
    """Channels in the dataset with their number of buy/sell calls, flagged if they are one of ours."""
    out = {}
    for r in rows:
        cid = r.get('channelId') or ''
        e = out.setdefault(cid, {'channelId': cid, 'title': r.get('channelTitle'), 'calls': 0, 'ours': OURS.get(cid)})
        if norm_action(r.get('action')):
            e['calls'] += 1
    return sorted(out.values(), key=lambda e: -e['calls'])


RENAMED = {'SQ': 'XYZ', 'FB': 'META', 'GPS': 'GAP', 'SPLG': 'SPYM'}  # companies/funds that changed ticker (Gap Aug 2024, SPLG Oct 2025)


def to_calls(rows, prices=None, min_conviction=None):
    """Turn labelled rows into scored calls. Entry = first close after the video date, same as the creator scorecard."""
    prices = prices or cs.yahoo_history
    cache, calls, skipped = {}, [], {'noAction': 0, 'badTicker': 0, 'noDate': 0}
    dates = [str(r.get('publishedAt') or '')[:10] for r in rows if r.get('publishedAt')]
    start = (datetime.fromisoformat(min(dates)) if dates else datetime(2018, 1, 1)).date().isoformat()

    def hist(sym):
        if sym not in cache:
            try:
                cache[sym] = prices(sym, start)
            except Exception:
                cache[sym] = []
        return cache[sym]

    for r in rows:
        action = norm_action(r.get('action'))
        if not action:
            skipped['noAction'] += 1
            continue
        sym = str(r.get('ticker_name') or '').strip().upper().lstrip('$')
        sym = RENAMED.get(sym, sym).replace('.', '-')
        if not SYMBOL.match(sym):
            skipped['badTicker'] += 1
            continue
        pub = str(r.get('publishedAt') or '')
        if not pub:
            skipped['noDate'] += 1
            continue
        try:
            conv = float(r.get('conviction_score'))
        except (TypeError, ValueError):
            conv = None
        if min_conviction is not None and (conv is None or conv < min_conviction):
            continue
        creator = OURS.get(r.get('channelId')) or ('vc-' + slug(r.get('channelTitle')))
        entry, rets = cs.forward(hist(sym), pub)
        bench = cs.forward(hist('VWRP.L'), pub)[1]
        sign = 1 if action == 'BUY' else -1
        ex = {h: (sign * (rets[h] - bench[h]) if rets[h] is not None and bench[h] is not None else None) for h in cs.HORIZONS}
        calls.append({'creator': creator, 'channelTitle': r.get('channelTitle'), 'symbol': sym, 'action': action, 'publishedAt': pub,
                      'conviction': conv, 'status': 'rule_match' if entry else 'no_price', 'entryDate': entry, 'excessVsVWRP': ex})
    return calls, skipped


def coverage(calls):
    out = {}
    for c in calls:
        t = out.setdefault(c['creator'], [0, 0])
        t[1] += 1
        if c['status'] == 'rule_match':
            t[0] += 1
    return out


def run(file=None, min_conviction=None, out_dir=None, min_calls=10, min_months=3):
    rows = load_rows(file)
    calls, skipped = to_calls(rows, min_conviction=min_conviction)
    titles = {c['creator']: c.get('channelTitle') for c in calls}
    ranking = cs.rank(calls, min_calls=min_calls, min_months=min_months)
    for row in ranking['creators']:
        row['title'] = titles.get(row['creator'])
    report = {'generatedAt': datetime.now(timezone.utc).isoformat(), 'source': 'VideoConviction (Georgia Tech, CC BY-NC 4.0), expert-labelled',
              'note': 'Small sample per channel and it ends in December 2024. A guide to who is worth tracking, not proof. Research only.',
              'skipped': skipped, 'coverage': coverage(calls), 'rowsRead': len(rows), 'ranking': ranking}
    out = Path(out_dir or cs.RUNTIME / 'copy-research')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'videoconviction-ranking.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--file'); ap.add_argument('--list', action='store_true')
    ap.add_argument('--min-conviction', type=float); ap.add_argument('--min-calls', type=int, default=10)
    a = ap.parse_args()
    if a.list:
        for e in channel_table(load_rows(a.file)):
            print(f"{e['calls']:4d}  {e['title']}  {'<- ours: ' + e['ours'] if e['ours'] else ''}")
    else:
        rep = run(a.file, a.min_conviction, min_calls=a.min_calls)
        print(f"{rep['rowsRead']} rows read; skipped {rep['skipped']}")
        cov = rep.get('coverage', {})
        print('Price coverage (calls with usable prices / all calls). Missing ones are mostly delisted or bankrupt stocks, so low coverage flatters the creator:')
        for k, v in sorted(cov.items(), key=lambda kv: kv[1][0] / max(kv[1][1], 1)):
            print(f"  {k:<40} {v[0]}/{v[1]}  ({100 * v[0] // max(v[1], 1)}%)")
        for c in rep['ranking']['creators']:
            f = lambda v, pc=True: 'n/a' if v is None else (f'{v * 100:.1f}%' if pc else f'{v}')
            print(f"{(c['score'] if c['score'] is not None else '-'):>5}  {c['creator']:<32} calls {c['scored']:>3}  avg excess {f(c['avgExcess'])}  beat VWRP {f(c['hitRate'])}  worst slide {f(c['maxDrawdown'])}  positive months {f(c['consistency'])}")
