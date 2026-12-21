"""TrendsAI rebuild, following TradeVision's own public description of TrendsAI.

Research only. This module never places orders; the optional --paper step only
queues proposals into the isolated hub paper ledger.

What TradeVision has published, and how each part is rebuilt here
(sources: tradevision.io glossary + "Understanding TradeVision's TrendsAI" guide):

  * TrendsAI v0 / Model A0 (the live signal):  "long-only AI-trained indicator
    that provides regular entry and exit signals, based on the EMA and ATR
    strategies", daily timeframe only.  A0 = TrendMeter (EMA alignment over
    short/medium/long EMAs) + SuperTrend (ATR multiple), with parameters chosen
    by walk-forward optimisation for return or Sharpe ("train e.g. 2015-2021,
    test 2022-present").  -> v0_signals() + walk_forward().  Parameters are
    re-chosen every year on all data before that year (anchored WFO) and the
    performance we report is out-of-sample only.
  * Breakout Indicator: "momentum indicator that highlights stocks that recently
    broke from their respective trading stages".  The stage language and
    Mansfield RS (used in v1) are Stan Weinstein's stage analysis, so this is a
    weekly stage-1 base -> stage-2 breakout detector.  -> breakouts().
  * TrendsAI v1: ten daily indicator "bands" combined into a 1-10 trend score.
    -> v1_score().
  * TrendsAI v3: an AI model labelling a stock bullish when price 30 trading
    days ahead is above its previous 30-day level, from 5 features (% from last
    close, % from MA7, % from MA14, MACD, EMA crossover); first rolled out on the
    S&P 500.  -> v3_model() (gradient-boosted trees, yearly walk-forward).
  * TrendsAI v2 (a Hidden Markov Model) was superseded by v3/A0, so not rebuilt.

TradeVision does not publish exact EMA lengths, ATR settings, model weights or
WFO window sizes; the grids below are our choices and are listed in the output.
"""
from datetime import datetime, timezone, date
from pathlib import Path
import argparse, json, math, sys, time
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
try:
    from hub_research import RUNTIME
except Exception:  # standalone use / tests
    RUNTIME = Path.home() / 'AppData/Local/MarketBriefDaily/InvestmentHub'
OUT = RUNTIME / 'trendsai'
VERSION = 'trendsai-rebuild-1'
COST = 0.001                    # per side, same illustrative cost as the paper books
WFO_START = 2015                # TradeVision's stated training start
FIRST_TEST = 2022               # TradeVision's stated first out-of-sample year
EMA_SETS = [(10, 20, 50), (20, 50, 100), (20, 50, 200), (9, 21, 55)]
FAST = [3, 5]                   # the "most recent" EMA compared with the three
ST_ATR = [10, 14, 20]
ST_MULT = [2.0, 2.5, 3.0, 3.5, 4.0]
EXITS = ['supertrend', 'either']
GRID = [(f, e, a, m, x) for e in EMA_SETS for f in FAST for a in ST_ATR for m in ST_MULT for x in EXITS]
FRESH_DAYS = 5                  # a signal in the last 5 sessions shows as BULLISH / BEARISH
BREAKOUT_FRESH_WEEKS = 3


# ---------------------------------------------------------------- indicators
def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()

def atr(h, l, c, n):
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()

def supertrend(h, l, c, n, mult):
    """Standard SuperTrend. Returns (direction +1/-1, trailing line). Causal."""
    a = atr(h, l, c, n).to_numpy(); hl2 = ((h + l) / 2).to_numpy(); cl = c.to_numpy()
    ub = hl2 + mult * a; lb = hl2 - mult * a
    fu = ub.copy(); fl = lb.copy(); d = np.ones(len(cl)); line = np.full(len(cl), np.nan)
    for i in range(1, len(cl)):
        fu[i] = ub[i] if ub[i] < fu[i - 1] or cl[i - 1] > fu[i - 1] else fu[i - 1]
        fl[i] = lb[i] if lb[i] > fl[i - 1] or cl[i - 1] < fl[i - 1] else fl[i - 1]
        if d[i - 1] < 0 and cl[i] > fu[i]: d[i] = 1
        elif d[i - 1] > 0 and cl[i] < fl[i]: d[i] = -1
        else: d[i] = d[i - 1]
        line[i] = fl[i] if d[i] > 0 else fu[i]
    return pd.Series(d, c.index), pd.Series(line, c.index)


# ---------------------------------------------------------------- v0 / A0
def v0_signals(df, params, st_cache=None):
    """Long-only position decided at each daily close (1 = in, 0 = out)."""
    fast, (s, m, lg), n, mult, exit_mode = params
    c = df['close']
    key = (n, mult)
    if st_cache is not None and key in st_cache: d, line = st_cache[key]
    else:
        d, line = supertrend(df['high'], df['low'], c, n, mult)
        if st_cache is not None: st_cache[key] = (d, line)
    f, es, em, el = ema(c, fast), ema(c, s), ema(c, m), ema(c, lg)
    bull = (f > es) & (f > em) & (f > el)
    bear = (f < es) & (f < em) & (f < el)
    entry = (d > 0) & bull
    exit_ = (d < 0) if exit_mode == 'supertrend' else ((d < 0) | bear)
    pos = pd.Series(np.where(entry, 1.0, np.where(exit_, 0.0, np.nan)), c.index).ffill().fillna(0.0)
    pos.iloc[:lg] = 0.0                       # no signal until the long EMA has warmed up
    return pos, line

def strategy_returns(close, pos):
    """Signal at close t is held from close t to close t+1; cost charged on each change."""
    ret = close.pct_change().fillna(0.0)
    trades = pos.diff().abs().fillna(pos.iloc[0])
    return pos.shift(1).fillna(0.0) * ret - trades.shift(1).fillna(0.0) * COST

def sharpe(r):
    sd = r.std()
    return float(r.mean() / sd * math.sqrt(252)) if sd and sd > 0 else -math.inf

def max_dd(r):
    eq = (1 + r).cumprod(); return float((eq / eq.cummax() - 1).min()) if len(eq) else 0.0

def walk_forward(df, objective='sharpe', today=None):
    """Anchored yearly WFO: for each test year Y, choose the grid point with the best
    training objective on data from WFO_START to Y-1, then trade year Y with it."""
    today = today or df.index[-1].date()
    df = df[df.index >= pd.Timestamp(WFO_START - 1, 1, 1)]   # one warm-up year before training
    if len(df) < 400: return None
    cache = {}; rets = {}; poss = {}
    for p in GRID:
        pos, _ = v0_signals(df, p, cache); poss[p] = pos; rets[p] = strategy_returns(df['close'], pos)
    R = pd.DataFrame(rets)
    first_year = max(FIRST_TEST, df.index[0].year + 4)
    years = list(range(first_year, today.year + 1))
    chosen = {}; oos = []
    for y in years:
        train = R[(R.index >= pd.Timestamp(WFO_START, 1, 1)) & (R.index < pd.Timestamp(y, 1, 1))]
        test = R[(R.index >= pd.Timestamp(y, 1, 1)) & (R.index < pd.Timestamp(y + 1, 1, 1))]
        if len(train) < 500 or test.empty: continue
        best, best_v = None, -math.inf
        for p in GRID:
            pos_tr = poss[p].loc[train.index]
            if int((pos_tr.diff() > 0).sum()) < 3: continue        # need a real trading history
            v = sharpe(train[p]) if objective == 'sharpe' else float((1 + train[p]).prod() - 1)
            if v > best_v: best, best_v = p, v
        if best is None: continue
        chosen[y] = best; oos.append(test[best])
    if not oos: return None
    o = pd.concat(oos)
    live = chosen[max(chosen)]
    bh = df['close'].pct_change().loc[o.index].fillna(0.0)
    pos_live, line = v0_signals(df, live, cache)
    p_oos = pd.concat([poss[chosen[y]].loc[str(y)] for y in chosen])
    return {'params': live, 'chosenByYear': {str(y): describe(p) for y, p in chosen.items()},
            'oos': {'from': o.index[0].date().isoformat(), 'to': o.index[-1].date().isoformat(),
                    'trendsai': float((1 + o).prod() - 1), 'buyHold': float((1 + bh).prod() - 1),
                    'trendsaiMaxDD': max_dd(o), 'buyHoldMaxDD': max_dd(bh),
                    'trendsaiSharpe': sharpe(o), 'buyHoldSharpe': sharpe(bh),
                    'timeInMarket': float(p_oos.mean()), 'entries': int((p_oos.diff() > 0).sum())},
            'pos': pos_live, 'line': line}

def describe(p):
    f, (s, m, l), n, mult, x = p
    return {'fastEMA': f, 'emas': [s, m, l], 'atrLength': n, 'atrMultiple': mult, 'exit': x}

def signal_state(pos, line, close):
    """TradeVision-style labels: BULLISH = buy signal in the last few sessions,
    HOLD = still in, BEARISH = sell signal in the last few sessions, NEUTRAL = out."""
    changes = pos.diff().fillna(0)
    last = changes[changes != 0]
    when = last.index[-1] if len(last) else None
    ago = int((pos.index > when).sum()) if when is not None else None
    on = pos.iloc[-1] > 0
    if on: state = 'BULLISH' if ago is not None and ago < FRESH_DAYS else 'HOLD'
    else: state = 'BEARISH' if ago is not None and ago < FRESH_DAYS else 'NEUTRAL'
    return {'state': state, 'in': bool(on), 'lastSignal': ('BUY' if on else 'SELL') if when is not None else None,
            'lastSignalDate': when.date().isoformat() if when is not None else None, 'sessionsAgo': ago,
            'stop': float(line.iloc[-1]) if on and np.isfinite(line.iloc[-1]) and line.iloc[-1] < close.iloc[-1] else None}


# ---------------------------------------------------------------- v1 score
def rsi(c, n=14):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def mansfield(c, bench):
    if bench is None: return None
    b = bench.reindex(c.index).ffill()
    rp = c / b
    return rp / rp.rolling(260).mean() - 1

def v1_score(df, bench=None):
    c, h, l, o, v = df['close'], df['high'], df['low'], df['open'], df['volume'].fillna(0)
    mean_px = (h + l + c) / 3
    macd = ema(c, 12) - ema(c, 26); hist = macd - ema(macd, 9)
    rs = mansfield(c, bench)
    r = rsi(c)
    bands = {
        'rsi': 50 < r.iloc[-1] < 70,
        'volume': float((np.sign(c.diff()) * v).tail(20).sum()) > 0,
        'macdMomentum': hist.iloc[-1] > hist.iloc[-2],
        'macdTrend': hist.iloc[-1] > 0,
        'relativeStrength': bool(rs is not None and np.isfinite(rs.iloc[-1]) and rs.iloc[-1] > 0),
        'meanAboveEma23': mean_px.iloc[-1] > ema(c, 23).iloc[-1],
        'emaRising': ema(mean_px, 23).iloc[-1] > ema(mean_px, 23).iloc[-2],
        'bullishCandles': float((c > o).tail(15).mean()) > 0.5,
        'closeAboveEma23': c.iloc[-1] > ema(c, 23).iloc[-1],
        'breakout': c.iloc[-1] > h.iloc[-21:-1].max(),
    }
    bands = {k: bool(x) for k, x in bands.items()}
    return {'score': max(1, sum(bands.values())), 'bands': bands}


# ---------------------------------------------------------------- breakout indicator
def weekly(df):
    w = df.resample('W-FRI').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'})
    return w.dropna(subset=['close'])

def stages(w):
    sma = w['close'].rolling(30).mean(); slope = sma / sma.shift(4) - 1
    st = pd.Series(0, w.index)
    flat = slope.abs() <= 0.01
    st[(w['close'] > sma) & (slope > 0.01)] = 2
    st[(w['close'] < sma) & (slope < -0.01)] = 4
    prior = slope.shift(13)
    st[flat & (prior <= 0)] = 1
    st[flat & (prior > 0)] = 3
    return st, sma, slope

def breakouts(df, bench=None, base_weeks=26, max_base_range=0.40, vol_mult=1.5):
    """Weinstein-style: a weekly close above the prior 26-week trading range while the
    30-week average is flat or rising, on 1.5x average volume, with relative strength
    improving.  Returns every historical event (for honest hit-rate stats)."""
    w = weekly(df)
    if len(w) < base_weeks + 32: return []
    st, sma, slope = stages(w)
    rs = None
    if bench is not None:
        bw = bench.resample('W-FRI').last().reindex(w.index).ffill()
        rp = w['close'] / bw; rs = rp / rp.rolling(52).mean() - 1
    hi = w['high'].rolling(base_weeks).max().shift(1); lo = w['low'].rolling(base_weeks).min().shift(1)
    avgv = w['volume'].rolling(10).mean().shift(1)
    events = []; last_i = -99
    for i in range(base_weeks + 30, len(w)):
        if not (w['close'].iloc[i] > hi.iloc[i]): continue
        if hi.iloc[i] / lo.iloc[i] - 1 > max_base_range: continue
        if not slope.iloc[i] >= -0.005: continue
        if avgv.iloc[i] and w['volume'].iloc[i] < vol_mult * avgv.iloc[i]: continue
        if rs is not None and np.isfinite(rs.iloc[i]) and not (rs.iloc[i] > rs.iloc[i - 4]): continue
        if i - last_i < base_weeks // 2: continue                  # one event per base
        last_i = i
        events.append({'week': w.index[i].date().isoformat(), 'i': i, 'baseHigh': float(hi.iloc[i]), 'baseLow': float(lo.iloc[i]),
                       'close': float(w['close'].iloc[i]), 'stop': float(max(lo.iloc[i], hi.iloc[i] * 0.92))})
    return events

def breakout_state(df, bench=None):
    w = weekly(df); ev = breakouts(df, bench)
    st, _, _ = stages(w)
    latest = ev[-1] if ev else None
    fresh = bool(latest and len(w) - 1 - latest['i'] < BREAKOUT_FRESH_WEEKS and df['close'].iloc[-1] > latest['baseHigh'] * 0.97)
    return {'stage': int(st.iloc[-1]) if len(st) else 0, 'fresh': fresh,
            'latest': {k: v for k, v in latest.items() if k != 'i'} if latest else None}, ev, w


# ---------------------------------------------------------------- v3 bull/bear model
V3_FEATURES = ['pctLastClose', 'pctMA7', 'pctMA14', 'macd', 'emaCross']

def v3_frame(df, horizon=30):
    c = df['close']
    macd = ema(c, 12) - ema(c, 26)
    X = pd.DataFrame({'pctLastClose': c.pct_change(), 'pctMA7': c / c.rolling(7).mean() - 1, 'pctMA14': c / c.rolling(14).mean() - 1,
                      'macd': macd / c, 'emaCross': (ema(c, 12) > ema(c, 26)).astype(float)}, index=c.index)
    past = c.rolling(horizon).mean()
    label = (c.shift(-horizon) > past).astype(float)
    label[c.shift(-horizon).isna()] = np.nan                      # unknown future = no label
    return X, label

def _classifier():
    try:
        from sklearn.ensemble import HistGradientBoostingClassifier
        return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_depth=3, min_samples_leaf=200)
    except Exception:
        return None

def v3_model(frames, today=None, sample_every=5, horizon=30):
    """Pooled cross-stock model.  Yearly walk-forward: rows are only trainable once their
    30-day label is known before the test year starts (plus a 10-day embargo)."""
    rows = []
    for sym, df in frames.items():
        X, y = v3_frame(df, horizon)
        d = X.assign(y=y, sym=sym).dropna(subset=V3_FEATURES)
        rows.append(d)
    if not rows: return None, {}
    data = pd.concat(rows); data = data[data.index >= pd.Timestamp(WFO_START, 1, 1)]
    today = today or data.index.max().date()
    oos_hits = []; oos_base = []
    for y in range(FIRST_TEST, today.year + 1):
        cut = pd.Timestamp(y, 1, 1) - pd.Timedelta(days=int(horizon * 1.5) + 10)
        tr = data[(data.index < cut) & data['y'].notna()].iloc[::sample_every]
        te = data[(data.index >= pd.Timestamp(y, 1, 1)) & (data.index < pd.Timestamp(y + 1, 1, 1)) & data['y'].notna()]
        if len(tr) < 2000 or te.empty or tr['y'].nunique() < 2: continue
        m = _classifier()
        if m is None: break
        m.fit(tr[V3_FEATURES], tr['y'])
        oos_hits.append(((m.predict_proba(te[V3_FEATURES])[:, 1] >= 0.5) == (te['y'] == 1)).astype(float))
        oos_base.append(te['y'])
    final = _classifier()
    labelled = data[data['y'].notna()].iloc[::sample_every]
    if final is None or len(labelled) < 2000 or labelled['y'].nunique() < 2: return None, {'status': 'unavailable'}
    final.fit(labelled[V3_FEATURES], labelled['y'])
    latest = {sym: float(final.predict_proba(v3_frame(df, horizon)[0][V3_FEATURES].dropna().tail(1))[0, 1])
              for sym, df in frames.items() if len(v3_frame(df, horizon)[0][V3_FEATURES].dropna())}
    acc = float(np.concatenate(oos_hits).mean()) if oos_hits else None
    base = float(pd.concat(oos_base).mean()) if oos_base else None
    return latest, {'status': 'ok', 'model': type(final).__name__, 'oosAccuracy': acc,
                    'oosAlwaysBullishAccuracy': max(base, 1 - base) if base is not None else None,
                    'oosRows': int(sum(len(h) for h in oos_hits)), 'trainedRows': int(len(labelled)),
                    'note': 'Accuracy only matters if it beats simply always guessing the majority class.'}


# ---------------------------------------------------------------- data
def _frame(rows):
    df = pd.DataFrame(rows)
    if df.empty: return df
    df.index = pd.to_datetime(df['time']); df = df[['open', 'high', 'low', 'close', 'volume']].astype(float)
    return df[~df.index.duplicated(keep='last')].sort_index()

def load_prices(symbol, fetch=True, pause=0.35):
    """10+ years of daily bars, cached on disk and topped up incrementally."""
    import hub_market_data as market, serve_market_site as feeds
    from urllib.parse import quote
    path = OUT / 'prices' / (symbol.replace('^', '_') + '.json')
    cached = json.loads(path.read_text()) if path.exists() else None
    rows = cached['rows'] if cached else []
    fresh_enough = cached and (datetime.now(timezone.utc) - datetime.fromisoformat(cached['fetchedAt'])).total_seconds() < 12 * 3600
    if fetch and not fresh_enough:
        start = int(datetime(WFO_START - 1, 1, 1, tzinfo=timezone.utc).timestamp())
        if rows and (date.today() - date.fromisoformat(rows[-1]['time'])).days < 60:
            start = int(datetime.fromisoformat(rows[-1]['time']).replace(tzinfo=timezone.utc).timestamp()) - 20 * 86400
        url = ('https://query1.finance.yahoo.com/v8/finance/chart/' + quote(symbol, safe='') +
               f'?period1={start}&period2={int(time.time())}&interval=1d&events=split')
        try:
            got = market.parse_chart(json.loads(feeds.read_url(url)), symbol, interval='1d')
            merged = {r['time']: r for r in rows}; merged.update({r['time']: r for r in got['history']})
            rows = [merged[k] for k in sorted(merged)]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({'symbol': symbol, 'currency': got.get('currency'), 'fetchedAt': datetime.now(timezone.utc).isoformat(), 'rows': rows}))
            cached = {'currency': got.get('currency')}
        except Exception as exc:
            if not rows: raise RuntimeError(f'{symbol}: price download failed ({exc})')
        time.sleep(pause)
    return _frame(rows), (cached or {}).get('currency')

def universe(limit=None, symbols=None):
    if symbols: return symbols
    items = json.loads((ROOT / 'config/equity-screen-universe.json').read_text(encoding='utf-8'))['items']
    picks = [i['symbol'] for i in items if i.get('type') == 'Stock']
    t212 = Path.home() / 'Documents/Codex/2026-10-14/i-wa/outputs/aurora/runtime/sources/t212-instruments/latest.json'
    if t212.exists():
        eligible = {k for k, v in json.loads(t212.read_text())['mapping'].items() if v.get('identity_status') == 'verified'}
        picks = [s for s in picks if s in eligible]
    return picks[:limit] if limit else picks


# ---------------------------------------------------------------- run
def analyse(symbol, df, bench=None, today=None):
    if len(df) < 600: return None
    wf = walk_forward(df, today=today)
    if not wf: return None
    sig = signal_state(wf['pos'], wf['line'], df['close'])
    bo, events, w = breakout_state(df, bench)
    fwd = []
    for e in events:                                   # 13-week result after each historical breakout
        j = e['i'] + 13
        if j < len(w):
            r = w['close'].iloc[j] / w['close'].iloc[e['i']] - 1
            b = None
            if bench is not None:
                bw = bench.resample('W-FRI').last().reindex(w.index).ffill()
                b = bw.iloc[j] / bw.iloc[e['i']] - 1
            fwd.append({'week': e['week'], 'ret13w': float(r), 'bench13w': float(b) if b is not None and np.isfinite(b) else None})
    return {'symbol': symbol, 'close': float(df['close'].iloc[-1]), 'lastBar': df.index[-1].date().isoformat(),
            'v0': {**sig, 'params': describe(wf['params']), 'chosenByYear': wf['chosenByYear'], 'outOfSample': wf['oos']},
            'v1': v1_score(df, bench), 'breakout': bo, 'breakoutHistory': fwd}

def summarise(results, v3meta):
    ok = [r for r in results if r]
    oos = [r['v0']['outOfSample'] for r in ok]
    med = lambda xs: float(np.median(xs)) if xs else None
    fwd = [f for r in ok for f in r['breakoutHistory'] if f['bench13w'] is not None]
    return {'stocks': len(ok),
            'v0VsBuyHold': {'medianTrendsAI': med([o['trendsai'] for o in oos]), 'medianBuyHold': med([o['buyHold'] for o in oos]),
                            'shareBeatingBuyHold': float(np.mean([o['trendsai'] > o['buyHold'] for o in oos])) if oos else None,
                            'medianTrendsAIMaxDD': med([o['trendsaiMaxDD'] for o in oos]), 'medianBuyHoldMaxDD': med([o['buyHoldMaxDD'] for o in oos]),
                            'medianTimeInMarket': med([o['timeInMarket'] for o in oos]),
                            'shareBetterSharpe': float(np.mean([o['trendsaiSharpe'] > o['buyHoldSharpe'] for o in oos])) if oos else None},
            'breakoutHistory': {'events': len(fwd), 'beatBenchmark13w': float(np.mean([f['ret13w'] > f['bench13w'] for f in fwd])) if fwd else None,
                                'medianExcess13w': med([f['ret13w'] - f['bench13w'] for f in fwd])},
            'v3': v3meta}

def lists(results, v3):
    ok = [r for r in results if r]
    for r in ok: r['v3'] = {'bullishProbability': v3.get(r['symbol'])} if v3 else None
    p = lambda r: (r.get('v3') or {}).get('bullishProbability') or 0
    return {'breakouts': sorted([r['symbol'] for r in ok if r['breakout']['fresh']], key=lambda s: s),
            'bullish': [r['symbol'] for r in sorted([r for r in ok if r['v0']['in']], key=lambda r: (r['v0']['state'] != 'BULLISH', -p(r)))],
            'bearish': [r['symbol'] for r in sorted([r for r in ok if not r['v0']['in']], key=lambda r: (r['v0']['state'] != 'BEARISH', p(r)))]}

def run(limit=None, symbols=None, fetch=True, log=print):
    syms = universe(limit, symbols)
    benches = {}
    for b in ('SPY', 'ISF.L'):
        try: benches[b] = load_prices(b, fetch)[0]['close']
        except Exception as exc: log(f'benchmark {b} unavailable: {exc}')
    frames, results, errors = {}, [], {}
    for k, s in enumerate(syms, 1):
        try:
            df, cur = load_prices(s, fetch)
            bench = benches.get('ISF.L' if s.endswith('.L') else 'SPY')
            res = analyse(s, df, bench)
            if res: res['currency'] = cur; frames[s] = df; results.append(res)
        except Exception as exc:
            errors[s] = str(exc)[:200]
        if k % 25 == 0: log(f'{k}/{len(syms)} analysed')
    v3, v3meta = v3_model(frames)
    out = {'version': VERSION, 'generatedAt': datetime.now(timezone.utc).isoformat(), 'universe': len(syms),
           'lists': lists(results, v3 or {}), 'summary': summarise(results, v3meta), 'errors': errors,
           'grid': {'fastEMA': FAST, 'emaSets': EMA_SETS, 'atrLengths': ST_ATR, 'atrMultiples': ST_MULT, 'exits': EXITS,
                    'objective': 'Sharpe', 'walkForward': f'anchored from {WFO_START}, yearly re-optimisation, first test year {FIRST_TEST}'},
           'stocks': {r['symbol']: r for r in results},
           'scope': 'Rebuilt from TradeVision\'s public description of TrendsAI; not their code or weights. Research only, past results only, no orders.'}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'latest.json').write_text(json.dumps(out, default=float))
    return out


# ---------------------------------------------------------------- stock picker paper book
PICKER = 'stock-picker'
QUALITY_MIN = 70

WINSTON_MAX_AGE_DAYS = 45

def winston_scores(folder=None):
    """Latest Winston (Felix Prehn's app) GOAT scores saved from the user's own account.
    Returns {} when no snapshot exists or the newest one is too old to trust."""
    folder = folder or RUNTIME / 'winston'
    files = sorted(folder.glob('winston-scores-*.json')) if folder.exists() else []
    if not files: return {}
    d = json.loads(files[-1].read_text())
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(d['retrievedAt'].replace('Z', '+00:00'))).days
    if age > WINSTON_MAX_AGE_DAYS: return {}
    return {r[0]: {'score': r[1], 'source': 'winston', 'asOf': d['retrievedAt'][:10],
                   'pillars': dict(zip(d['columns'][6], r[6]))} for r in d['rows'] if r[1] is not None and r[2]}

_WINSTON = None

def quality(symbol, close, currency, last_bar):
    """Winston's own score when we have a recent snapshot, otherwise our statement rubric."""
    global _WINSTON
    if _WINSTON is None: _WINSTON = winston_scores()
    if symbol in _WINSTON: return _WINSTON[symbol]
    import hub_winston_score as replica          # same rules and thresholds as Winston, Yahoo inputs
    s = replica.score_symbol(symbol)
    return {**s, 'source': 'replica'}

def picker_proposals(out, held, quality_fn=quality):
    """BUY: TrendsAI v0 in AND (fresh v0 buy OR fresh breakout) AND quality >= 70.
    SELL: a held stock whose v0 signal is out.  Stop = SuperTrend line."""
    buys, sells, checked = [], [], {}
    for sym, r in out['stocks'].items():
        v0 = r['v0']
        if sym in held:
            if not v0['in']: sells.append({'symbol': sym, 'reason': f"TrendsAI sell signal {v0['lastSignalDate']}"})
            continue
        fresh = v0['state'] == 'BULLISH' or r['breakout']['fresh']
        if not (v0['in'] and fresh and v0['stop']): continue
        try: q = quality_fn(sym, r['close'], r.get('currency'), r['lastBar'])
        except Exception as exc: q = None; checked[sym] = f'quality unavailable: {exc}'[:120]
        s = (q or {}).get('score')
        src = (q or {}).get('source', 'ours')
        checked[sym] = {'score': s, 'source': src}
        if s is not None and s >= QUALITY_MIN:
            why = 'fresh TrendsAI buy' if v0['state'] == 'BULLISH' else 'fresh stage breakout'
            label = 'Winston score' if src == 'winston' else 'Winston-replica score'
            buys.append({'symbol': sym, 'stop': v0['stop'], 'quality': s, 'qualitySource': src, 'reason': f'{why}; {label} {s}/100'})
    return buys, sells, checked

FELIX_FEED_MAX_AGE_DAYS = 4

def felix_ideas(path=None, today=None):
    """Chart-shape ideas from the Felix scanner (felix-scanner/idea-feed.json). ADVISORY ONLY: they never create or
    change a buy. Returns {} when the feed is missing, unreadable or older than 4 days."""
    try:
        path = Path(path) if path else RUNTIME / 'felix-scanner' / 'idea-feed.json'
        d = json.loads(path.read_text(encoding='utf-8'))
        at = datetime.fromisoformat(d['generatedAt'].replace('Z', '+00:00'))
        if ((today or datetime.now(timezone.utc)) - at).days > FELIX_FEED_MAX_AGE_DAYS: return {}
        return {i['symbol']: {'state': i.get('state'), 'shapeScore': i.get('shapeScore'), 'context': i.get('context'),
                              'invalidation': i.get('invalidation')} for i in d.get('ideas', []) if i.get('symbol')}
    except (OSError, ValueError, KeyError, TypeError):
        return {}

def annotate_with_felix(buys, ideas):
    """Mark buys the chart scanner also likes, and list chart ideas that are NOT picker buys (research only, never queued)."""
    bought = {b['symbol'] for b in buys}
    for b in buys:
        if b['symbol'] in ideas: b['felixChart'] = ideas[b['symbol']]
    return [dict(symbol=k, **v) for k, v in ideas.items() if k not in bought and v.get('state') == 'entry_ready']

def paper_step(out):
    import hub_paper_books as paper
    if not paper.view(PICKER).get('initialized'): paper.initialize(PICKER, 500)
    held = {p['symbol'] for p in paper.view(PICKER).get('positions', [])}
    buys, sells, checked = picker_proposals(out, held)
    day = out['generatedAt'][:10]
    felix_review = annotate_with_felix(buys, felix_ideas())
    for b in buys: paper.queue(PICKER, f'{PICKER}|{day}|{b["symbol"]}|BUY', b['symbol'], 'BUY', b['stop'])
    for s in sells: paper.queue(PICKER, f'{PICKER}|{day}|{s["symbol"]}|SELL', s['symbol'], 'SELL', out['stocks'][s['symbol']]['close'])
    result = {'buys': buys, 'sells': sells, 'felixChartIdeasForReview': felix_review, 'qualityChecked': checked, 'book': paper.step(PICKER)}
    (OUT / 'picker-latest.json').write_text(json.dumps(result, default=str, indent=1))
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description='TrendsAI rebuild (research only).')
    ap.add_argument('--limit', type=int); ap.add_argument('--symbols')
    ap.add_argument('--no-fetch', action='store_true'); ap.add_argument('--paper', action='store_true', help='queue Stock Picker paper proposals')
    a = ap.parse_args(argv)
    out = run(a.limit, a.symbols.split(',') if a.symbols else None, not a.no_fetch)
    s = out['summary']; v = s['v0VsBuyHold']; pct = lambda x: 'n/a' if x is None else f'{x * 100:+.1f}%'
    print(f"\nTrendsAI rebuild: {s['stocks']} stocks, out-of-sample since {FIRST_TEST}")
    print(f"  median return   TrendsAI {pct(v['medianTrendsAI'])}  vs buy & hold {pct(v['medianBuyHold'])}")
    print(f"  median worst drop TrendsAI {pct(v['medianTrendsAIMaxDD'])}  vs buy & hold {pct(v['medianBuyHoldMaxDD'])}")
    print(f"  beat buy & hold on return: {pct(v['shareBeatingBuyHold'])} of stocks;  better Sharpe: {pct(v['shareBetterSharpe'])}")
    b = s['breakoutHistory']; print(f"  past breakouts: {b['events']}, beat benchmark over 13 weeks {pct(b['beatBenchmark13w'])}, median excess {pct(b['medianExcess13w'])}")
    m = s['v3']; print(f"  v3 bull/bear model: OOS accuracy {pct(m.get('oosAccuracy'))} vs always-majority {pct(m.get('oosAlwaysBullishAccuracy'))}")
    L = out['lists']; print(f"\nFresh breakouts: {', '.join(L['breakouts'][:20]) or 'none'}")
    print(f"Bullish (top): {', '.join(L['bullish'][:15])}")
    if out['errors']: print(f"{len(out['errors'])} symbols skipped (see latest.json errors)")
    if a.paper:
        p = paper_step(out)
        print(f"\nStock Picker paper: {len(p['buys'])} buy proposals, {len(p['sells'])} sells")
        for x in p['buys']: print('  BUY ', x['symbol'], '-', x['reason'])
        for x in p['sells']: print('  SELL', x['symbol'], '-', x['reason'])

if __name__ == '__main__':
    sys.exit(main())
