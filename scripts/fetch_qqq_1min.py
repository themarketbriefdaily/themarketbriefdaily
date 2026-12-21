"""Read-only: one-minute raw SIP bars for one symbol (default QQQ), saved as SYMBOL-YEAR.json.gz.

Credentials arrive over stdin as {"key": "...", "secret": "..."} exactly like fetch_alpaca.py. Nothing is
logged or saved except market data. Only the historical data host is called. Re-running skips finished years.

  <your credential feeder> | python fetch_qqq_1min.py --out DIR [--symbol QQQ] [--first-year 2016]
"""
import argparse, gzip, json, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HOST = 'https://data.alpaca.markets/v2/stocks/bars'


def request(params, creds):
    url = HOST + '?' + urlencode(params)
    for attempt in range(4):
        try:
            req = Request(url, headers={'APCA-API-KEY-ID': creds['key'], 'APCA-API-SECRET-KEY': creds['secret']})
            with urlopen(req, timeout=60) as r:
                return json.load(r)
        except HTTPError as exc:
            if exc.code == 429 and attempt < 3:
                time.sleep(5); continue
            raise RuntimeError('Alpaca historical data HTTP ' + str(exc.code)) from None


def fetch_year(symbol, year, end, creds, req=request, sleep=0.36):
    start = f'{year}-01-01T00:00:00Z'
    stop = f'{year}-12-31T23:59:59Z' if end.year > year else end.strftime('%Y-%m-%dT%H:%M:%SZ')
    page = None; rows = []
    while True:
        params = dict(symbols=symbol, timeframe='1Min', start=start, end=stop, feed='sip', adjustment='raw', limit=10000)
        if page:
            params['page_token'] = page
        r = req(params, creds)
        rows.extend((r.get('bars') or {}).get(symbol, []))
        page = r.get('next_page_token')
        if not page:
            return rows
        time.sleep(sleep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--symbol', default='QQQ')
    ap.add_argument('--first-year', type=int, default=2016)
    a = ap.parse_args()
    creds = json.load(sys.stdin)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    # the free plan serves SIP with a 15 minute delay: stop 30 minutes short of now
    end = datetime.now(timezone.utc) - timedelta(minutes=30)
    for year in range(a.first_year, end.year + 1):
        f = out / f'{a.symbol}-{year}.json.gz'
        if f.exists() and year < end.year:
            print('cached', f.name, flush=True); continue
        rows = fetch_year(a.symbol, year, end, creds)
        if not rows:
            print('NO DATA for', year, flush=True); continue
        tmp = f.with_suffix('.partial')
        with gzip.open(tmp, 'wt', encoding='utf-8') as o:
            json.dump(rows, o, separators=(',', ':'))
        tmp.replace(f)
        print('saved', f.name, len(rows), 'bars', flush=True)
        time.sleep(0.36)


if __name__ == '__main__':
    main()
