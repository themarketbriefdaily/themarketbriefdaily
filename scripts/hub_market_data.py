"""Bounded, read-only public data for the investment hub. No trading imports."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import quote
from urllib.error import HTTPError
from zoneinfo import ZoneInfo
import json, math, re, threading, time
import serve_market_site as feeds

SYMBOL_RE = re.compile(r'^[A-Z0-9^][A-Z0-9.^=\-]{0,19}$')
CACHE = {}
LOCK = threading.Lock()
FETCH_LOCKS = [threading.Lock() for _ in range(32)]
INTERVALS={'1m':(60,'5d'),'5m':(300,'1mo'),'15m':(900,'1mo'),'30m':(1800,'1mo'),'1h':(3600,'1mo'),'1d':(86400,'2y')}

def validate_symbol(value):
    if not isinstance(value, str) or not SYMBOL_RE.fullmatch(value):
        raise ValueError('Use a valid market symbol, for example LLOY.L or BTC-USD.')
    return value

def parse_chart(payload, symbol, now=None, interval='1d'):
    if interval not in INTERVALS:raise ValueError('Unsupported interval')
    now = time.time() if now is None else now
    result = payload['chart']['result'][0]
    meta = result['meta']; timestamps = result.get('timestamp', [])
    data = result['indicators']['quote'][0]
    try: zone = ZoneInfo(meta.get('exchangeTimezoneName', 'UTC'))
    except (KeyError, ValueError): zone = timezone.utc
    today = datetime.fromtimestamp(now, zone).date()
    end = meta.get('currentTradingPeriod', {}).get('regular', {}).get('end', now + 86400)
    rows, seen, rejected = [], set(), 0
    for i, stamp in enumerate(timestamps):
        try:
            if not feeds.finite(stamp) or stamp > now: raise ValueError()
            date = datetime.fromtimestamp(stamp, zone).date()
            # Current daily crypto candles are unfinished until the following UTC day.
            if interval == '1d' and date == today and (meta.get('instrumentType') == 'CRYPTOCURRENCY' or now < end): continue
            if interval != '1d' and stamp + INTERVALS[interval][0] > now: continue
            values = {k: data[k][i] for k in ('open', 'high', 'low', 'close')}
            if not all(feeds.finite(x) and x > 0 for x in values.values()): raise ValueError()
            if values['high'] < max(values.values()) or values['low'] > min(values.values()): raise ValueError()
            key = date.isoformat() if interval == '1d' else int(stamp)
            if key in seen: rejected += 1; continue
            seen.add(key)
            volume = data.get('volume', [None]*len(timestamps))[i]
            rows.append({'time': key, **values, 'volume': volume if feeds.finite(volume) and volume >= 0 else None})
        except (KeyError, IndexError, TypeError, ValueError, OverflowError): rejected += 1
    price, previous, stamp = meta.get('regularMarketPrice'), meta.get('chartPreviousClose'), meta.get('regularMarketTime')
    # Daily prior close comes from observed completed sessions, not the start of a multi-year range.
    if rows and interval == '1d':
        if datetime.fromtimestamp(stamp or 0, zone).date().isoformat() == rows[-1]['time']:
            previous = rows[-2]['close'] if len(rows) > 1 else None
        else: previous = rows[-1]['close']
    if not feeds.finite(price) or price <= 0 or not feeds.finite(stamp): raise ValueError('Invalid market quote')
    regular = meta.get('currentTradingPeriod', {}).get('regular', {})
    return {'symbol':symbol, 'name':meta.get('longName',meta.get('shortName',symbol)), 'currency':meta.get('currency'),
            'price':price, 'changePercent':(price/previous-1)*100 if feeds.finite(previous) and previous > 0 else None,
            'quoteTime':datetime.fromtimestamp(stamp,timezone.utc).isoformat(),
            'sessionOpen':regular.get('start',math.inf) <= now < regular.get('end',-math.inf),
            'delayMinutes':meta.get('exchangeDataDelayedBy'), 'exchange':meta.get('exchangeName'),
            'history':sorted(rows,key=lambda x:x['time']), 'interval':interval, 'rejectedBars':rejected,
            'source':'Yahoo Finance', 'sourceUrl':'https://finance.yahoo.com/quote/'+quote(symbol,safe='')+'/history/',
            'priceNote':'Latest quote may be delayed. Chart includes completed bars only; historical prices are retrospectively retrieved.'}

def asset(symbol, interval='1d'):
    validate_symbol(symbol)
    if interval not in INTERVALS: raise ValueError('Unsupported interval')
    key=(symbol,interval)
    # A bounded cache and single upstream fetch per key avoid duplicate polling work.
    with FETCH_LOCKS[hash(key)%len(FETCH_LOCKS)]:
        with LOCK: old=CACHE.get(key)
        if old and time.monotonic()-old['_at'] < 60: return {k:v for k,v in old.items() if k!='_at'}
        try:
            period=INTERVALS[interval][1]
            url='https://query1.finance.yahoo.com/v8/finance/chart/'+quote(symbol,safe='')+'?range='+period+'&interval='+interval
            value=parse_chart(json.loads(feeds.read_url(url)),symbol,interval=interval)
            value.update(fetchedAt=feeds.utc(),stale=False)
            with LOCK:
                if len(CACHE)>=128: CACHE.pop(next(iter(CACHE)))
                CACHE[key]={**value,'_at':time.monotonic()}
            return value
        except Exception as exc:
            code=exc.code if isinstance(exc,HTTPError) else None
            reason='Provider rate limit; pause requests' if code==429 else 'Provider access denied' if code in (401,403) else 'Symbol unavailable from provider' if code==404 else 'Market-data refresh failed'
            if old: return {**{k:v for k,v in old.items() if k!='_at'},'stale':True,'error':reason+'; prior retrieval retained','httpStatus':code}
            return {'symbol':symbol,'history':[],'error':reason,'httpStatus':code,'stale':True,'fetchedAt':None}

def basket(symbols):
    if not isinstance(symbols,list) or not 1 <= len(symbols) <= 12: raise ValueError('Choose 1–12 symbols')
    symbols=list(dict.fromkeys(validate_symbol(x) for x in symbols))
    with ThreadPoolExecutor(max_workers=4) as pool: items=list(pool.map(asset,symbols))
    return {'items':items,'source':'Yahoo Finance','fetchedAt':feeds.utc(),'delayNote':'Public quotes; exchange delays vary. Not a real-time execution feed.'}
