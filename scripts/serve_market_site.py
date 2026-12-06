"""Read-only website preview + cached public market endpoints. No trading imports or writes."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit,quote,unquote
from urllib.request import Request,urlopen
from email.utils import parsedate_to_datetime
import argparse,json,math,threading,time,xml.etree.ElementTree as ET
from html import unescape
import re
ROOT=Path(__file__).resolve().parents[1]
SYMBOLS=[('^GSPC','S&P 500'),('^NDX','NASDAQ 100'),('^FTSE','FTSE 100'),('^GDAXI','DAX'),('AAPL','APPLE'),('MSFT','MICROSOFT'),('NVDA','NVIDIA'),('AMZN','AMAZON'),('GOOGL','ALPHABET'),('META','META'),('TSLA','TESLA'),('BRK-B','BERKSHIRE')]
NEWS_FEEDS=[
 {'name':'CNBC Finance','url':'https://www.cnbc.com/id/10000664/device/rss/rss.html','site':'https://www.cnbc.com/finance/','hosts':['cnbc.com']},
 {'name':'MarketWatch','url':'https://feeds.content.dowjones.io/public/rss/mw_topstories','site':'https://www.marketwatch.com/','hosts':['marketwatch.com']},
 {'name':'Investing.com','url':'https://www.investing.com/rss/news_25.rss','site':'https://www.investing.com/news/stock-market-news','hosts':['investing.com']},
]
CACHE={};LOCKS={'quotes':threading.Lock(),'news':threading.Lock()}
def utc():return datetime.now(timezone.utc).isoformat()
def read_url(url):
 with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; MarketBriefDaily/1.0)','Accept':'application/json, application/rss+xml, application/xml'}),timeout=9) as response:return response.read()
def finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def quote_item(pair):
 symbol,label=pair
 try:
  payload=json.loads(read_url('https://query1.finance.yahoo.com/v8/finance/chart/'+quote(symbol,safe='')+'?range=1d&interval=1m'))
  meta=payload['chart']['result'][0]['meta'];price=meta.get('regularMarketPrice');previous=meta.get('previousClose',meta.get('chartPreviousClose'));stamp=meta.get('regularMarketTime')
  if not finite(price) or price<=0 or not finite(stamp) or stamp<=0:raise ValueError('Invalid quote')
  period=meta.get('currentTradingPeriod',{}).get('regular',{});now=time.time()
  session='regular session' if period.get('start',0)<=now<=period.get('end',0) else 'outside regular session'
  return {'symbol':symbol,'label':label,'price':price,'changePercent':(price/previous-1)*100 if finite(previous) and previous>0 else None,'quoteTime':datetime.fromtimestamp(stamp,timezone.utc).isoformat(),'currency':meta.get('currency'),'exchange':meta.get('exchangeName'),'delayMinutes':meta.get('exchangeDataDelayedBy'),'session':session,'url':'https://finance.yahoo.com/quote/'+quote(symbol,safe='')+'/'}
 except Exception:return {'symbol':symbol,'label':label,'error':'Quote unavailable'}
def fetch_quotes():
 with ThreadPoolExecutor(max_workers=4) as pool:items=list(pool.map(quote_item,SYMBOLS))
 if not any('price' in item for item in items):raise RuntimeError('Quote provider unavailable')
 return {'source':'Yahoo Finance','sourceUrl':'https://finance.yahoo.com/','delayNote':'Exchange delays vary; this public endpoint does not specify every instrument’s delay.','items':items}
def parse_news(raw,source=None):
 source=source or {'name':'BBC News','hosts':['bbc.com','bbc.co.uk']}
 tree=ET.fromstring(raw);items=[];seen=set()
 for node in tree.findall('./channel/item'):
  title=' '.join(re.sub('<[^>]+>','',unescape(node.findtext('title') or '')).split());link=(node.findtext('link') or '').strip();u=urlsplit(link)
  if not title or u.scheme!='https' or u.username or u.password or not any((u.hostname or '').lower()==host or (u.hostname or '').lower().endswith('.'+host) for host in source['hosts']) or title.lower() in seen:continue
  try:
   stamp=parsedate_to_datetime(node.findtext('pubDate'))
   if stamp.tzinfo is None or stamp.timestamp()>time.time()+300:continue
   published=stamp.astimezone(timezone.utc).isoformat()
  except (TypeError,ValueError,OverflowError):continue
  seen.add(title.lower());items.append({'title':title,'url':link,'publishedAt':published,'source':source['name']})
 return sorted(items,key=lambda item:item['publishedAt'],reverse=True)[:18]

def news_source(source):
 try:
  items=parse_news(read_url(source['url']),source)
  if not items:raise ValueError('No valid headlines')
  return {'name':source['name'],'url':source['site'],'feedUrl':source['url'],'available':True,'fetchedAt':utc(),'newestPublishedAt':items[0]['publishedAt'],'items':items[:8]}
 except Exception:return {'name':source['name'],'url':source['site'],'available':False,'fetchedAt':None,'items':[],'error':'Feed temporarily unavailable'}

def fetch_news():
 with ThreadPoolExecutor(max_workers=len(NEWS_FEEDS)) as pool:feeds=list(pool.map(news_source,NEWS_FEEDS))
 items=[];seen=set()
 # Round-robin first, so a single prolific publisher cannot crowd out the others.
 for index in range(8):
  for feed in feeds:
   if len(feed['items'])<=index:continue
   item=feed['items'][index];identity=item['title'].casefold()
   if identity not in seen:seen.add(identity);items.append(item)
 if not items:raise RuntimeError('News provider unavailable')
 return {'source':'Financial news','sources':[{k:v for k,v in feed.items() if k!='items'} for feed in feeds],'partial':any(not feed['available'] for feed in feeds),'items':items}
def cached(kind):
 ttl=60 if kind=='quotes' else 180
 with LOCKS[kind]:
  old=CACHE.get(kind)
  if old and time.monotonic()-old['_at']<ttl:return {k:v for k,v in old.items() if k!='_at'}
  try:result=(fetch_quotes if kind=='quotes' else fetch_news)();result.update(fetchedAt=utc(),stale=False);CACHE[kind]={**result,'_at':time.monotonic()};return result
  except Exception:
   if old:return {**{k:v for k,v in old.items() if k!='_at'},'stale':True,'error':'Refresh failed; showing last successful retrieval'}
   return {'source':'Yahoo Finance' if kind=='quotes' else 'Financial news','items':[],'fetchedAt':None,'stale':True,'error':'Provider temporarily unavailable'}
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT),**kwargs)
 def end_headers(self):
  origin=self.headers.get('Origin','')
  if origin in {'http://127.0.0.1:4398','http://localhost:4398'}:self.send_header('Access-Control-Allow-Origin',origin);self.send_header('Vary','Origin')
  super().end_headers()
 def do_GET(self):
  path=unquote(urlsplit(self.path).path)
  if path in {'/api/market/quotes','/api/market/news'}:
   result=cached(path.rsplit('/',1)[1]);raw=json.dumps(result,allow_nan=False).encode();self.send_response(200 if result['items'] else 503);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw);return
  parts=Path(path.lstrip('/')).parts
  if any(part.startswith('.') or part=='..' for part in parts) or (len(parts)>1 and parts[0] not in {'assets','aurora','data','quant','posts','courses','funds','tools','research-downloads','hub-strategies'}):self.send_error(404);return
  if parts and len(parts)==1 and not (parts[0] in {'assets','aurora','data','quant','posts','courses','funds','tools','research-downloads','hub-strategies'} or parts[0].endswith(('.html','.svg','.ico','.xml','.txt'))):self.send_error(404);return
  super().do_GET()
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=4399);args=parser.parse_args()
 print(f'Market Brief preview: http://127.0.0.1:{args.port}/',flush=True)
 ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
