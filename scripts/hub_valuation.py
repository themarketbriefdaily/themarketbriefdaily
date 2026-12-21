"""Valuation tool: is a stock cheap or expensive? Research only, free Yahoo data through yfinance, no keys.

Follows the Stock Simplifier method (Brian Feroldi):
  1. Find the business phase (startup, hyper growth, operating leverage, capital return, decline) from three questions:
     is revenue growing, is it profitable, is it returning capital?
  2. The phase picks the multiple: P/S early on, P/E in the middle, P/E and P/FCF in capital return, P/B in decline.
     A company changing very fast gets the forward version, because trailing numbers are stale (the Nvidia example).
  3. Compare today's multiple with the company's own history: below average is cheap, above is expensive.
Tabs: Business, Phase, Moat, Growth, Management, Risk, Valuation, Verdict.

The method is theirs; the numeric cut-offs below are ours (see THRESHOLDS) and are shown to the user on the page.
Forward P/E history is a stand-in: free data has no past analyst estimates, so each past date uses the EPS the company
actually reported a year later. Not investment advice.

  python scripts/hub_valuation.py NVDA AAPL       analyse these, write valuation/<SYMBOL>.json in the hub folder
  python scripts/hub_valuation.py --watch         analyse every symbol in the paper books and the picker's buys
"""
from __future__ import annotations
import json, math, os, re, sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HUB = Path(os.environ.get('HUB_DIR') or (Path(os.environ.get('LOCALAPPDATA', str(Path.home() / '.local/share'))) / 'MarketBriefDaily' / 'InvestmentHub'))
SYMBOL_RE = re.compile(r'^[A-Z0-9^][A-Z0-9.^=\-]{0,14}$')

THRESHOLDS = {
    'fastGrowthRevenue': 0.25,       # at or above: hyper growth when profits are thin, or "growing extremely fast"
    'declineRevenue': -0.03,         # at or below: decline
    'forwardRevenue': 0.30,          # revenue growing this fast (or EPS 40%): use forward multiples
    'forwardEps': 0.40,
    'thinMargin': 0.12,              # operating margin below this while growing fast: still hyper growth
    'buyback': 0.005,                # gross buybacks as a share of market cap that count as returning capital
    'assetLight': 0.08,              # capex / revenue below this: operating profit is the profit metric, else free cash flow
    'cheapZ': -1.0, 'attractiveZ': -0.4, 'fairZ': 0.4, 'expensiveZ': 1.0,   # distance from own average, in standard deviations
}
PHASES = {1: 'Startup', 2: 'Hyper growth', 3: 'Operating leverage', 4: 'Capital return', 5: 'Decline'}
PHASE_QUESTION = {1: 'Can we find product / market fit?', 2: 'Is this business sustainable?', 3: 'Can we maximize profit?', 4: 'Can we reward investors?', 5: 'Can we turn things around?'}
VALUATION_LABEL = {1: 'Very expensive', 2: 'Expensive', 3: 'Fair value', 4: 'Attractive', 5: 'Very attractive'}
GROWTH_LABEL = {1: 'Low', 2: 'Below avg', 3: 'Average', 4: 'Above avg', 5: 'High'}
MOAT_LABEL = {1: 'None', 2: 'Weak', 3: 'Narrow', 4: 'Solid', 5: 'Wide'}
MGMT_LABEL = {1: 'Poor', 2: 'Below avg', 3: 'Decent', 4: 'Good', 5: 'Great'}
RISK_LABEL = {1: 'Low', 2: 'Below avg', 3: 'Moderate', 4: 'Elevated', 5: 'High'}


# ---------- small helpers ----------
def num(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def div(a, b):
    a, b = num(a), num(b)
    return a / b if a is not None and b else None


def growth(new, old):
    new, old = num(new), num(old)
    if new is None or old is None or old <= 0:
        return None
    return new / old - 1


def cagr(new, old, years):
    new, old = num(new), num(old)
    if new is None or old is None or old <= 0 or new <= 0 or years <= 0:
        return None
    return (new / old) ** (1 / years) - 1


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def stdev(xs):
    xs = [x for x in xs if x is not None]
    if len(xs) < 2:
        return None
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def to_date(s):
    return date.fromisoformat(str(s)[:10])


def interp(points, when):
    """Linear value at `when` between dated points [(date, value)], None outside their range."""
    pts = [(d, v) for d, v in points if v is not None]
    if len(pts) < 2 or when < pts[0][0] or when > pts[-1][0]:
        return None
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d0 <= when <= d1:
            span = (d1 - d0).days or 1
            return v0 + (v1 - v0) * (when - d0).days / span
    return None


# ---------- the method ----------
# (category, tone, severity 1-3, pattern). Severity 2+ from a relevant headline in the last 30 days blocks a paper buy.
NEWS_RULES = [
    ('leadership', 'bad', 3, re.compile(r"(steps?\s+down|stepp(?:ed|ing)\s+down|resign\w*|ousted|\bout\s+as\s+(?:ceo|chief)|interim\s+(?:ceo|chief)|new\s+ceo|names?\s+(?:a\s+)?(?:new\s+)?(?:ceo|chief executive)|ceo\s+(?:search|change|exit|departure)|succession|"
                                      r"(?:ceo|chief executive|cfo|chairman|founder|president)\W+(?:\w+\W+){0,6}?(?:quit|quits|depart\w*|exit\w*|fired|sacked))", re.I)),
    ('legal', 'bad', 3, re.compile(r"\b(?:investigat\w+|probe|subpoena\w*|indict\w*|fraud|restate\w*|national security|whistleblow\w*|short[- ]seller|short report)\b", re.I)),
    ('legal', 'bad', 2, re.compile(r"\b(?:lawsuit|sued|sues|antitrust|sanction\w*|class action|export (?:ban|curbs?|controls?|restrictions?))\b", re.I)),
    ('guidance', 'bad', 2, re.compile(r"(?:cuts?|lowers?|slashes|withdraws?|suspends?)\W+(?:\w+\W+){0,4}?(?:guidance|outlook|forecast|dividend)|profit warning|misses?\s+(?:estimates|expectations)|downgrad\w*", re.I)),
    ('distress', 'bad', 3, re.compile(r"\b(?:bankrupt\w*|delist\w*|default\w*|going concern|recall\w*|trading halt\w*)\b", re.I)),
    ('restructuring', 'bad', 2, re.compile(r"\b(?:layoffs?|job cuts|cuts? \d[\d,]* jobs|plant closure)\b", re.I)),
    ('price', 'bad', 1, re.compile(r"\b(?:plunge\w*|tumbl\w*|crash\w*|sink\w*|slump\w*|sell-?off|tank\w*)\b", re.I)),
    ('guidance', 'good', 2, re.compile(r"(?:raises?|lifts?|boosts?|hikes?)\W+(?:\w+\W+){0,3}?(?:guidance|outlook|forecast|dividend)|beats?\s+(?:estimates|expectations)|record\s+(?:revenue|profit|earnings|sales)|upgrad\w*|price target (?:raised|hiked)", re.I)),
    ('business', 'good', 1, re.compile(r"\b(?:wins?|lands?|secures?)\s+(?:a\s+)?(?:\w+\s+){0,2}(?:contract|deal|order)|buyback|approval|approved", re.I)),
]
NEWS_DAYS = 30
NEWS_LABEL = {'leadership': 'Leadership change', 'legal': 'Legal or regulatory', 'guidance': 'Guidance or estimates', 'distress': 'Financial distress',
              'restructuring': 'Restructuring', 'price': 'Sharp price move', 'business': 'Business news'}


def news_names(symbol, name, officers=()):
    """Words that show a headline is about this company: ticker, name words, and its executives' surnames."""
    stop = {'corporation', 'corp', 'inc', 'incorporated', 'company', 'co', 'ltd', 'plc', 'holdings', 'group', 'the', 'limited', 'class', 'adr', 'sa', 'nv', 'ag'}
    words = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", name or '') if len(w) > 2 and w.lower() not in stop}
    for o in officers or []:
        parts = re.findall(r"[A-Za-z]+", (o.get('name') or ''))
        if parts and len(parts[-1]) > 3 and (o.get('title') or '').lower().find('chief executive') >= 0:
            words.add(parts[-1].lower())
    sym = (symbol or '').split('.')[0].lower()
    if len(sym) > 1:
        words.add(sym)
    return words


def score_news(news, today=None, names=None):
    """Python scoring of every headline: tone (bad/good/neutral), severity, category, and whether it is about the company.
    No AI, no tokens, same answer every time. Headlines only, so it is a safety net, not a reading of the news."""
    today = today or date.today()
    out = []
    for n in news or []:
        try:
            age = (today - to_date(n['date'])).days if n.get('date') else 0
        except ValueError:
            age = 0
        text = f"{n.get('title', '')}. {n.get('summary', '')}"
        about = True if not names else bool(names & {w.lower() for w in re.findall(r"[A-Za-z0-9]+", text)})
        hit = None
        for cat, tone, sev, rx in NEWS_RULES:
            if rx.search(text) and (hit is None or (tone == 'bad' and hit[1] == 'good') or (tone == hit[1] and sev > hit[2])):
                hit = (cat, tone, sev)
        cat, tone, sev = hit or (None, 'neutral', 0)
        out.append({'id': n['id'], 'title': n.get('title'), 'date': n.get('date'), 'tone': tone, 'severity': sev, 'category': cat,
                    'label': NEWS_LABEL.get(cat), 'about': about, 'recent': age <= NEWS_DAYS,
                    'material': tone == 'bad' and sev >= 2 and about and age <= NEWS_DAYS})
    return out


def flag_news(news, today=None, names=None):
    """Headlines that block a buy: bad, severity 2+, about the company, in the last 30 days."""
    return [{'id': x['id'], 'category': x['category'], 'label': x['label'], 'title': x['title'], 'date': x['date'], 'severity': x['severity']}
            for x in score_news(news, today, names) if x['material']]


def classify_phase(revenue_growth, profitable, returning_capital, op_margin=None):
    """Phase 1 to 5 from the three questions. Order matters: decline first, then capital return wins over growth
    (a company can be growing 80% and still be in capital return, like Nvidia)."""
    t = THRESHOLDS
    if revenue_growth is not None and revenue_growth <= t['declineRevenue']:
        return 5
    if not profitable:
        return 2 if revenue_growth is not None and revenue_growth >= t['fastGrowthRevenue'] else 1
    if returning_capital:
        return 4
    if revenue_growth is not None and revenue_growth >= t['fastGrowthRevenue'] and (op_margin is None or op_margin < t['thinMargin']):
        return 2
    return 3


def choose_multiple(phase, revenue_growth, eps_growth):
    """Which multiple to value the phase with, and whether to use the forward version."""
    t = THRESHOLDS
    fast = (revenue_growth is not None and revenue_growth >= t['forwardRevenue']) or (eps_growth is not None and eps_growth >= t['forwardEps'])
    if phase in (1, 2):
        return 'P/S', False, 'Little or no profit yet, so sales are the anchor.'
    if phase == 5:
        return 'P/B', False, 'A shrinking business is valued on what it owns.'
    if phase == 3:
        return 'P/E', fast, 'Profits are the anchor.' + (' Growth is fast, so forward earnings are used.' if fast else '')
    if fast:
        return 'P/E', True, 'Capital return phase, but the numbers are changing so fast that trailing multiples are stale. Forward P/E is used.'
    return 'P/E', False, 'Capital return phase: trailing P/E and P/FCF.'


def score_valuation(current, history):
    """1 very expensive .. 5 very attractive, from distance to the company's own average. Also the cheap/average/expensive bands."""
    t = THRESHOLDS
    vals = sorted(v for v in history if v is not None and v > 0)
    if current is None or current <= 0 or len(vals) < 20:
        return None
    raw_lo, raw_hi = vals[0], vals[-1]   # the true range is reported; only the average and spread use the clipped values
    # Clip the extreme 5% each side so one odd year (a tiny earnings base) does not stretch the bands.
    lo_i, hi_i = vals[int(len(vals) * 0.05)], vals[min(int(len(vals) * 0.95), len(vals) - 1)]
    vals = [min(max(v, lo_i), hi_i) for v in vals]
    m, s = sum(vals) / len(vals), stdev(vals)
    if not s:
        return None
    z = (current - m) / s
    score = 1 if z >= t['expensiveZ'] else 2 if z >= t['fairZ'] else 3 if z > t['attractiveZ'] else 4 if z > t['cheapZ'] else 5
    return {'score': score, 'label': VALUATION_LABEL[score], 'z': z, 'average': m, 'expensive': m + s, 'cheap': max(m - s, 0.01), 'low': raw_lo, 'high': raw_hi}


def phase_checks(rev_growth, profitable, returning, metric_name, metric_value, buyback_note):
    return [
        {'q': 'Is revenue growing?', 'yes': rev_growth is not None and rev_growth > 0.02, 'note': f'{rev_growth * 100:+.0f}% in the latest quarter versus a year earlier' if rev_growth is not None else 'Not enough data'},
        {'q': 'Is it profitable?', 'yes': profitable, 'note': f'{metric_name} {fmt_money(metric_value)}' if metric_value is not None else 'Not enough data'},
        {'q': 'Is it returning capital?', 'yes': returning, 'note': buyback_note},
    ]


def fmt_money(v):
    if v is None:
        return 'n/a'
    a = abs(v)
    s = f'{a / 1e12:.2f}T' if a >= 1e12 else f'{a / 1e9:.1f}B' if a >= 1e9 else f'{a / 1e6:.0f}M' if a >= 1e6 else f'{a:.0f}'
    return ('-' if v < 0 else '') + s


# ---------- analysis (pure: takes plain data, returns the report) ----------
def per_share_points(annual, key, shares_key='shares'):
    return [(to_date(a['end']), div(a.get(key), a.get(shares_key))) for a in annual]


def multiple_history(kind, forward, raw):
    """Weekly history of one multiple from price and annual per-share values. Returns [(date, multiple)]."""
    annual = raw['annual']
    if len(annual) < 2:
        return []
    if kind == 'P/E':
        pts = [(to_date(a['end']), num(a.get('eps'))) for a in annual]
        if forward and num(raw.get('forwardEps')):
            pts = pts + [(to_date(annual[-1]['end']) + timedelta(days=365), num(raw['forwardEps']))]
    elif kind == 'P/S':
        pts = per_share_points(annual, 'revenue')
    elif kind == 'P/FCF':
        pts = per_share_points(annual, 'fcf')
    else:  # P/B
        pts = per_share_points(annual, 'equity')
    out = []
    for d, close in raw['prices']:
        d = to_date(d)
        per = interp(pts, d + timedelta(days=365) if forward else d - timedelta(days=45))
        if per and per > 0 and close and close > 0:
            out.append((d.isoformat(), close / per))
    return out


def analyse(raw, today=None):
    t = THRESHOLDS
    today = today or date.today()
    annual = sorted(raw['annual'], key=lambda a: a['end'])
    ttm = raw.get('ttm') or {}
    last = annual[-1] if annual else {}
    prev = annual[-2] if len(annual) > 1 else {}
    price, mcap = num(raw.get('price')), num(raw.get('marketCap'))
    warnings = list(raw.get('warnings') or [])

    # growth: latest quarter against the same quarter a year ago when we have it, otherwise the last financial year
    rev_growth = num(raw.get('quarterRevenueGrowth'))
    if rev_growth is None:
        rev_growth = growth(last.get('revenue'), prev.get('revenue'))
    eps_growth = growth(last.get('eps'), prev.get('eps')) if (num(last.get('eps')) or 0) > 0 else None
    if num(raw.get('forwardEps')) and num(raw.get('trailingEps')) and raw['trailingEps'] > 0:
        eps_growth = max(eps_growth or -1, raw['forwardEps'] / raw['trailingEps'] - 1)

    revenue = num(ttm.get('revenue')) or num(last.get('revenue'))
    op_income = num(ttm.get('operatingIncome')) if ttm.get('operatingIncome') is not None else num(last.get('operatingIncome'))
    fcf = num(ttm.get('fcf')) if ttm.get('fcf') is not None else num(last.get('fcf'))
    capex = abs(num(last.get('capex')) or 0)
    asset_light = revenue is not None and revenue > 0 and capex / revenue < t['assetLight']
    metric_name, metric = ('Operating profit', op_income) if asset_light else ('Free cash flow', fcf)
    profitable = metric is not None and metric > 0
    op_margin = div(op_income, revenue)

    buybacks = abs(num(last.get('buybacks')) or 0)
    dividends = abs(num(last.get('dividends')) or 0)
    returning = dividends > 0 or (mcap is not None and buybacks >= t['buyback'] * mcap)
    ret_note = ' and '.join([x for x, on in (('dividends', dividends > 0), ('buybacks', buybacks > 0 and (mcap is None or buybacks >= t['buyback'] * mcap))) if on]) or 'No dividends or meaningful buybacks'

    phase = classify_phase(rev_growth, profitable, returning, op_margin)
    multiple, forward, why_multiple = choose_multiple(phase, rev_growth, eps_growth)

    # phase chart: revenue and the profit metric by financial year, then the latest twelve months
    chart = [{'label': 'FY' + a['end'][2:4], 'revenue': num(a.get('revenue')), 'profit': num(a.get('operatingIncome')) if asset_light else num(a.get('fcf'))} for a in annual]
    if ttm.get('revenue') is not None:
        chart.append({'label': 'LTM', 'revenue': num(ttm.get('revenue')), 'profit': op_income if asset_light else fcf})

    # growth tab
    def cg(key, years):
        if len(annual) <= years:
            return None
        return cagr(annual[-1].get(key), annual[-1 - years].get(key), years)
    rev1 = growth(last.get('revenue'), prev.get('revenue'))
    eps1 = growth(last.get('eps'), prev.get('eps'))
    rev3, rev5, eps3, eps5 = cg('revenue', 3), cg('revenue', 5), cg('eps', 3), cg('eps', 5)
    basis = next((x for x in (rev3, rev1, rev_growth) if x is not None), None)
    g_score = None if basis is None else 1 if basis < 0.03 else 2 if basis < 0.08 else 3 if basis < 0.15 else 4 if basis < 0.25 else 5

    # moat (a proxy from the numbers: margins, returns and how steady they are)
    gms = [div(a.get('grossProfit'), a.get('revenue')) for a in annual]
    oms = [div(a.get('operatingIncome'), a.get('revenue')) for a in annual]
    roes = [div(a.get('netIncome'), a.get('equity')) for a in annual]
    pts = sum([
        (mean(gms) or 0) >= 0.40,
        (mean(oms) or 0) >= 0.15,
        (mean(roes) or 0) >= 0.15,
        (stdev(gms) is not None and stdev(gms) < 0.04),
        bool(oms) and all(o is not None and o > 0 for o in oms),
    ])
    moat_score = max(1, pts)
    moat = {'score': moat_score, 'label': MOAT_LABEL[moat_score], 'grossMargin': mean(gms), 'operatingMargin': mean(oms), 'returnOnEquity': mean(roes),
            'checks': [
                {'q': 'High gross margins (40%+)?', 'yes': (mean(gms) or 0) >= 0.40, 'note': f'{(mean(gms) or 0) * 100:.0f}% average'},
                {'q': 'Healthy operating margins (15%+)?', 'yes': (mean(oms) or 0) >= 0.15, 'note': f'{(mean(oms) or 0) * 100:.0f}% average'},
                {'q': 'Strong returns on equity (15%+)?', 'yes': (mean(roes) or 0) >= 0.15, 'note': f'{(mean(roes) or 0) * 100:.0f}% average'},
                {'q': 'Margins steady year to year?', 'yes': stdev(gms) is not None and stdev(gms) < 0.04, 'note': 'Gross margin moves little' if stdev(gms) is not None and stdev(gms) < 0.04 else 'Gross margin swings'},
                {'q': 'Profitable every year?', 'yes': bool(oms) and all(o is not None and o > 0 for o in oms), 'note': f'{len(oms)} years checked'},
            ]}

    # management (only what free data shows: results against estimates, owner-operator signals)
    eh = [e for e in (raw.get('epsHistory') or []) if e.get('actual') is not None and e.get('estimate') is not None][-8:]
    beats = sum(1 for e in eh if e['actual'] >= e['estimate'])
    avg_surprise = mean([div(e['actual'] - e['estimate'], abs(e['estimate'])) for e in eh if e['estimate']])
    insiders = num(raw.get('insiders'))
    m_pts = (2 if eh and beats / len(eh) >= 0.85 else 1 if eh and beats / len(eh) >= 0.6 else 0) + (1 if insiders is not None and insiders >= 0.03 else 0) + (1 if (mean(roes) or 0) >= 0.15 else 0)
    m_score = min(5, 1 + m_pts)
    news = raw.get('news') or []
    names = news_names(raw.get('symbol'), raw.get('name'), raw.get('officers'))
    news_scored = score_news(news, today, names)
    news_flags = flag_news(news, today, names)
    if news_flags and any(f['category'] == 'leadership' for f in news_flags):
        m_score = min(m_score, 2)
    ceo = next((o for o in (raw.get('officers') or []) if re.search(r'\b(ceo|chief executive)\b', (o.get('title') or '').lower())), None)
    management = {'score': m_score, 'label': MGMT_LABEL[m_score], 'ceo': ceo, 'insiders': insiders, 'epsBeats': beats, 'epsReports': len(eh), 'avgSurprise': avg_surprise,
                  'estimates': eh,
                  'leadershipChange': any(f['category'] == 'leadership' for f in news_flags),
                  'note': ('Recent headlines report a leadership change. The officer list below comes from Yahoo and may be out of date, so the score is capped.' if any(f['category'] == 'leadership' for f in news_flags) else 'Free data shows results against estimates and ownership only. It cannot show tenure or succession; the news check looks for recent leadership changes.')}

    # risk
    debt, cash = num(last.get('totalDebt')), num(last.get('cash'))
    ebitda = num(last.get('ebitda')) or (num(last.get('operatingIncome')) or 0) + abs(num(last.get('depreciation')) or 0)
    net_debt_x = div((debt or 0) - (cash or 0), ebitda) if ebitda and ebitda > 0 else None
    cur_ratio = div(last.get('curAssets'), last.get('curLiab'))
    closes = [c for _, c in raw['prices'] if c]
    peak, dd = 0, 0
    for c in closes:
        peak = max(peak, c)
        dd = min(dd, c / peak - 1)
    beta = num(raw.get('beta'))
    r_checks = [
        {'q': 'Heavy debt?', 'bad': net_debt_x is not None and net_debt_x > 3, 'note': f'Net debt {net_debt_x:.1f}x operating earnings' if net_debt_x is not None else 'No net debt measure'},
        {'q': 'Short of near-term cash?', 'bad': cur_ratio is not None and cur_ratio < 1, 'note': f'Current ratio {cur_ratio:.1f}' if cur_ratio is not None else 'n/a'},
        {'q': 'Price swings hard?', 'bad': beta is not None and beta > 1.5, 'note': f'Beta {beta:.1f}' if beta is not None else 'n/a'},
        {'q': 'Deep drops in the price history?', 'bad': dd < -0.5, 'note': f'Worst fall {dd * 100:.0f}% in the period'},
        {'q': 'Losing money?', 'bad': not profitable, 'note': f'{metric_name} {fmt_money(metric)}'},
    ]
    r_score = min(5, 1 + sum(1 for c in r_checks if c['bad']))
    risk = {'score': r_score, 'label': RISK_LABEL[r_score], 'checks': r_checks, 'worstFall': dd, 'netDebtX': net_debt_x, 'beta': beta}

    # valuation
    shares = num(raw.get('sharesOutstanding')) or num(last.get('shares'))
    cur = {
        'P/S': div(mcap, revenue),
        'P/E': div(price, raw.get('forwardEps')) if forward else div(price, raw.get('trailingEps')),
        'P/B': div(mcap, last.get('equity')),
        'P/FCF': div(mcap, fcf) if (fcf or 0) > 0 else None,
    }
    trailing_pe = div(price, raw.get('trailingEps'))
    hist = multiple_history(multiple, forward, raw)
    val = score_valuation(cur[multiple], [v for _, v in hist])
    per_share = {'P/E': num(raw.get('forwardEps')) if forward else num(raw.get('trailingEps')), 'P/S': div(revenue, shares), 'P/B': div(last.get('equity'), shares), 'P/FCF': div(fcf, shares)}[multiple]
    bands = None
    if val and per_share and per_share > 0:
        bands = {'expensive': val['expensive'] * per_share, 'average': val['average'] * per_share, 'cheap': val['cheap'] * per_share}
    secondary = ['P/FCF'] if (phase == 4 and multiple == 'P/E') else []
    valuation = {
        'multiple': multiple, 'forward': forward, 'label': ('Forward ' if forward else 'Trailing ' if multiple == 'P/E' else '') + multiple,
        'why': why_multiple, 'current': cur[multiple], 'score': val['score'] if val else None, 'rating': val['label'] if val else 'Not enough history',
        'average': val['average'] if val else None, 'expensiveAt': val['expensive'] if val else None, 'cheapAt': val['cheap'] if val else None,
        'low': val['low'] if val else None, 'high': val['high'] if val else None, 'z': val['z'] if val else None, 'priceBands': bands,
        'history': hist[::2] if len(hist) > 260 else hist,
        'tiles': {'P/S': cur['P/S'], 'P/E': trailing_pe, 'Forward P/E': div(price, raw.get('forwardEps')), 'P/B': cur['P/B'], 'P/FCF': cur['P/FCF']},
        'secondary': secondary,
        'historyNote': 'Past forward P/E uses the EPS the company reported a year later, because free data has no old analyst estimates.' if forward else None,
        'years': round(len(hist) / 52, 1) if hist else 0,
    }

    # why it might be cheap or dear: a price well off its high is the usual reason to look closer
    high52 = num(raw.get('high52'))
    off_high = price / high52 - 1 if price and high52 else None

    # verdict
    verdict = make_verdict(valuation, g_score, moat_score, m_score, r_score, phase, off_high, profitable, news_flags, bool(news))
    cur_sym = {'USD': '$', 'GBP': '£', 'GBp': '£', 'GBX': '£', 'EUR': '€'}.get(raw.get('currency') or '', '')
    summary = narrative(raw.get('name'), raw['symbol'], cur_sym, price, phase, rev_growth, profitable, op_margin, ret_note, returning, valuation, off_high, metric_name, news_flags)

    return {
        'symbol': raw['symbol'], 'generatedAt': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'asOf': today.isoformat(),
        'business': {'name': raw.get('name'), 'sector': raw.get('sector'), 'industry': raw.get('industry'), 'summary': raw.get('summary'), 'currency': raw.get('currency'),
                     'price': price, 'marketCap': mcap, 'employees': raw.get('employees'), 'high52': high52, 'low52': num(raw.get('low52')), 'offHigh': off_high},
        'phase': {'phase': phase, 'name': PHASES[phase], 'question': PHASE_QUESTION[phase], 'checks': phase_checks(rev_growth, profitable, returning, metric_name, metric, ret_note),
                  'metric': metric_name, 'metricWhy': 'best signal for asset-light' if asset_light else 'best signal for asset-heavy (free cash flow)', 'chart': chart, 'revenueGrowth': rev_growth, 'operatingMargin': op_margin},
        'summary': summary, 'news': news, 'newsFlags': news_flags, 'newsScored': news_scored,
        'moat': moat,
        'growth': {'score': g_score, 'label': GROWTH_LABEL.get(g_score), 'revenue': {'1y': rev1, '3y': rev3, '5y': rev5}, 'earnings': {'1y': eps1, '3y': eps3, '5y': eps5},
                   'series': [{'label': 'FY' + a['end'][2:4], 'revenue': num(a.get('revenue')), 'earnings': num(a.get('eps'))} for a in annual]},
        'management': management, 'risk': risk, 'valuation': valuation, 'verdict': verdict,
        'warnings': warnings, 'thresholds': THRESHOLDS,
        'disclaimer': 'Research and education, not financial advice. Free data can be wrong or late. Check the company\'s own filings.',
    }


def narrative(name, symbol, currency_symbol, price, phase, rev_growth, profitable, op_margin, ret_note, returning, valuation, off_high, metric_name, news_flags=()):
    """The spoken summary the video gives: phase, then which multiple, then cheap or expensive against its own history."""
    who = name or symbol
    cur = f'{currency_symbol}{price:,.0f}' if price else 'its current price'
    grow = ('shrinking' if rev_growth is not None and rev_growth < -0.02 else 'barely growing' if rev_growth is None or rev_growth < 0.05 else 'growing steadily' if rev_growth < 0.25 else 'growing fast' if rev_growth < 0.5 else 'growing extremely fast')
    grow_txt = f"{who}'s revenue is {grow}" + (f' ({rev_growth * 100:+.0f}% in the latest quarter versus a year earlier)' if rev_growth is not None else '')
    prof = ('highly profitable' if profitable and op_margin is not None and op_margin >= 0.25 else 'profitable' if profitable else f'not yet profitable on {metric_name.lower()}')
    cap = f'it is returning capital to shareholders through {ret_note}' if returning else 'it is not returning capital to shareholders'
    p1 = (f"Is {who}'s stock cheap or expensive at {cur} a share? To find out, we first have to work out which phase of the business growth cycle it is in. "
          f"{grow_txt}, the company is {prof}, and {cap}. That puts it in phase {phase}, the {PHASES[phase].lower()} phase.")
    typical = {1: 'price-to-sales', 2: 'price-to-sales', 3: 'price-to-earnings', 4: 'trailing price-to-earnings and trailing price-to-free-cash-flow', 5: 'price-to-book'}[phase]
    p2 = f'Most companies in the {PHASES[phase].lower()} phase are valued using their {typical} ratio.'
    if valuation['forward']:
        p2 += (f" But {who} is changing so fast that trailing numbers are stale, and using them is a mistake. "
               f"So instead of dividing its market value by last year's results, we use its estimated forward numbers. The multiple that makes the most sense is the forward price-to-earnings ratio.")
    p3 = None
    if valuation['score'] is not None:
        avg, cur_m, yrs = valuation['average'], valuation['current'], max(round(valuation['years']), 1)
        word = {5: f'at this valuation, {who} looks very cheap against its own history', 4: f'at this valuation, {who} looks cheap against its own history', 3: f'at this valuation, {who} looks fairly priced against its own history',
                2: f'at this valuation, {who} looks expensive against its own history', 1: f'at this valuation, {who} looks very expensive against its own history'}[valuation['score']]
        p3 = (f"Looking at the company's {valuation['label'].replace('Forward ', 'forward ').replace('Trailing ', 'trailing ')}, we see that this number has averaged around {avg:.0f} times over the last {yrs} years, and it is currently trading at {cur_m:.1f} times. "
              f"So {word}.")
        if valuation['score'] >= 4 and off_high is not None and off_high <= -0.2:
            p3 += f" Of course, the price is {abs(off_high) * 100:.0f}% below its 52-week high, which usually means the market is worried about something, so find out what before acting."
        elif valuation['score'] >= 4:
            p3 += ' Cheap against its own history is a reason to look closer, not a reason to buy.'
    p4 = None
    if news_flags:
        top = news_flags[0]
        p4 = (f"Before acting, read the news: {top['label'].lower()} headlines in the last {NEWS_DAYS} days, for example \"{top['title']}\" ({top['date']}). "
              'A cheap-looking multiple after news like this is often the market repricing a real problem, and the numbers above do not reflect it yet.')
    return [x for x in (p1, p2, p3, p4) if x]


def make_verdict(valuation, g, moat, mgmt, risk, phase, off_high, profitable, news_flags=(), have_news=True):
    s = valuation['score']
    if s is None:
        return {'tone': 'hold', 'headline': 'Not enough history to judge the price', 'points': ['Fewer than about 20 weeks of usable history for this multiple, or the company has no positive earnings or sales to divide by.'], 'caveats': []}
    word = {1: 'Looks very expensive', 2: 'Looks expensive', 3: 'Looks fairly priced', 4: 'Looks cheap', 5: 'Looks very cheap'}[s]
    tone = 'buy' if s >= 4 else 'sell' if s <= 2 else 'hold'
    avg = valuation['average']
    pts = [f"{valuation['label']} is {valuation['current']:.1f}x against its own average of {avg:.1f}x ({valuation['years']:.0f} years)."]
    if g is not None:
        pts.append(f'Growth: {GROWTH_LABEL[g].lower()}. Moat: {MOAT_LABEL[moat].lower()} (a proxy from margins and returns). Risk: {RISK_LABEL[risk].lower()}.')
    caveats = []
    if s >= 4:
        caveats.append('Cheap against its own history is a reason to look closer, not to buy. Find out why it is cheap.')
        if off_high is not None and off_high <= -0.25:
            caveats.append(f'The price is {abs(off_high) * 100:.0f}% below its 52-week high, so the market is worried about something.')
        if risk >= 4:
            caveats.append('The risk score is elevated, so the discount may be earned.')
        if mgmt <= 2:
            caveats.append('The management score is weak.')
    if s <= 2 and g is not None and g >= 4:
        caveats.append('Fast growth can justify a high multiple. Expensive is not the same as a bad business.')
    if not profitable:
        caveats.append('The company is not profitable on its profit metric, so the sales multiple carries a lot of weight.')
    if news_flags:
        cats = sorted({f['label'].lower() for f in news_flags})
        caveats.insert(0, f"Recent news needs a human look ({', '.join(cats)}): {news_flags[0]['title']}. The numbers above do not reflect it.")
        if tone == 'buy':
            tone = 'hold'
    elif not have_news:
        caveats.append('No recent headlines could be retrieved, so the news check did not run.')
    caveats.append('Headlines are checked, not full articles. Read the news yourself before acting.')
    return {'tone': tone, 'headline': word + (' on the numbers, but check the news' if news_flags else ''), 'points': pts, 'caveats': caveats}


# ---------- fetching (yfinance) ----------
def _row(df, names):
    """First matching row of a yfinance statement as {column date: value}."""
    for n in names:
        if n in df.index:
            return {str(c)[:10]: num(v) for c, v in df.loc[n].items()}
    return {}


def fetch_news(tk, symbol=None, problems=None):
    """Recent headlines from Yahoo. Tries three routes (the library changes shape often) and records why each failed.
    Headlines only, not full articles."""
    problems = problems if problems is not None else []
    routes = [('Ticker.get_news', lambda: tk.get_news(count=20)), ('Ticker.news', lambda: tk.news)]
    if symbol:
        def search():
            import yfinance as yf
            return yf.Search(symbol, news_count=20).news
        routes.append(('Search', search))
    for name, call in routes:
        try:
            items = call() or []
        except Exception as e:
            problems.append(f'{name}: {type(e).__name__} {str(e)[:60]}')
            continue
        out = []
        for it in items[:25]:
            if not isinstance(it, dict):
                continue
            c = it.get('content') if isinstance(it.get('content'), dict) else it
            title = c.get('title')
            if not title:
                continue
            when = c.get('pubDate') or c.get('displayTime') or (datetime.fromtimestamp(it['providerPublishTime'], timezone.utc).isoformat() if it.get('providerPublishTime') else None)
            prov = c.get('provider')
            pub = prov.get('displayName') if isinstance(prov, dict) else it.get('publisher')
            cu = c.get('canonicalUrl') or c.get('clickThroughUrl')
            url = cu.get('url') if isinstance(cu, dict) else it.get('link')
            summary = re.sub(r'<[^>]+>', '', str(c.get('summary') or c.get('description') or ''))[:240]
            out.append({'id': f'NEWS{len(out) + 1}', 'title': str(title)[:200], 'publisher': pub, 'date': str(when)[:10] if when else None, 'url': url, 'summary': summary})
        if out:
            return out
        problems.append(f'{name}: returned no headlines')
    return []


def fetch(symbol):
    import yfinance as yf
    tk = yf.Ticker(symbol)
    info = tk.info or {}
    warnings = []
    news_problems = []
    price, cur, fin = num(info.get('currentPrice') or info.get('regularMarketPrice')), info.get('currency'), info.get('financialCurrency') or info.get('currency')
    scale = 0.01 if cur in ('GBp', 'GBX') else 1
    if scale != 1:
        fin_ok = fin in ('GBP', 'GBp', 'GBX')
    else:
        fin_ok = fin == cur
    if not fin_ok:
        warnings.append(f'Prices are in {cur} but results are in {fin}, so multiples are not shown for this listing.')
    price = price * scale if price is not None else None
    mcap = num(info.get('marketCap'))

    inc, cfs, bal = tk.income_stmt, tk.cashflow, tk.balance_sheet
    ends = sorted({str(c)[:10] for c in inc.columns})
    rows = {k: _row(inc, v) for k, v in {'revenue': ['Total Revenue', 'Operating Revenue'], 'grossProfit': ['Gross Profit'], 'operatingIncome': ['Operating Income', 'Total Operating Income As Reported'],
                                         'netIncome': ['Net Income', 'Net Income Common Stockholders'], 'eps': ['Diluted EPS', 'Basic EPS'], 'shares': ['Diluted Average Shares', 'Basic Average Shares'],
                                         'ebitda': ['EBITDA'], 'depreciation': ['Reconciled Depreciation']}.items()}
    rows.update({k: _row(cfs, v) for k, v in {'fcf': ['Free Cash Flow'], 'capex': ['Capital Expenditure'], 'buybacks': ['Repurchase Of Capital Stock', 'Common Stock Payments'],
                                              'dividends': ['Cash Dividends Paid', 'Common Stock Dividend Paid']}.items()})
    rows.update({k: _row(bal, v) for k, v in {'equity': ['Stockholders Equity', 'Common Stock Equity'], 'totalDebt': ['Total Debt'], 'cash': ['Cash And Cash Equivalents'],
                                              'curAssets': ['Current Assets'], 'curLiab': ['Current Liabilities']}.items()})
    annual = [{'end': e, **{k: rows[k].get(e) for k in rows}} for e in ends]

    ttm, qgrowth = {}, None
    try:
        q = tk.quarterly_income_stmt
        qc = sorted(q.columns, reverse=True)
        qr = _row(q, ['Total Revenue', 'Operating Revenue'])
        qo = _row(q, ['Operating Income'])
        qn = _row(q, ['Net Income'])
        keys = [str(c)[:10] for c in qc]
        if len(keys) >= 4:
            ttm = {'revenue': sum(qr[k] for k in keys[:4] if qr.get(k) is not None), 'operatingIncome': sum(qo[k] for k in keys[:4] if qo.get(k) is not None), 'netIncome': sum(qn[k] for k in keys[:4] if qn.get(k) is not None)}
        if len(keys) >= 5:
            qgrowth = growth(qr.get(keys[0]), qr.get(keys[4]))
        qcf = tk.quarterly_cashflow
        qf = _row(qcf, ['Free Cash Flow'])
        ck = sorted(qf, reverse=True)
        if len(ck) >= 4:
            ttm['fcf'] = sum(qf[k] for k in ck[:4] if qf.get(k) is not None)
    except Exception as e:  # quarterly data is a bonus
        warnings.append(f'No quarterly figures ({type(e).__name__}); using annual results.')

    hist = tk.history(period='5y', interval='1wk', auto_adjust=False)
    prices = [(str(d)[:10], num(c) * scale if num(c) is not None else None) for d, c in hist['Close'].items()] if fin_ok else []
    eps_hist = []
    try:
        eh = tk.earnings_history
        for d, r in eh.iterrows():
            eps_hist.append({'date': str(d)[:10], 'actual': num(r.get('epsActual')), 'estimate': num(r.get('epsEstimate'))})
    except Exception:
        pass

    news = fetch_news(tk, symbol, news_problems)
    if not news and news_problems:
        warnings.append('News not retrieved: ' + '; '.join(news_problems))
    return {'symbol': symbol, 'name': info.get('longName') or info.get('shortName'), 'sector': info.get('sector'), 'industry': info.get('industry'), 'summary': info.get('longBusinessSummary'),
            'currency': cur, 'price': price if fin_ok else None, 'marketCap': mcap if fin_ok else None, 'employees': info.get('fullTimeEmployees'), 'beta': info.get('beta'),
            'insiders': info.get('heldPercentInsiders'), 'sharesOutstanding': info.get('sharesOutstanding'),
            'officers': [{'name': o.get('name'), 'title': o.get('title'), 'age': o.get('age')} for o in (info.get('companyOfficers') or [])][:6],
            'forwardEps': num(info.get('forwardEps')) if fin_ok else None, 'trailingEps': num(info.get('trailingEps')) if fin_ok else None,
            'high52': (num(info.get('fiftyTwoWeekHigh')) or 0) * scale or None, 'low52': (num(info.get('fiftyTwoWeekLow')) or 0) * scale or None,
            'annual': annual, 'ttm': ttm, 'quarterRevenueGrowth': qgrowth, 'prices': prices, 'epsHistory': eps_hist, 'news': news, 'warnings': warnings}


# ---------- files ----------
def out_dir():
    d = HUB / 'valuation'
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_symbol(symbol, fetcher=fetch):
    symbol = symbol.strip().upper()
    if not SYMBOL_RE.fullmatch(symbol):
        raise ValueError(f'Not a valid symbol: {symbol!r}')
    raw = fetcher(symbol)
    if len(raw.get('annual') or []) < 2:
        raise ValueError(f'Yahoo has too little financial history for {symbol} (need two years of results).')
    report = analyse(raw)
    (out_dir() / f'{symbol}.json').write_text(json.dumps(report, indent=1, default=str), encoding='utf-8')
    update_index(report)
    return report


def update_index(report):
    p = out_dir() / 'index.json'
    try:
        items = json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        items = []
    row = {'symbol': report['symbol'], 'name': report['business'].get('name'), 'phase': report['phase']['phase'], 'phaseName': report['phase']['name'],
           'multiple': report['valuation']['label'], 'score': report['valuation']['score'], 'rating': report['valuation']['rating'], 'headline': report['verdict']['headline'],
           'tone': report['verdict']['tone'], 'generatedAt': report['generatedAt']}
    items = [i for i in items if i.get('symbol') != row['symbol']] + [row]
    p.write_text(json.dumps(sorted(items, key=lambda i: i['symbol']), indent=1), encoding='utf-8')


def watch_symbols():
    """Everything the paper books hold or have queued, plus the picker's buy proposals."""
    syms = set()
    db = HUB / 'paper-books.sqlite'
    if db.exists():
        import sqlite3
        con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
        syms |= {r[0] for r in con.execute('SELECT symbol FROM positions')}
        syms |= {r[0] for r in con.execute("SELECT symbol FROM orders WHERE status IN ('pending','paper_filled') AND side='BUY'")}
        con.close()
    pk = HUB / 'trendsai' / 'picker-latest.json'
    if pk.exists():
        try:
            syms |= {b['symbol'] for b in json.loads(pk.read_text(encoding='utf-8')).get('buys', [])}
        except Exception:
            pass
    return sorted(s for s in syms if SYMBOL_RE.fullmatch(s))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    symbols = watch_symbols() if '--watch' in argv else [a for a in argv if not a.startswith('--')]
    if not symbols:
        print('Give one or more symbols, for example: python scripts/hub_valuation.py NVDA')
        return 2
    bad = 0
    for s in symbols:
        try:
            r = run_symbol(s)
            v = r['valuation']
            print(f"{r['symbol']}: phase {r['phase']['phase']} ({r['phase']['name']}), {v['label']} {v['current']:.1f}x" if v['current'] else f"{r['symbol']}: phase {r['phase']['phase']}", '-', r['verdict']['headline'])
        except Exception as e:
            bad += 1
            print(f'{s}: FAILED {type(e).__name__}: {e}')
    return 1 if bad == len(symbols) else 0


if __name__ == '__main__':
    sys.exit(main())
