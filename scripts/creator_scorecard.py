"""Creator call scorecard: free, rule-based extraction of creators' own BUY/SELL calls from saved
transcripts, then forward returns vs VWRP and SPY. No paid AI. Optional local Ollama check (free).

Run on the Windows PC (needs internet for prices):
    python scripts/creator_scorecard.py                      # rules only
    python scripts/creator_scorecard.py --ollama qwen3.5:4b  # rules + local model confirmation
Writes <hub runtime>/copy-research/scorecard.json and scorecard.csv. Research only, no orders.
"""
import argparse, csv, json, re, sqlite3, shutil, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
try:
    from hub_research import RUNTIME
except Exception:  # pragma: no cover
    RUNTIME = Path.home() / 'AppData/Local/MarketBriefDaily/InvestmentHub'
UNIVERSE = ROOT / 'config' / 'equity-screen-universe.json'
HORIZONS = {'1m': 21, '3m': 63, '6m': 126}
BENCH = {'VWRP': 'VWRP.L', 'SPY': 'SPY'}
try:
    from creators_config import archives
    ARCHIVES = archives()
except Exception:  # pragma: no cover
    ARCHIVES = {'felix': 'felix-transcript-archive', 'financial-education': 'financial-education-transcript-archive'}

# Spoken names that differ from the directory name.
EXTRA_ALIASES = {'google': 'GOOGL', 'alphabet': 'GOOGL', 'facebook': 'META', 'meta platforms': 'META', 'berkshire': 'BRK-B',
                 'berkshire hathaway': 'BRK-B', 'rolls royce': 'RR.L', 'rolls-royce': 'RR.L', 'tesla': 'TSLA', 'nvidia': 'NVDA',
                 'amazon': 'AMZN', 'microsoft': 'MSFT', 'palantir': 'PLTR', 'netflix': 'NFLX', 'agnico': 'AEM', 'agnico eagle': 'AEM',
                 'wheaton': 'WPM', 'wheaton precious': 'WPM', 'southern copper': 'SCCO', 'rigetti': 'RGTI', 'tenable': 'TENB',
                 'oklo': 'OKLO', 'shopify': 'SHOP', 'gold miners etf': 'GDX', 'gdx': 'GDX'}
# Names that are ordinary words: only count them next to 'stock', 'shares' or 'company'.
AMBIGUOUS = {'target', 'block', 'snap', 'gap', 'ford', 'visa', 'apple', 'oracle', 'shell', 'next', 'monster', 'match', 'ball',
             'progressive', 'general', 'american', 'united', 'international', 'first', 'public', 'global', 'best buy', 'fox',
             'news', 'hp', 'ge', 'ross', 'lowe', 'equity', 'realty', 'energy', 'gold', 'copper', 'silver', 'stock', 'cash',
             # index / exchange / data-source names that are usually not the company being discussed
             'nasdaq', 'cme', 's&p global', 'goldman sachs', 'morgan stanley', 'jpmorgan chase', 'bank of america', 'blackrock', 'moody s', 'msci'}
SUFFIX = re.compile(r'\b(inc|incorporated|corp|corporation|co|company|plc|ltd|limited|holdings?|group|the|class [a-c]|sa|nv|ag|se)\b\.?', re.I)

_LEAD = r"\b(?:i|we)(?:'ve| have|'m| am| just| also|'re)?\s*(?:just |also |recently |actually )?"
BUY = re.compile(_LEAD + r"(?:bought|buy(?:ing)?|purchased|added(?: to)?|adding(?: to)?|picked up|loaded up(?: on)?|started a position|opened a position|took a position)\b", re.I)
SELL = re.compile(_LEAD + r"(?:sold|sell(?:ing)?|trimmed|trimming|took profits?|taking profits?|exited|dumped|got out of|closed (?:my|the|our) position)\b", re.I)
HEDGE = re.compile(r"\b(can i|could i|should we|if i|if we|would i|i would|i'd|i might|i may|might|maybe|not (?:buying|selling)|didn't|did not|never|wouldn't|don't|do not|should i|thinking about|considering|hypothetical|for example|let's say|imagine|years ago|back in (?:19|20)\d\d)\b", re.I)
CONTEXT = re.compile(r'\b(stock|stocks|shares|company|position|ticker)\b', re.I)


def clean_name(name):
    n = SUFFIX.sub(' ', name.lower())
    n = re.sub(r'[^a-z0-9&\-\s]', ' ', n)
    return re.sub(r'\s+', ' ', n).strip()


def aliases(universe_items):
    out = {}
    for it in universe_items:
        n = clean_name(it.get('name', ''))
        if len(n) >= 3:
            out.setdefault(n, it['symbol'])
    out.update(EXTRA_ALIASES)
    return out


def find_companies(text, alias_map):
    low = ' ' + re.sub(r'[^a-z0-9&\-\s]', ' ', text.lower()) + ' '
    low = re.sub(r'\s+', ' ', low)
    hits = []
    for name, sym in alias_map.items():
        i = low.find(' ' + name + ' ')
        if i < 0:
            continue
        if name in AMBIGUOUS and not CONTEXT.search(text):
            continue
        hits.append((i, sym, name))
    return hits


def extract(segments, alias_map, window=1):
    """Candidate creator calls: a first-person BUY/SELL phrase with a named company within +/- window segments."""
    calls = {}
    for i, seg in enumerate(segments):
        t = seg.get('text', '')
        for action, rx in (('BUY', BUY), ('SELL', SELL)):
            m = rx.search(t)
            if not m:
                continue
            lo, hi = max(0, i - window), min(len(segments), i + window + 1)
            ctx = ' '.join(s.get('text', '') for s in segments[lo:hi])
            same = find_companies(t, alias_map)
            offset = 0 if same else len(' '.join(s.get('text', '') for s in segments[lo:i])) + 1
            verb = offset + m.start()
            near = same or [h for h in find_companies(ctx, alias_map) if verb - 10 <= h[0] <= verb + 90]
            if not near:
                continue
            _, sym, name = min(near, key=lambda h: abs(h[0] - verb))
            if (sym, action) in calls:
                continue
            hedged = bool(HEDGE.search(t if same else ctx))
            calls[(sym, action)] = {'symbol': sym, 'action': action, 'matchedName': name,
                                    'timestampSeconds': round(float(seg.get('start', 0)), 1), 'quote': ctx[:400],
                                    'confidence': 'low' if hedged else ('high' if same else 'medium'), 'hedged': hedged}
    return list(calls.values())


def featured(segments, alias_map, min_mentions=3):
    """Companies a video dwells on: named in at least min_mentions separate caption lines."""
    counts, first = {}, {}
    for seg in segments:
        per_line = {}
        for _, sym, name in find_companies(seg.get('text', ''), alias_map):
            per_line.setdefault(sym, name)  # one count per caption line, however many aliases match
        for sym, name in per_line.items():
            counts[sym] = counts.get(sym, 0) + 1
            first.setdefault(sym, (round(float(seg.get('start', 0)), 1), name, seg.get('text', '')[:200]))
    return [{'symbol': s, 'action': 'BUY', 'kind': 'featured', 'mentions': n, 'matchedName': first[s][1], 'timestampSeconds': first[s][0],
             'quote': first[s][2], 'confidence': 'featured', 'hedged': False} for s, n in counts.items() if n >= min_mentions]


# --- Transcript sentiment ---------------------------------------------------------------------------------------------
# A creator does not have to say "I bought it". If they dwell on a company and the tone is clearly positive we count it as a
# lean BUY; clearly negative, a lean AVOID (scored like a SELL: right if the stock lagged VWRP). Mixed or flat tone is NEUTRAL
# and not scored. This is a simple word-list reading of auto captions: inferred, not stated, and it is kept apart from the
# explicit calls above.
STRONG_BULL = ('strong buy', 'would buy', "i'd buy", 'buying this', 'undervalued', 'no brainer', 'no-brainer', 'love this', 'love the')
STRONG_BEAR = ('stay away', 'red flag', 'not buying', "wouldn't buy", 'would not buy', 'not a buy', 'overvalued', 'avoid', 'overpriced', 'sell this')
BULL = {'bullish', 'great', 'strong', 'excellent', 'opportunity', 'accumulate', 'upside', 'growth', 'cheap', 'compounder', 'moat', 'winner',
        'attractive', 'confident', 'outperform', 'impressive', 'bargain', 'conviction', 'love', 'buy', 'buying'}
BEAR = {'bearish', 'weak', 'declining', 'dangerous', 'trap', 'worried', 'bubble', 'crash', 'downside', 'struggling', 'disappointing',
        'dilution', 'expensive', 'risky', 'sell', 'selling', 'falling', 'concerned'}
NEGATE = {'not', 'no', 'never', "n't", 'isnt', "isn't", 'dont', "don't", 'wouldnt', "wouldn't", 'hardly'}
LEAN_AT = 3  # net score needed either way
# Evidence of an actual thesis (not just enthusiasm): fundamentals and valuation talk near the stock. A word-count proxy only.
REASON = ('earnings', 'revenue', 'margin', 'free cash flow', 'cash flow', 'valuation', 'p/e', 'pe ratio', 'moat', 'debt', 'balance sheet',
          'guidance', 'market share', 'dividend', 'growth rate', 'competitive', 'return on', 'forward', 'multiple', 'cost')


def reasoning(text):
    t = text.lower()
    return sum(1 for w in REASON if w in t)


def line_sentiment(text):
    """+/- score for one stretch of speech: phrases count 2, single words 1, a negation just before flips a word."""
    t = ' ' + re.sub(r"[^a-z0-9'\-\s]", ' ', text.lower()) + ' '
    score = 0
    for ph in STRONG_BULL:
        score += 2 * t.count(' ' + ph + ' ')
    for ph in STRONG_BEAR:
        score -= 2 * t.count(' ' + ph + ' ')
    words = t.split()
    for i, w in enumerate(words):
        if w not in BULL and w not in BEAR:
            continue
        flipped = any(x in NEGATE for x in words[max(0, i - 2):i])
        v = 1 if w in BULL else -1
        score += -v if flipped else v
    return score


def sentiment(segments, alias_map, min_mentions=3, lean_at=LEAN_AT):
    """For each company a video dwells on (>= min_mentions caption lines), read the tone of those lines and the line after.
    Returns BUY (positive), SELL (negative: avoid) or NEUTRAL, with the net score as evidence."""
    lines = {}
    first = {}
    for i, seg in enumerate(segments):
        per_line = {}
        for _, sym, name in find_companies(seg.get('text', ''), alias_map):
            per_line.setdefault(sym, name)
        for sym, name in per_line.items():
            lines.setdefault(sym, []).append(i)
            first.setdefault(sym, (round(float(seg.get('start', 0)), 1), name, seg.get('text', '')[:200]))
    out = []
    for sym, idx in lines.items():
        if len(idx) < min_mentions:
            continue
        ctx = sorted({j for i in idx for j in (i, i + 1) if j < len(segments)})
        net = sum(line_sentiment(segments[j].get('text', '')) for j in ctx)
        action = 'BUY' if net >= lean_at else ('SELL' if net <= -lean_at else 'NEUTRAL')
        why = reasoning(' '.join(segments[j].get('text', '') for j in ctx))
        out.append({'symbol': sym, 'action': action, 'kind': 'sentiment', 'mentions': len(idx), 'sentimentScore': net, 'reasoningTerms': why,
                    'matchedName': first[sym][1], 'timestampSeconds': first[sym][0], 'quote': first[sym][2],
                    'confidence': 'inferred', 'hedged': False})
    return out


def youtube_publish_date(video_id):
    """Public watch page meta tag; runs on the Windows side (needs internet)."""
    import urllib.request
    req = urllib.request.Request('https://www.youtube.com/watch?v=' + video_id, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'en'})
    html = urllib.request.urlopen(req, timeout=20).read().decode('utf-8', 'ignore')
    m = re.search(r'"(?:uploadDate|publishDate)"\s*:\s*"([0-9T:+\-]{10,25})"', html) or re.search(r'itemprop="(?:uploadDate|datePublished)" content="([^"]+)"', html)
    return m.group(1) if m else None


def ollama_confirm(call, model, url='http://localhost:11434/api/generate', post=None):
    """Free local check with a small model. True/False, or None if Ollama is not running."""
    import urllib.request
    verb = 'bought or added to' if call['action'] == 'BUY' else 'sold or trimmed'
    prompt = ('Transcript excerpt from a finance YouTuber:\n"""' + call['quote'] + '"""\n'
              f'Question: does the SPEAKER say they personally {verb} {call["matchedName"]} ({call["symbol"]}) recently? '
              'Hypotheticals, examples, other people and old history do not count. '
              'Answer with JSON only: {"answer": true} or {"answer": false}.')
    body = json.dumps({'model': model, 'prompt': prompt, 'stream': False, 'think': False, 'format': 'json', 'options': {'temperature': 0}}).encode()
    try:
        if post:
            raw = post(body)
        else:
            req = urllib.request.Request(url, body, {'Content-Type': 'application/json'})
            raw = urllib.request.urlopen(req, timeout=120).read()
        return bool(json.loads(json.loads(raw)['response']).get('answer'))
    except Exception:
        return None


def _read_archive(arch, creator, vids, dates, date_lookup):
    published = {}
    cat = arch / 'catalog.sqlite'
    if cat.exists():  # read a copy so a running archiver is never locked
        tmp = Path(tempfile.mkdtemp()) / 'c.sqlite'
        shutil.copy(cat, tmp)
        con = sqlite3.connect(tmp)
        for vid, title, pub in con.execute('SELECT id,title,published FROM videos'):
            published[vid] = (title, pub)
        con.close()
    tdir = arch / 'transcripts'
    for f in (tdir.glob('*/*.json') if tdir.exists() else []):
        d = json.loads(f.read_text(encoding='utf-8'))
        title, pub = published.get(d['videoId'], (None, None))
        pub = pub or dates.get(d['videoId'])
        if not pub and date_lookup:
            try:
                pub = date_lookup(d['videoId'])
            except Exception:
                pub = None
            if pub:
                dates[d['videoId']] = pub
        if pub:
            vids[(creator, d['videoId'])] = {'creator': creator, 'videoId': d['videoId'], 'title': title, 'publishedAt': pub, 'segments': d['segments']}


def load_videos(runtime=RUNTIME, date_lookup=youtube_publish_date):
    vids = {}
    cache_path = runtime / 'copy-research' / 'publish-dates.json'
    try:
        dates = json.loads(cache_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        dates = {}
    for creator, folder in ARCHIVES.items():
        _read_archive(runtime / folder, creator, vids, dates, date_lookup)
    if dates:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(dates, indent=1), encoding='utf-8')
    for f in (runtime / 'copy-research').glob('*/*.json'):
        d = json.loads(f.read_text(encoding='utf-8'))
        if d.get('transcript') and d.get('publishedAt'):
            vids[(f.parent.name, d['videoId'])] = {'creator': f.parent.name, 'videoId': d['videoId'], 'title': d.get('title'),
                                                   'publishedAt': d['publishedAt'], 'segments': d['transcript']}
    return list(vids.values())


def yahoo_history(symbol, start):
    import yfinance as yf
    df = yf.Ticker(symbol).history(start=start, auto_adjust=True)
    return [(i.date().isoformat(), float(c)) for i, c in zip(df.index, df['Close'])]


def forward(history, published):
    """Entry = close on the first trading day AFTER publication (no look-ahead)."""
    day = published[:10]
    idx = next((k for k, (d, _) in enumerate(history) if d > day), None)
    if idx is None:
        return None, {h: None for h in HORIZONS}
    entry = history[idx][1]
    return history[idx][0], {h: (history[idx + n][1] / entry - 1 if idx + n < len(history) else None) for h, n in HORIZONS.items()}


def score(videos, alias_map, prices=yahoo_history, ollama=None, ollama_post=None):
    calls = []
    for v in videos:
        explicit = extract(v['segments'], alias_map)
        seen = {c['symbol'] for c in explicit}
        for c in explicit + [f for f in sentiment(v['segments'], alias_map) if f['symbol'] not in seen]:
            c.setdefault('kind', 'explicit')
            if c['action'] == 'NEUTRAL':
                c['status'] = 'neutral_not_scored'
            elif c['hedged']:
                c['status'] = 'excluded_hedged'
            elif ollama and c['kind'] == 'explicit':
                ok = ollama_confirm(c, ollama, post=ollama_post)
                c['ollama'] = ok
                c['status'] = 'confirmed' if ok else ('rejected_by_local_model' if ok is False else 'unverified_ollama_unavailable')
            else:
                c['status'] = 'rule_match'
            calls.append({**c, 'creator': v['creator'], 'videoId': v['videoId'], 'title': v['title'], 'publishedAt': v['publishedAt'],
                          'url': f"https://www.youtube.com/watch?v={v['videoId']}&t={int(c['timestampSeconds'])}s"})
    cache = {}
    first = min((c['publishedAt'] for c in calls), default='2020-01-01')[:10]
    start = (datetime.fromisoformat(first) - timedelta(days=5)).date().isoformat()

    def hist(sym):
        if sym not in cache:
            try:
                cache[sym] = prices(sym, start)
            except Exception:
                cache[sym] = []
        return cache[sym]

    for c in calls:
        if c['status'] not in ('rule_match', 'confirmed', 'unverified_ollama_unavailable'):
            continue
        c['entryDate'], c['returns'] = forward(hist(c['symbol']), c['publishedAt'])
        for b, t in BENCH.items():
            c[b] = forward(hist(t), c['publishedAt'])[1]
        sign = 1 if c['action'] == 'BUY' else -1
        c['excessVsVWRP'] = {h: (sign * (c['returns'][h] - c['VWRP'][h]) if c['returns'][h] is not None and c['VWRP'][h] is not None else None)
                             for h in HORIZONS}
    return calls, summarize(calls)


def _stats(xs):
    xs = sorted(xs)
    return {'n': len(xs), 'beatVWRP': (sum(x > 0 for x in xs) / len(xs)) if xs else None,
            'avgExcess': (sum(xs) / len(xs)) if xs else None, 'medianExcess': xs[len(xs) // 2] if xs else None}


def summarize(calls):
    out = {}
    for creator in sorted({c['creator'] for c in calls}):
        s = {}
        for kind in ('explicit', 'sentiment'):
            mine = [c for c in calls if c['creator'] == creator and c.get('kind', 'explicit') == kind and c.get('status') != 'neutral_not_scored']
            neutral = sum(1 for c in calls if c['creator'] == creator and c.get('kind') == kind and c.get('status') == 'neutral_not_scored')
            scored = [c for c in mine if c.get('excessVsVWRP')]
            k = {'callsFound': len(mine), 'callsScored': len(scored), 'byHorizon': {}}
            for h in HORIZONS:
                k['byHorizon'][h] = _stats([c['excessVsVWRP'][h] for c in scored if c['excessVsVWRP'][h] is not None])
            if kind == 'sentiment':
                k['neutral'] = neutral
                k['bullish'] = sum(1 for c in mine if c['action'] == 'BUY')
                k['avoid'] = sum(1 for c in mine if c['action'] == 'SELL')
                k['bySide'] = {side: {h: _stats([c['excessVsVWRP'][h] for c in scored if c['action'] == side and c['excessVsVWRP'][h] is not None])
                                      for h in HORIZONS} for side in ('BUY', 'SELL')}
            s[kind] = k
        out[creator] = s
    return out



# --- Creator ranking -----------------------------------------------------------------------------------------------------
MIN_CALLS = 30    # scored calls at the 3 month horizon before a creator is ranked at all
MIN_MONTHS = 4    # and at least this many months of videos behind them


def _pctile(values, v, higher_better=True):
    if len(values) < 2:
        return 0.5
    below = sum(1 for x in values if x < v) + 0.5 * (sum(1 for x in values if x == v) - 1)
    r = below / (len(values) - 1)
    return r if higher_better else 1 - r


def creator_metrics(calls, creator, horizon='3m'):
    mine = [c for c in calls if c['creator'] == creator and c.get('status') in ('rule_match', 'confirmed', 'unverified_ollama_unavailable')
            and (c.get('excessVsVWRP') or {}).get(horizon) is not None]
    xs = sorted(c['excessVsVWRP'][horizon] for c in mine)
    all_dates = sorted(c['publishedAt'][:10] for c in calls if c['creator'] == creator)
    months = {}
    for c in mine:
        months.setdefault(c['publishedAt'][:7], []).append(c['excessVsVWRP'][horizon])
    monthly = [(m, sum(v) / len(v)) for m, v in sorted(months.items())]
    peak = cum = worst = 0.0
    for _, x in monthly:  # drawdown of the running total of each month's average excess return
        cum += x
        peak = max(peak, cum)
        worst = max(worst, peak - cum)
    span = 0
    if len(all_dates) > 1:
        a, b = datetime.fromisoformat(all_dates[0]), datetime.fromisoformat(all_dates[-1])
        span = round((b - a).days / 30.4)
    deep = [c for c in mine if c.get('reasoningTerms') is not None]
    return {'creator': creator, 'scored': len(xs), 'monthsWithCalls': len(monthly), 'trackRecordMonths': span,
            'avgExcess': (sum(xs) / len(xs)) if xs else None, 'hitRate': (sum(x > 0 for x in xs) / len(xs)) if xs else None,
            'consistency': (sum(1 for _, x in monthly if x > 0) / len(monthly)) if monthly else None,
            'maxDrawdown': worst if monthly else None, 'tail10': xs[len(xs) // 10] if xs else None,
            'reasoning': (sum(1 for c in deep if c['reasoningTerms'] >= 2) / len(deep)) if deep else None}


def rank(calls, horizon='3m', min_calls=MIN_CALLS, min_months=MIN_MONTHS):
    """Ranks creators on return, drawdown, consistency, hit rate, bad-case outcome and evidence of a real thesis.
    A creator needs MIN_CALLS scored calls over MIN_MONTHS months to be ranked; the rest are listed as 'not enough data'."""
    rows = [creator_metrics(calls, c, horizon) for c in sorted({c['creator'] for c in calls})]
    ok = [r for r in rows if r['scored'] >= min_calls and r['monthsWithCalls'] >= min_months]
    W = (('avgExcess', 0.35, True), ('maxDrawdown', 0.20, False), ('consistency', 0.20, True), ('hitRate', 0.10, True), ('reasoning', 0.10, True), ('tail10', 0.05, True))
    for r in rows:
        r['qualified'] = r in ok
        r['score'] = None
    for r in ok:
        r['score'] = round(100 * sum(w * _pctile([o[k] or 0 for o in ok], r[k] or 0, hb) for k, w, hb in W), 1)
    ok.sort(key=lambda r: -r['score'])
    rest = sorted((r for r in rows if not r['qualified']), key=lambda r: -r['scored'])
    return {'horizon': horizon, 'minCalls': min_calls, 'minMonths': min_months,
            'weights': {k: w for k, w, _ in W},
            'method': 'Percentile rank among ranked creators on: average excess return vs VWRP, smaller drawdown (of the running total of monthly average excess), '
                      'share of months with a positive average excess, hit rate, 10th-percentile call outcome and thesis words near the stock. '
                      'Needs enough calls and months. Past results; not a forecast.',
            'creators': ok + rest}


def run(ollama=None, no_prices=False, runtime=RUNTIME):
    alias_map = aliases(json.loads(UNIVERSE.read_text(encoding='utf-8'))['items'])
    calls, summary = score(load_videos(runtime), alias_map, prices=(lambda s, st: []) if no_prices else yahoo_history, ollama=ollama)
    out = runtime / 'copy-research'
    out.mkdir(parents=True, exist_ok=True)
    report = {'generatedAt': datetime.now(timezone.utc).isoformat(),
              'method': 'Rule-based first-person BUY/SELL extraction plus transcript-sentiment leans (BUY if clearly positive, AVOID if clearly negative; inferred, not stated)' + (f' + local {ollama} confirmation' if ollama else '') +
                        '. Entry at the first close after publication. Excess = stock return minus VWRP return over the same window '
                        '(sign flipped for SELL calls). Local-currency adjusted closes, no FX adjustment.',
              'authority': 'research_only_no_orders', 'summary': summary, 'ranking': rank(calls), 'calls': calls}
    (out / 'scorecard.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    with open(out / 'scorecard.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['creator', 'publishedAt', 'kind', 'symbol', 'action', 'status', 'confidence', 'ret_3m', 'vwrp_3m', 'excess_3m', 'url', 'quote'])
        for c in calls:
            g = lambda k: (c.get(k) or {}).get('3m')
            w.writerow([c['creator'], c['publishedAt'][:10], c.get('kind'), c['symbol'], c['action'], c['status'], c['confidence'],
                        g('returns'), g('VWRP'), g('excessVsVWRP'), c['url'], c['quote'][:200]])
    return report


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--ollama', help='local model name, e.g. qwen3.5:4b')
    ap.add_argument('--no-prices', action='store_true')
    a = ap.parse_args()
    print(json.dumps(run(a.ollama, a.no_prices)['summary'], indent=2))
