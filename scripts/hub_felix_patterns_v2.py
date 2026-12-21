"""felix-swings-v2: chart-shape detector rebuilt from Felix Prehn's own annotated charts and captions.

What it looks for (from his BETA, RGTI, SCCO, TENB, GDX and WPM drawings and the transcript passages):
  * a visible zig-zag: at least five alternating legs, each a real swing for that stock (measured against
    its own average true range, not a fixed percentage), typically 2-6 weeks per leg;
  * highs "in the same place" (a flat ceiling touched at least twice) with flat or rising lows, OR clearly
    rising lows under a flat/rising ceiling (SCCO, WPM "rising heartbeat"), OR repeated equal lows (TENB);
  * context: a base after a long decline ("late stages of selling") or a continuation above a rising MA200;
  * volume: buying volume on up days outweighing selling volume, and heavy volume on the breakout;
  * entries: close above the ceiling, or his lower-risk variant, a close above the highest close in the base,
    with price back above the 50-day average.
Pivots are confirmed only when price has already reversed by a full swing, so nothing uses future bars.
These are OUR numerical translations of what he draws; he has not published his exact rules. Research only:
no orders, no paper fills, no AURORA link.
"""
import math
import numpy as np

VERSION = 'felix-swings-v2'
RULES = dict(version=VERSION, atrBars=14, swingAtr=1.5, minSwing=0.035, maxSwing=0.12, minLegBars=4, minPivots=5,
             minBaseBars=30, maxBaseBars=200, minFill=0.55, maxDrift=1.6, flatDrift=0.6, maxDecline=1.2, maxSpread=0.30, ceilingTouches=2, bandAtr=1.25, bandRange=0.22, priorDecline=0.20,
             priorLookback=150, breakoutVolume=1.5, maxExtension=0.04, maxRisk=0.30, holdBars=40, climaxVolume=2.0, accumulationMin=1.2, ma200Overhead=0.03, maxAboveMA200=0.40, pullbackRun=0.25, pullbackBand=0.03,
             scope='Our translation of Felix chart drawings; unvalidated. Daily completed bars only.')


def _arr(bars, k):
    return np.array([float(b[k]) for b in bars])


def sma(x, n):
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        c = np.cumsum(np.insert(x, 0, 0.0))
        out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def atr_pct(h, l, c, n):
    tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
    a = np.full(len(c), np.nan)
    a[n:] = sma(tr, n)[n - 1:]
    return a / c


def zigzag(c, thr):
    """Alternating swing pivots on closes. A pivot is confirmed on the first bar that has reversed from it by
    the stock's own swing threshold, so pivot['confirmed'] is the earliest bar at which it could be known."""
    piv, n = [], len(c)
    start = next((i for i in range(n) if np.isfinite(thr[i])), None)
    if start is None:
        return piv
    ext_i, trend = start, 0  # trend +1 hunting a high, -1 hunting a low
    lo_i = hi_i = start
    for i in range(start + 1, n):
        t = thr[i]
        if trend >= 0 and c[i] > c[hi_i]: hi_i = i
        if trend <= 0 and c[i] < c[lo_i]: lo_i = i
        if trend >= 0 and c[i] <= c[hi_i] * (1 - t) and (trend == 1 or hi_i > start):
            piv.append(dict(i=hi_i, kind='high', price=float(c[hi_i]), confirmed=i)); trend, lo_i = -1, i
        elif trend <= 0 and c[i] >= c[lo_i] * (1 + t) and (trend == -1 or lo_i > start):
            piv.append(dict(i=lo_i, kind='low', price=float(c[lo_i]), confirmed=i)); trend, hi_i = 1, i
    # collapse any accidental same-kind neighbours
    out = []
    for p in piv:
        if out and out[-1]['kind'] == p['kind']:
            better = p['price'] > out[-1]['price'] if p['kind'] == 'high' else p['price'] < out[-1]['price']
            if better: out[-1] = p
        else:
            out.append(p)
    return out


def _fit_slope(points):
    if len(points) < 2: return 0.0
    x = np.array([p['i'] for p in points], float); y = np.array([p['price'] for p in points])
    return float(np.polyfit(x, y, 1)[0])


def classify(seq, c, atrp, t):
    """Classify one candidate run of alternating pivots ending at decision bar t. Returns None if not a base.

    The test that separates Felix's bases from ordinary trends: fit one straight line through all the swing
    points. In a base the highs sit together on one side of it and the lows on the other (a channel), each leg
    crosses most of that channel ("up down up down"), and the channel itself does not travel far."""
    highs = [p for p in seq if p['kind'] == 'high']; lows = [p for p in seq if p['kind'] == 'low']
    if len(highs) < 2 or len(lows) < 2: return None
    s, e = seq[0]['i'], t
    if not RULES['minBaseBars'] <= e - s + 1 <= RULES['maxBaseBars']: return None
    if any(b['i'] - a['i'] < RULES['minLegBars'] for a, b in zip(seq, seq[1:])): return None
    x = np.array([p['i'] for p in seq], float); y = np.array([p['price'] for p in seq])
    slope = float(np.polyfit(x, y, 1)[0])
    res = y - slope * x
    hi = np.array([r for r, p in zip(res, seq) if p['kind'] == 'high']); lo = np.array([r for r, p in zip(res, seq) if p['kind'] == 'low'])
    width = float(hi.mean() - lo.mean())
    if width <= 0: return None
    drift = slope * (e - s) / width                      # how many channel-widths the base travels
    hi_spread, lo_spread = float(hi.std()) / width, float(lo.std()) / width
    legs = np.abs(np.diff(res))
    fill = float(np.median(legs)) / width                # each swing should cross most of the channel
    mid = float(np.mean(c[s:t + 1]))
    if width / mid < RULES['minSwing']: return None
    if fill < RULES['minFill'] or drift < -RULES['maxDecline'] or drift > RULES['maxDrift']: return None
    ceiling, floor = max(p['price'] for p in highs), min(p['price'] for p in lows)
    band = max(RULES['bandAtr'] * atrp[t] * mid, RULES['bandRange'] * (ceiling - floor))
    inside = c[s:t]
    if inside.max() > ceiling + band or inside.min() < floor - band: return None
    rising_steps = sum(b['price'] > a['price'] for a, b in zip(lows, lows[1:]))
    top_touches = sum(p['price'] >= ceiling - band for p in highs)
    low_touches = sum(p['price'] <= floor + band for p in lows)
    kind = None
    if hi_spread <= RULES['maxSpread'] and lo_spread <= RULES['maxSpread']:
        kind = 'heartbeat' if abs(drift) <= RULES['flatDrift'] else 'rising_heartbeat' if drift > 0 else None
    if kind is None and lo_spread <= RULES['maxSpread'] and low_touches >= 3 and drift <= RULES['flatDrift']:
        kind = 'multiple_bottom'
    if kind == 'heartbeat' and top_touches < RULES['ceilingTouches']: return None  # "highs in the same place"
    if not kind: return None
    # Trigger: flat bases break the ceiling; rising bases break the latest swing high (his "break of this line").
    trigger_level = ceiling if kind != 'rising_heartbeat' else max(p['price'] for p in highs[-2:])
    return dict(type=kind, start=s, ceiling=trigger_level, floor=floor, band=band, topTouches=top_touches,
                lowTouches=low_touches, risingLowSteps=rising_steps, legs=len(seq) - 1, drift=round(drift, 2),
                channelFill=round(fill, 2), highestClose=float(c[s:t].max()), lastLow=lows[-1]['price'], pivots=seq)


def detect_at(bars, t, cache=None):
    """Best base visible at decision bar t (inclusive) using only bars[0..t]."""
    c, h, l, v = (cache or {}).get('c'), None, None, None
    if cache is None:
        cache = prepare(bars)
    c, atrp, piv = cache['c'], cache['atrp'], cache['piv']
    known = [p for p in piv if p['confirmed'] <= t]
    best = None
    for k in range(len(known) - RULES['minPivots'] + 1):
        seq = known[k:]
        if t - seq[0]['i'] > RULES['maxBaseBars']: continue
        if seq[0]['kind'] != 'low': continue  # a base starts at the first low after the prior move
        f = classify(seq, c, atrp, t)
        rank = lambda x: (x['type'] != 'multiple_bottom', x['legs'], x['topTouches'])
        if f and (best is None or rank(f) > rank(best)):
            best = f
    return best


def prepare(bars):
    c, h, l = _arr(bars, 'close'), _arr(bars, 'high'), _arr(bars, 'low')
    atrp = atr_pct(h, l, c, RULES['atrBars'])
    thr = np.clip(RULES['swingAtr'] * atrp, RULES['minSwing'], RULES['maxSwing'])
    vol = np.array([float(b.get('volume') or 0) for b in bars])
    return dict(c=c, atrp=atrp, thr=thr, piv=zigzag(c, thr), v=vol, ma50=sma(c, 50), ma200=sma(c, 200))


def _trigger(f):
    return min(f['ceiling'], f['highestClose']) if f['type'] == 'multiple_bottom' else f['ceiling']


def assess(bars, t=None, cache=None, held=None):
    """State at decision bar t. `held` is the formation recognised on an earlier bar: like a person watching a
    chart, we keep watching a recognised base until it breaks out or fails, even if later wiggles blur it."""
    cache = cache or prepare(bars)
    t = len(bars) - 1 if t is None else t
    c, v, ma50, ma200 = cache['c'], cache['v'], cache['ma50'], cache['ma200']
    # The base is judged up to the previous bar; bar t is the possible breakout bar.
    f = detect_at(bars, t - 1, cache)
    if not f and held and t - held['lastPivot'] <= RULES['holdBars'] and held['floor'] - held['band'] <= c[t - 1] <= _trigger(held) * (1 + RULES['maxExtension']):
        f = held
    if not f: return dict(state='no_setup', time=bars[t]['time'])
    f.setdefault('lastPivot', f['pivots'][-1]['i'])
    s = f['start']
    pre = c[max(0, s - RULES['priorLookback']):s + 1]
    decline = 1 - f['floor'] / pre.max() if len(pre) else 0
    ma200_rising = np.isfinite(ma200[t]) and t >= 20 and ma200[t] > ma200[t - 20]
    context = 'after_decline' if decline >= RULES['priorDecline'] else 'uptrend_continuation' if ma200_rising and c[t] > ma200[t] else 'sideways'
    # Volume, as he reads it on TENB: big red selling spikes on the way down ("the last people out of the
    # burning building"), then heavier volume on green days ("fresh money").
    d_all = np.diff(c, prepend=c[0])
    avg50 = float(v[max(0, t - 70):t].mean()) if t > 0 else 0.0
    pre_lo = max(0, s - 60)
    selling_climax = bool(avg50 > 0 and any(v[i] >= RULES['climaxVolume'] * avg50 and d_all[i] < 0 for i in range(pre_lo, t)))
    r0 = max(s, t - 20); dr, vr = d_all[r0:t], v[r0:t]
    up, dn = vr[dr > 0].sum(), vr[dr < 0].sum()
    accumulation = float(up / dn) if dn > 0 else None
    rv = float(v[t] / v[t - 20:t].mean()) if t >= 20 and v[t - 20:t].mean() > 0 else None
    above50 = bool(np.isfinite(ma50[t]) and c[t] > ma50[t])
    # A lower low inside the base weakens it (his SCCO example): wait for the previous high instead.
    lows = [p for p in f['pivots'] if p['kind'] == 'low']
    lower_low = len(lows) >= 2 and lows[-1]['price'] < lows[-2]['price'] - f['band'] and f['type'] != 'multiple_bottom'
    trig_close = f['highestClose']
    trigger = f['ceiling'] if lower_low else _trigger(f)
    if lower_low:
        trigger = max(trigger, max(p['price'] for p in f['pivots'] if p['kind'] == 'high'))
    # A breakout means price came up to the line and went through it, not a one-day leap from the floor.
    approached = c[t - 1] >= f['floor'] + 0.5 * (trigger - f['floor'])
    broke = c[t] > trigger and c[t - 1] <= trigger and approached
    stop = f['lastLow'] if f['type'] != 'multiple_bottom' else f['floor']
    risk = (c[t] - stop) / c[t] + 0.002
    atr_now = float(cache['atrp'][t]) if np.isfinite(cache['atrp'][t]) else 0.0
    # "We've gone above the key moving average lines... I'm waiting to take out that one" (GDX), and a price 60%
    # above the 200-day "is a stretched rubber band".
    m200 = float(ma200[t]) if np.isfinite(ma200[t]) else None
    overhead200 = m200 is not None and c[t] < m200 <= c[t] * (1 + RULES['ma200Overhead'])
    stretched = m200 is not None and c[t] > m200 * (1 + RULES['maxAboveMA200'])
    height = f['ceiling'] - f['floor']; drop = pre.max() - f['floor'] if len(pre) else 0
    tightness = float(height / drop) if drop > 0 else None   # small = a tight base after a big fall
    checks = dict(breakout=bool(broke), volume=rv is not None and rv >= RULES['breakoutVolume'], above50=above50,
                  clearOfMA200=not overhead200, notStretched=not stretched,
                  notExtended=c[t] <= trigger * (1 + max(RULES['maxExtension'], atr_now)), risk=0 < risk <= RULES['maxRisk'])
    dist = trigger / c[t] - 1
    state = 'entry_ready' if all(checks.values()) else 'breakout_unconfirmed' if broke else 'watchlist' if 0 <= dist <= 0.06 and checks['risk'] else 'forming'
    bars_long = t - s + 1
    score = min(100, 25 + 5 * min(f['legs'], 8) + 5 * min(f['topTouches'], 3) + 3 * min(f['lowTouches'] + f['risingLowSteps'], 4)
                + min(10, bars_long / 15)                                   # "the longer this goes on for, the better"
                + (8 if context != 'sideways' else 0) + (6 if tightness is not None and tightness <= 0.6 else 0)
                + (5 if selling_climax else 0) + (6 if accumulation and accumulation >= RULES['accumulationMin'] else 0)
                - (12 if lower_low else 0))
    warnings = [w for w, on in (('Lower low inside the base: wait for the previous high', lower_low),
                                ('200-day average sits just overhead', overhead200),
                                ('Price is stretched far above the 200-day average', stretched)) if on]
    return dict(state=state, time=bars[t]['time'], _held=f, formation=dict({k: f[k] for k in f if k != 'pivots'},
                start=bars[f['start']]['time'], pivots=[dict(time=bars[p['i']]['time'], kind=p['kind'], price=p['price']) for p in f['pivots']]),
                context=context, priorDecline=round(float(decline), 3), accumulation=accumulation, relativeVolume=rv,
                sellingClimax=selling_climax, lowerLow=bool(lower_low), tightness=tightness, baseBars=bars_long, warnings=warnings,
                trigger=trigger, conservativeTrigger=trig_close, stop=stop, risk=round(float(risk), 4), checks=checks,
                distanceToTrigger=round(float(dist), 4), shapeScore=round(float(score), 1),
                authority='Chart-only research. Not a buy instruction; news, fundamentals and your own review still apply.')


def scan_history(bars):
    """Every decision bar's state, for recall checks and backtests (no look-ahead)."""
    cache, held, out = prepare(bars), None, []
    for t in range(60, len(bars)):
        r = assess(bars, t, cache, held)
        f = r.pop('_held', None)
        held = None if r['state'] in ('no_setup', 'entry_ready', 'breakout_unconfirmed') and r['state'] != 'no_setup' or (f is None) else f
        if r['state'] in ('entry_ready', 'breakout_unconfirmed'): held = None
        out.append(r)
    return out


def latest(bars):
    """Current state for the live scanner, replaying recent history so a recognised base is not forgotten."""
    rows = scan_history(bars)
    return rows[-1] if rows else dict(state='no_setup', time=bars[-1]['time'] if bars else None)


def ma200_pullback(bars, cache=None):
    """His gold/silver setup: a long uptrend that ran well above its 200-day average comes back to touch it
    ("every big institution watches it"). Watchlist context only; it is not a breakout entry."""
    cache = cache or prepare(bars)
    c, ma200 = cache['c'], cache['ma200']; t = len(c) - 1
    w = min(120, t - 199)
    if w < 30 or not np.isfinite(ma200[t]): return None
    rising = ma200[t] > ma200[t - w]
    ran = float(np.nanmax(c[t - w:t] / ma200[t - w:t]) - 1)
    gap = float(c[t] / ma200[t] - 1)
    if rising and ran >= RULES['pullbackRun'] and gap <= RULES['pullbackBand']:
        return dict(type='ma200_pullback', time=bars[t]['time'], priorStretch=round(ran, 3), distanceToMA200=round(gap, 3),
                    note='Long uptrend back at its rising 200-day average. Context for the watchlist, not an entry signal.')
    return None


def sector_strength(bars_by_symbol, sector_of):
    """'We're watching for overall industry strength': share of each sector's stocks above their 50-day average.
    A setup in a sector where most names are falling is flagged rather than chased (his miner screen with zero passes)."""
    tally = {}
    for sym, bars in bars_by_symbol.items():
        sec = sector_of.get(sym)
        if not sec or len(bars) < 50: continue
        c = _arr(bars, 'close'); a = tally.setdefault(sec, [0, 0]); a[1] += 1
        a[0] += 1 if c[-1] > c[-50:].mean() else 0
    return {sec: dict(share_above_50d=round(a / n, 2), stocks=n, weak=n >= 4 and a / n < 0.35) for sec, (a, n) in tally.items()}


# ---------------------------------------------------------------------------------------------------------
# Adapter: the existing Felix terminal page reads the history-swings-v1 shape. These two functions present v2
# results in that shape (formations list, selected formation, entryResearch) so the page works unchanged.
# ---------------------------------------------------------------------------------------------------------
HISTORY_VERSION = VERSION
HISTORY_RULES = RULES
detect = None  # set below, after detect_history is defined


def detect_history(bars):
    """Every distinct formation v2 recognised across the full history, replayed bar by bar (no look-ahead)."""
    n = len(bars)
    if n < 90:
        return {'rules': RULES, 'barsSearched': n, 'formations': [], 'selected': None, 'retrospective': True}
    times = [b['time'] for b in bars]
    cache, held, seen = prepare(bars), None, {}
    idx = {t: i for i, t in enumerate(times)}
    for t in range(60, n):
        r = assess(bars, t, cache, held)
        f = r.pop('_held', None)
        held = f if r['state'] in ('forming', 'watchlist') else None
        fm = r.get('formation')
        if not fm:
            continue
        key = (fm['start'], fm['type'])
        rec = seen.get(key)
        if rec is None:
            rec = seen[key] = dict(type=fm['type'], startIndex=idx[fm['start']], start=fm['start'], recognizedAt=times[t],
                                   resistance=r['trigger'], support=fm['floor'], pivots=[], firstState=r['state'])
        rec.update(endIndex=t, end=times[t], resistance=r['trigger'], support=fm['floor'], lastState=r['state'], lastRow=r,
                   shapeScore=max(rec.get('shapeScore', 0), r['shapeScore']), swingCount=fm['legs'],
                   pivots=[dict(index=idx[p['time']], time=p['time'], price=p['price'], kind=p['kind']) for p in fm['pivots']])
        if r['state'] in ('entry_ready', 'breakout_unconfirmed') and 'breakoutAt' not in rec:
            rec['breakoutAt'] = times[t]
    out = []
    for rec in seen.values():
        last = rec.pop('lastRow'); state = rec.pop('lastState'); rec.pop('firstState', None)
        current = rec['endIndex'] >= n - 2 and state in ('forming', 'watchlist', 'entry_ready', 'breakout_unconfirmed')
        rec.update(barCount=rec['endIndex'] - rec['startIndex'] + 1, current=current,
                   status=('current_breakout' if state in ('entry_ready', 'breakout_unconfirmed') else 'forming') if current
                   else ('historical_breakout' if 'breakoutAt' in rec else 'historical_base'))
        out.append(rec)
    out.sort(key=lambda p: p['startIndex'])
    selected = max(out, key=lambda p: (p['current'], p['endIndex'], p['shapeScore']), default=None)
    return {'rules': RULES, 'barsSearched': n, 'historyStart': times[0], 'historyEnd': times[-1], 'formations': out,
            'selected': selected, 'retrospective': True}


_LABELS = dict(breakout='Waiting for a completed daily close through the line', volume='Waiting for volume of at least 1.5x the 20-day average',
               above50='Close must be above the 50-day average', clearOfMA200='200-day average sits just overhead',
               notStretched='Price is stretched far above the 200-day average', notExtended='Price is too far above the line to chase',
               risk='Stop distance exceeds the risk limit')


def entry_assessment(bars, history, data_status='retrieved'):
    """entryResearch in the page's shape, from the v2 assessment of the latest bar."""
    if len(bars) < 90:
        return {'state': 'no_setup', 'reasons': ['Not enough history'], 'distanceToBreakout': None, 'shapeScore': None}
    r = latest(bars)
    if r['state'] == 'no_setup':
        return {'state': 'no_setup', 'reasons': ['No current Felix-style base'], 'distanceToBreakout': None, 'shapeScore': None}
    checks = {k: bool(v) for k, v in r['checks'].items()}
    checks['freshSource'] = data_status == 'retrieved'
    reasons = [_LABELS[k] for k, v in checks.items() if not v and k in _LABELS]
    reasons += [w for w in r.get('warnings', []) if w not in reasons]
    if not checks['freshSource']:
        reasons.insert(0, 'Source unavailable or stale')
    state = r['state']
    if not checks['freshSource'] and state in ('entry_ready', 'watchlist', 'breakout_unconfirmed'):
        state = 'blocked'
    elif state == 'breakout_unconfirmed':
        state = 'blocked'      # the page knows entry_ready / watchlist / blocked; unconfirmed breakouts are shown with their reasons
    close = bars[-1]['close']
    return {'state': state, 'checks': checks, 'reasons': reasons, 'distanceToBreakout': r['distanceToTrigger'],
            'relativeVolume': r['relativeVolume'], 'shapeScore': r['shapeScore'], 'entryReference': close, 'invalidation': r['stop'],
            'maxNotionalFraction': min(.05, .005 / r['risk']) if r['risk'] > 0 else 0, 'context': r['context'],
            'priorDecline': r['priorDecline'], 'sellingClimax': r['sellingClimax'], 'accumulation': r['accumulation'],
            'conservativeTrigger': r['conservativeTrigger'], 'newsApproval': 'not_assessed',
            'authority': 'Chart-only research. Not a buy instruction; news, fundamentals and your own review still apply.'}


detect = detect_history
