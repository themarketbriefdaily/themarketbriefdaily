"""Gotobi USD/JPY paper strategy. PAPER ONLY: no broker, no orders, no account access.

Rule (from the community post and the Itto & Yamada 2017 paper, as described in the video; not independently verified):
on a gotobi day (the 5th, 10th, 15th, 20th, 25th and 30th, moved to the business day before if it is a weekend or
Japanese holiday) SELL USD/JPY at 09:55 Tokyo time, stop 12 pips above the entry, close at 10:30 Tokyo time.
Final spec (set 21 Nov 2026): size = 75x equity; drawdown throttle halves size at -20% from the equity peak and quarters it at -40%.
The x2-after-three-wins rule is only SHADOW-logged (its own virtual equity, kept off the real book) until trade 30 is reviewed.

Prices are Yahoo one-minute USDJPY=X bars (indicative mid prices, last 7 days only), so the nightly run catches up
on any gotobi day it missed within a week. Costs are an assumption, not a measured spread:
SPREAD_SLIPPAGE_PIPS + COMMISSION_PIPS per round trip (IC Markets Standard account: no commission). The forward test starts on START; earlier days are never replayed.
"""
import json, math
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote
from zoneinfo import ZoneInfo

BOOK_ID = 'gotobi-usdjpy'
LABEL = 'Gotobi USD/JPY'
START = date(2026, 11, 21)
CAPITAL_GBP = 2000.0
LEVERAGE = 75.0               # notional = LEVERAGE x equity x throttle multiplier
THROTTLE = ((0.40, 0.25), (0.20, 0.5))   # (drawdown from peak, size multiplier), checked in this order
CONVEX_WINS, CONVEX_FACTOR, CONVEX_LIVE_FROM = 3, 2.0, 30   # shadow only: x2 after 3 winning trades; review at trade 30
STOP_PIPS = 12.0
SPREAD_SLIPPAGE_PIPS = 1.3   # assumption for an IC Markets Standard account (0.8 pip mark-up plus the raw spread and some slippage)
COMMISSION_PIPS = 0.0        # Standard accounts charge no commission; use 1.1 for a Raw Spread account ($7 per lot round trip)
PIP = 0.01
TOKYO = ZoneInfo('Asia/Tokyo')
ENTRY_HM, EXIT_HM = (9, 55), (10, 30)

# National holidays (substitutes included) plus the bank closing days. Verify before relying on 2027.
HOLIDAYS = {date(*d) for d in [
    (2026, 1, 1), (2026, 1, 2), (2026, 1, 3), (2026, 1, 12), (2026, 2, 11), (2026, 2, 23), (2026, 3, 20), (2026, 4, 29),
    (2026, 5, 3), (2026, 5, 4), (2026, 5, 5), (2026, 5, 6), (2026, 7, 20), (2026, 8, 11), (2026, 9, 21), (2026, 9, 22),
    (2026, 9, 23), (2026, 10, 12), (2026, 11, 3), (2026, 11, 23), (2026, 12, 31),
    (2027, 1, 1), (2027, 1, 2), (2027, 1, 3), (2027, 1, 11), (2027, 2, 11), (2027, 2, 23), (2027, 3, 22), (2027, 4, 29),
    (2027, 5, 3), (2027, 5, 4), (2027, 5, 5), (2027, 7, 19), (2027, 8, 11), (2027, 9, 20), (2027, 9, 23), (2027, 10, 11),
    (2027, 11, 3), (2027, 11, 23), (2027, 12, 31)]}
HOLIDAYS_COVER = date(2027, 12, 31)


def is_business_day(d):
    return d.weekday() < 5 and d not in HOLIDAYS


def nominal_days(year, month):
    days = [5, 10, 15, 20, 25]
    last = (date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)).day
    days.append(30 if last >= 30 else last)   # February: its last day
    return [date(year, month, x) for x in days]


def gotobi_dates(year, month):
    out = set()
    for d in nominal_days(year, month):
        while not is_business_day(d):
            d -= timedelta(days=1)
        out.add(d)
    return sorted(out)


def is_gotobi(d):
    return d in gotobi_dates(d.year, d.month)


def utc_ts(d, hm):
    return int(datetime(d.year, d.month, d.day, hm[0], hm[1], tzinfo=TOKYO).timestamp())


def plan_trade(day, bars, gbpjpy):
    """Pure. bars: one-minute dicts {time,open,high,low,close}. Returns a trade record or a missed record."""
    by = {b['time']: b for b in bars}
    t_in, t_out = utc_ts(day, ENTRY_HM), utc_ts(day, EXIT_HM)
    if t_in not in by or t_out not in by:
        return {'date': day.isoformat(), 'status': 'missed', 'reason': 'No one-minute bar at 09:55 or 10:30 Tokyo time'}
    entry = by[t_in]['open']
    stop = entry + STOP_PIPS * PIP
    exit_price, how = by[t_out]['open'], 'time'
    for t in range(t_in, t_out, 60):
        b = by.get(t)
        if b and b['high'] >= stop:
            exit_price, how = max(stop, b['open']) if b['open'] >= stop else stop, 'stop'
            break
    if not gbpjpy or gbpjpy <= 0:
        return {'date': day.isoformat(), 'status': 'missed', 'reason': 'No GBP/JPY rate to convert the result'}
    return {'date': day.isoformat(), 'status': 'traded', 'entry': entry, 'exit': exit_price, 'exitedBy': how, 'stop': stop,
            'grossPips': (entry - exit_price) / PIP, 'gbpjpy': gbpjpy}


def throttle_mult(equity_now, peak):
    dd = round(1 - equity_now / peak, 9) if peak > 0 else 0.0
    for limit, mult in THROTTLE:
        if dd >= limit:
            return mult
    return 1.0


def convex_flag(prior_traded):
    last = prior_traded[-CONVEX_WINS:]
    return len(last) == CONVEX_WINS and all(t['netPips'] > 0 for t in last)


def settle(trade, equity, history=(), capital=None):
    """Add size and money to a planned trade. history: earlier traded records, oldest first.
    Real size is LEVERAGE x equity x throttle. A shadow book applies the same throttle and the x2-after-three-wins rule."""
    capital = CAPITAL_GBP if capital is None else capital
    net_pips = trade['grossPips'] - SPREAD_SLIPPAGE_PIPS - COMMISSION_PIPS
    peak = max([capital] + [t['equityAfter'] for t in history])
    size_mult = throttle_mult(equity, peak)
    notional = LEVERAGE * size_mult * equity
    units = notional * trade['gbpjpy'] / trade['entry']
    pnl = max(-equity, units * net_pips * PIP / trade['gbpjpy'])
    s_eq = history[-1].get('shadowEquityAfter', equity) if history else capital
    s_peak = max([capital] + [t.get('shadowEquityAfter', t['equityAfter']) for t in history])
    s_mult = throttle_mult(s_eq, s_peak) * (CONVEX_FACTOR if convex_flag(list(history)) else 1.0)
    s_pnl = max(-s_eq, LEVERAGE * s_mult * s_eq * net_pips * PIP / trade['entry'])
    return {**trade, 'units': units, 'notionalGBP': notional, 'leverage': LEVERAGE, 'sizeMult': size_mult, 'netPips': net_pips, 'pnlGBP': pnl,
            'equityAfter': equity + pnl, 'shadowSizeMult': s_mult, 'shadowPnlGBP': s_pnl, 'shadowEquityAfter': s_eq + s_pnl}


def next_gotobi(after):
    y, m = after.year, after.month
    for _ in range(3):
        for d in gotobi_dates(y, m):
            if d > after:
                return d
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return None


def due_days(today_utc, done):
    """Gotobi days from START whose 10:30 Tokyo exit has passed and that are not in the ledger yet (last 7 days only)."""
    now = int(today_utc.timestamp()); out = []
    d = max(START, (today_utc - timedelta(days=7)).astimezone(TOKYO).date())
    while d <= today_utc.astimezone(TOKYO).date():
        if is_gotobi(d) and d.isoformat() not in done and utc_ts(d, EXIT_HM) + 120 <= now:
            out.append(d)
        d += timedelta(days=1)
    return out


def blank():
    return {'id': BOOK_ID, 'capital': CAPITAL_GBP, 'start': START.isoformat(), 'trades': [], 'created': datetime.now(timezone.utc).isoformat()}


def equity(ledger):
    return ledger['capital'] + sum(t.get('pnlGBP', 0) for t in ledger['trades'])


def apply_days(ledger, days, bars, gbpjpy_at):
    """Pure-ish: appends one record per day, in date order. gbpjpy_at(day)->rate or None."""
    done = {t['date'] for t in ledger['trades']}
    for d in sorted(days):
        if d.isoformat() in done:
            continue
        plan = plan_trade(d, bars, gbpjpy_at(d))
        traded = [t for t in ledger['trades'] if t['status'] == 'traded']
        ledger['trades'].append(settle(plan, equity(ledger), traded, ledger['capital']) if plan['status'] == 'traded' else plan)
    return ledger


def fetch_bars(symbol):
    import hub_market_data as market, serve_market_site as feeds
    url = 'https://query1.finance.yahoo.com/v8/finance/chart/' + quote(symbol, safe='') + '?range=7d&interval=1m'
    return market.parse_chart(json.loads(feeds.read_url(url)), symbol, interval='1m').get('history', [])


def _path():
    from hub_research import RUNTIME
    return RUNTIME / 'gotobi' / 'ledger.json'


def load():
    p = _path()
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return blank()


def save(ledger):
    p = _path(); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp'); tmp.write_text(json.dumps(ledger, indent=1), encoding='utf-8'); tmp.replace(p)


def run(now=None):
    """Nightly step. Needs the network; safe to run any time (it only records finished, unrecorded gotobi days)."""
    now = now or datetime.now(timezone.utc)
    ledger = load()
    days = due_days(now, {t['date'] for t in ledger['trades']})
    if days:
        usdjpy, gbpjpy = fetch_bars('USDJPY=X'), fetch_bars('GBPJPY=X')
        def rate(d):
            t = utc_ts(d, EXIT_HM)
            return next((b['open'] for b in gbpjpy if b['time'] == t), None)
        apply_days(ledger, days, usdjpy, rate)
        save(ledger)
    return ledger


def summary(ledger=None, today=None):
    ledger = ledger or load()
    today = today or datetime.now(timezone.utc).astimezone(TOKYO).date()
    traded = [t for t in ledger['trades'] if t['status'] == 'traded']
    nxt = next_gotobi(max(today, START - timedelta(days=1)))
    eq = equity(ledger)
    wins = sum(1 for t in traded if t['netPips'] > 0)
    peak = max([ledger['capital']] + [t['equityAfter'] for t in traded])
    s_nav = traded[-1]['shadowEquityAfter'] if traded else ledger['capital']
    return {'capital': ledger['capital'], 'nav': eq, 'pnl': eq - ledger['capital'], 'trades': len(traded), 'missed': len(ledger['trades']) - len(traded),
            'wins': wins, 'avgNetPips': (sum(t['netPips'] for t in traded) / len(traded)) if traded else None, 'next': nxt.isoformat() if nxt else None,
            'leverage': LEVERAGE, 'nextSizeMult': throttle_mult(eq, peak), 'shadowNav': s_nav, 'convexLiveFrom': CONVEX_LIVE_FROM,
            'covered': HOLIDAYS_COVER.isoformat()}


REVIEW_GATES = ((2, 'Mechanics', 'Entry, stop and exit happen at the right times and the size matches the rule.'),
                (30, 'Cost and streak check', 'Real all-in cost near 1.3 pips? Do streaks still predict? Decide whether x2 after three wins goes live.'),
                (70, 'Full review', 'About 70 trades: enough to judge the edge against the 1.65-pip average.'))


def upcoming(today, n=8):
    out, d = [], max(today, START - timedelta(days=1))
    while len(out) < n:
        d = next_gotobi(d)
        if d is None:
            break
        out.append({'date': d.isoformat(), 'weekday': d.strftime('%a'), 'entryUtc': '00:55', 'exitUtc': '01:30'})
    return out


def page_data(ledger=None, today=None):
    """Everything the Money Hub Gotobi page shows, as plain JSON. Read-only for the app."""
    ledger = ledger or load()
    today = today or datetime.now(timezone.utc).astimezone(TOKYO).date()
    s = summary(ledger, today)
    traded = [t for t in ledger['trades'] if t['status'] == 'traded']
    eq = s['nav']
    peak = max([ledger['capital']] + [t['equityAfter'] for t in traded])
    streak = 0
    for t in reversed(traded):
        if t['netPips'] > 0:
            streak += 1
        else:
            break
    ref = traded[-1]['entry'] if traded else 158.0
    risk_pct = LEVERAGE * s['nextSizeMult'] * (STOP_PIPS + SPREAD_SLIPPAGE_PIPS + COMMISSION_PIPS) * PIP / ref * 100
    stops = sum(1 for t in traded if t['exitedBy'] == 'stop')
    n = len(traded)
    return {**s, 'updatedAt': datetime.now(timezone.utc).isoformat(), 'peak': peak, 'drawdown': (1 - eq / peak) if peak > 0 else 0.0,
            'winStreak': streak, 'stops': stops, 'stopRate': (stops / n) if n else None,
            'notionalNext': LEVERAGE * s['nextSizeMult'] * eq, 'riskPctNext': risk_pct, 'stopPips': STOP_PIPS, 'costPips': SPREAD_SLIPPAGE_PIPS + COMMISSION_PIPS,
            'convexWins': CONVEX_WINS, 'convexFactor': CONVEX_FACTOR, 'shadowSizeMultNext': throttle_mult(s['shadowNav'], max([ledger['capital']] + [t.get('shadowEquityAfter', t['equityAfter']) for t in traded])) * (CONVEX_FACTOR if convex_flag(traded) else 1.0),
            'stopAndReview': bool((1 - eq / peak) >= 0.40) if peak > 0 else False,
            'gates': [{'at': a, 'name': b, 'what': c, 'done': n >= a} for a, b, c in REVIEW_GATES],
            'upcoming': upcoming(today), 'log': ledger['trades']}


def write_page(ledger=None):
    p = _path().with_name('page.json'); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp'); tmp.write_text(json.dumps(page_data(ledger), indent=1), encoding='utf-8'); tmp.replace(p)


if __name__ == '__main__':
    l = run()
    write_page(l)
    print(json.dumps(summary(l)))
