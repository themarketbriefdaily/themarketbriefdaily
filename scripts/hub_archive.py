"""Private, versioned evidence archive. No broker or trading-state access.

The PC is the sole writer. A consistent SQLite backup is mirrored over verified
SSH to a private Contabo directory; failure leaves local records pending.
"""
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
import hashlib,json,os,re,shlex,sqlite3,subprocess,tempfile,threading,uuid
from contextlib import contextmanager,closing

RUNTIME=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local/share')))/'MarketBriefDaily'/'InvestmentHub'
LOCK=threading.RLock();WAKE=threading.Event();WORKER=None
SENTIMENTS={'positive','negative','mixed','neutral','unclassified'}
ALIASES={'LLOY.L':['Lloyds','Lloyds Banking Group'],'MSFT':['Microsoft'],'NVDA':['Nvidia'],
 'AAPL':['Apple'],'AMZN':['Amazon'],'GOOGL':['Alphabet','Google'],'META':['Meta Platforms','Facebook'],
 'TSLA':['Tesla'],'BTC-USD':['Bitcoin','BTC'],'ETH-USD':['Ethereum','Ether']}

def now():return datetime.now(timezone.utc).isoformat()
def digest(value):return hashlib.sha256(value.encode()).hexdigest()
@contextmanager
def connect():
 RUNTIME.mkdir(parents=True,exist_ok=True)
 con=sqlite3.connect(RUNTIME/'evidence.sqlite',timeout=15);con.row_factory=sqlite3.Row
 con.executescript('''PRAGMA foreign_keys=ON;
 CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY,url TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS versions(id TEXT PRIMARY KEY,document_id TEXT NOT NULL REFERENCES documents(id),
 title TEXT NOT NULL,kind TEXT NOT NULL,publisher TEXT,published_at TEXT,first_seen_at TEXT NOT NULL,last_seen_at TEXT NOT NULL,
 content_scope TEXT NOT NULL,payload TEXT NOT NULL);
 CREATE INDEX IF NOT EXISTS versions_time ON versions(first_seen_at);
 CREATE TABLE IF NOT EXISTS ticker_tags(version_id TEXT NOT NULL REFERENCES versions(id),ticker TEXT NOT NULL,
 match_method TEXT NOT NULL,PRIMARY KEY(version_id,ticker,match_method));
 CREATE TABLE IF NOT EXISTS sentiment_labels(version_id TEXT NOT NULL REFERENCES versions(id),ticker TEXT NOT NULL,
 sentiment TEXT NOT NULL,method TEXT NOT NULL,run_id TEXT NOT NULL DEFAULT '',stage TEXT NOT NULL DEFAULT '',
 assessed_at TEXT NOT NULL,rationale TEXT,PRIMARY KEY(version_id,ticker,method,run_id,stage));
 CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,ticker TEXT NOT NULL,status TEXT NOT NULL,updated_at TEXT NOT NULL,payload TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS run_versions(hash TEXT PRIMARY KEY,run_id TEXT NOT NULL,observed_at TEXT NOT NULL,payload TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS run_sources(run_id TEXT NOT NULL,source_id TEXT NOT NULL,version_id TEXT NOT NULL REFERENCES versions(id),PRIMARY KEY(run_id,source_id,version_id));
 ''')
 con.execute('INSERT OR IGNORE INTO meta VALUES (?,?)',('origin',str(uuid.uuid4())))
 con.execute('INSERT OR IGNORE INTO meta VALUES (?,?)',('revision','0'));con.commit()
 try:
  with con:yield con
 finally:con.close()

def canonical(url):
 u=urlsplit(url)
 if u.scheme!='https' or not u.hostname or u.username or u.password:raise ValueError('Only public HTTPS source URLs')
 query=[(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in {'gclid','fbclid'}]
 return urlunsplit(('https',u.netloc.lower(),u.path or '/',urlencode(sorted(query)),''))

def headline_sentiment(text):
 # A transparent triage label, never represented as investment sentiment.
 lower=text.casefold()
 positive=bool(re.search(r'\b(beat(?:s)?|upgrade(?:d|s)?|surge(?:s)?|rall(?:y|ies)|record profit|profit growth)\b',lower))
 negative=bool(re.search(r'\b(miss(?:es)?|downgrade(?:d|s)?|slump(?:s)?|plunge(?:s)?|fraud|loss(?:es)?|lawsuit)\b',lower))
 return 'mixed' if positive and negative else 'positive' if positive else 'negative' if negative else 'unclassified'

def matches(title,ticker,company=None):
 terms=list(ALIASES.get(ticker,[]))
 if company:terms.append(re.sub(r'\s+(plc|inc\.?|corporation|ltd\.?)$','',company,flags=re.I))
 # Short ambiguous tickers require an explicit cashtag or exchange-qualified form.
 if len(ticker)>=3:terms.append(ticker)
 terms.extend(['$'+ticker, ticker+':'])
 return any(term and re.search(r'(?<!\w)'+re.escape(term)+r'(?!\w)',title,re.I) for term in terms)

def version(con,source,kind,ticker=None,company=None,related=False):
 url=canonical(source['url']);document=digest(url)
 normalized={k:v for k,v in source.items() if k not in {'id','fetchedAt','retrievedAt'}}
 if kind=='news':normalized={'title':source['title'],'url':url,'publishedAt':source.get('publishedAt') or source.get('date'),'source':source.get('publisher') or source.get('source')}
 payload=json.dumps(normalized,sort_keys=True,ensure_ascii=False,allow_nan=False)
 identity=digest(url+'\n'+payload);stamp=now();title=str(source.get('title',url))[:1500]
 con.execute('INSERT OR IGNORE INTO documents VALUES (?,?)',(document,url))
 scope='headline_only' if kind=='news' else 'analyst_aggregate' if kind=='analyst' else 'creator_transcript_and_research' if kind=='creator' else 'source_snapshot'
 con.execute('INSERT OR IGNORE INTO versions VALUES (?,?,?,?,?,?,?,?,?,?)',(identity,document,title,kind,source.get('publisher') or source.get('source'),source.get('publishedAt') or source.get('date'),stamp,stamp,scope,payload))
 con.execute('UPDATE versions SET last_seen_at=? WHERE id=?',(stamp,identity))
 candidates=set(ALIASES)
 candidates.update(re.findall(r'\$([A-Z][A-Z0-9.-]{0,14})\b',title))
 if ticker:candidates.add(ticker)
 for symbol in candidates:
  direct=matches(title,symbol,company if symbol==ticker else None)
  if not direct and not (related and ticker==symbol):continue
  method='headline_explicit_match' if direct and kind=='news' else 'research_context'
  con.execute('INSERT OR IGNORE INTO ticker_tags VALUES (?,?,?)',(identity,symbol,method))
  if kind=='news':con.execute('INSERT OR IGNORE INTO sentiment_labels VALUES (?,?,?,?,?,?,?,?)',
   (identity,symbol,headline_sentiment(title),'headline_rule_v1','','',stamp,'Keyword triage of headline only; not full-text or verified asset-level sentiment.'))
 return identity

def revision(con):con.execute("UPDATE meta SET value=CAST(value AS INTEGER)+1 WHERE key='revision'")
def ingest_news(items,ticker=None,company=None):
 with LOCK,connect() as con:
  for item in items[:100]:
   try:version(con,item,'news',ticker,company)
   except (ValueError,KeyError):continue
  revision(con)
 WAKE.set()

def record_creator(record):
 if not record.get('transcript'):return
 source={'title':record['title'],'url':record['url'],'publishedAt':record['publishedAt'],
         'publisher':record['creator'],'transcript':record['transcript'],'transcriptHash':record['transcriptHash'],
         'generatedCaptions':record['transcriptGenerated'],'retrievedAt':record['transcriptRetrievedAt'],
         'analysis':record.get('analysis'),'proposals':record.get('proposals'),'coverage':record.get('coverage'),
         'scope':'Private public-caption archive, possibly auto-generated. Creator statements are unverified source claims; proposals have no order authority.'}
 with LOCK,connect() as con:
  identity=version(con,source,'creator')
  for claim in record.get('proposals',[]):con.execute('INSERT OR IGNORE INTO ticker_tags VALUES (?,?,?)',(identity,claim['symbol'],'creator_caption_claim_unverified'))
  revision(con)
 WAKE.set()

def record_job(job):
 # Jobs contain public evidence/analysis only; never copy credentials or broker snapshots.
 if not job.get('evidence'):return
 public={k:job[k] for k in ('id','pipelineVersion','symbol','horizon','createdAt','finishedAt','status','stage','stageLabel','stages','tokens','evidence','error') if k in job}
 raw=json.dumps(public,sort_keys=True,ensure_ascii=False,allow_nan=False);stamp=now();ticker=job['symbol'];bundle=job['evidence']
 with LOCK,connect() as con:
  con.execute('INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?)',(job['id'],ticker,job['status'],stamp,raw))
  con.execute('INSERT OR IGNORE INTO run_versions VALUES (?,?,?,?)',(digest(raw),job['id'],stamp,raw))
  for source in bundle['sources']:
   kind='news' if source.get('id','').startswith('NEWS') else 'analyst' if source.get('id')=='ANALYSTS' else 'evidence'
   try:vid=version(con,source,kind,ticker,bundle.get('companyName'),related=kind!='news')
   except (ValueError,KeyError):continue
   con.execute('INSERT OR IGNORE INTO run_sources VALUES (?,?,?)',(job['id'],source['id'],vid))
   for stage in job.get('stages',[]):
    for label in stage.get('result',{}).get('evidence_labels',[]):
     if label['source_id']!=source['id']:continue
     con.execute('INSERT OR REPLACE INTO sentiment_labels VALUES (?,?,?,?,?,?,?,?)',
      (vid,ticker,label['sentiment'],'glm_source_assessment',job['id'],stage['role'],stamp,label['rationale']))
     if label['relevance']=='company':con.execute('INSERT OR IGNORE INTO ticker_tags VALUES (?,?,?)',(vid,ticker,'glm_company_relevance'))
  revision(con)
 WAKE.set()

def browse(ticker=None,sentiment=None,after=None,before=None):
 from hub_market_data import validate_symbol
 if ticker:validate_symbol(ticker)
 if sentiment and sentiment not in SENTIMENTS:raise ValueError('Invalid sentiment')
 for value in (after,before):
  if value:datetime.fromisoformat(value.replace('Z','+00:00'))
 clauses=[];args=[]
 if ticker:clauses.append('EXISTS (SELECT 1 FROM ticker_tags t WHERE t.version_id=v.id AND t.ticker=?)');args.append(ticker)
 if sentiment:clauses.append('EXISTS (SELECT 1 FROM sentiment_labels s WHERE s.version_id=v.id AND s.sentiment=?'+(' AND s.ticker=?' if ticker else '')+')');args.append(sentiment);args.extend([ticker] if ticker else [])
 if after:clauses.append('v.first_seen_at>=?');args.append(datetime.fromisoformat(after.replace('Z','+00:00')).astimezone(timezone.utc).isoformat())
 if before:clauses.append('v.first_seen_at<=?');args.append(datetime.fromisoformat(before.replace('Z','+00:00')).astimezone(timezone.utc).isoformat())
 with LOCK,connect() as con:
  rows=con.execute('SELECT v.*,d.url FROM versions v JOIN documents d ON d.id=v.document_id'+(' WHERE '+' AND '.join(clauses) if clauses else '')+' ORDER BY v.first_seen_at DESC LIMIT 100',args).fetchall()
  items=[]
  for row in rows:
   item={k:row[k] for k in ('id','title','kind','publisher','published_at','first_seen_at','last_seen_at','content_scope','url')}
   item['tickers']=[dict(r) for r in con.execute('SELECT ticker,match_method FROM ticker_tags WHERE version_id=?',(row['id'],))]
   item['sentiments']=[dict(r) for r in con.execute('SELECT ticker,sentiment,method,stage,assessed_at,rationale FROM sentiment_labels WHERE version_id=?',(row['id'],))]
   items.append(item)
  counts={t:con.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('documents','versions','runs','run_versions')}
 return {'items':items,'counts':counts,'sync':sync_status(),'scope':'Private research archive. News is headline/link metadata, not full article text. Time filters use first retrieval, not historical trade-time availability.'}

def sync_status():
 path=RUNTIME/'archive-sync-status.json'
 if path.exists():
  status=json.loads(path.read_text())
  with LOCK,connect() as con:current=int(con.execute("SELECT value FROM meta WHERE key='revision'").fetchone()[0])
  if status.get('status')=='synced' and status.get('revision',-1)<current:status['status']='pending_upload'
  return status
 return {'status':'not_configured','destination':'Contabo private archive'}
def set_status(value):
 with LOCK:
  path=RUNTIME/'archive-sync-status.json';tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value),encoding='utf-8');tmp.replace(path)

def sync_once():
 cfgpath=RUNTIME/'archive-sync.json'
 if not cfgpath.exists():return
 cfg=json.loads(cfgpath.read_text());key=Path(cfg['sshKey'])
 # Fixed destination: no public website, production directories or arbitrary shell input.
 host='aurora@169.58.145.78';directory='/home/aurora/.local/share/marketbrief-hub-archive'
 options=['-i',str(key),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=12']
 if not cfg.get('enabled'):return
 with LOCK,connect() as con:
  current_revision=int(con.execute("SELECT value FROM meta WHERE key='revision'").fetchone()[0])
 prior=sync_status()
 if prior.get('status')=='synced' and prior.get('revision')==current_revision:return
 def run(args):return subprocess.run(args,check=True,capture_output=True,text=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).stdout
 with tempfile.TemporaryDirectory(prefix='mbd-evidence-') as tmp:
  snapshot=Path(tmp)/'evidence.sqlite'
  with LOCK,connect() as source,closing(sqlite3.connect(snapshot)) as target:source.backup(target)
  checksum=hashlib.sha256(snapshot.read_bytes()).hexdigest();part='incoming-'+uuid.uuid4().hex+'.sqlite'
  run(['ssh',*options,host,'umask 077; mkdir -p '+directory+'; chmod 700 '+directory])
  run(['scp',*options,str(snapshot),host+':'+directory+'/'+part])
  code="""import sqlite3,hashlib,os,json,sys
from pathlib import Path
p=Path(sys.argv[1]);dest=p.parent/'evidence.sqlite'
assert hashlib.sha256(p.read_bytes()).hexdigest()==sys.argv[2], 'Hash mismatch'
with sqlite3.connect(p) as c:
 assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 m=dict(c.execute('SELECT key,value FROM meta'));counts={t:c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('documents','versions','runs','run_versions')}
if dest.exists():
 with sqlite3.connect('file:'+str(dest)+'?mode=ro',uri=True) as c:old=dict(c.execute('SELECT key,value FROM meta'))
 assert m['origin']==old['origin'] and int(m['revision'])>=int(old['revision']), 'Archive conflict'
os.chmod(p,0o600);os.replace(p,dest)
print(json.dumps({'revision':int(m['revision']),'sha256':sys.argv[2],'counts':counts}))
"""
  response=json.loads(run(['ssh',*options,host,'python3 -c '+shlex.quote(code)+' '+shlex.quote(directory+'/'+part)+' '+checksum]))
  set_status({'status':'synced','destination':'Contabo private archive','lastSyncedAt':now(),**response})

def worker():
 while True:
  WAKE.wait(60);WAKE.clear()
  try:sync_once()
  except Exception:
   old=sync_status();set_status({**old,'status':'pending_retry','lastAttemptAt':now(),'error':'SSH transfer or archive verification failed; local records retained.'})

def boot():
 global WORKER
 with LOCK:
  if WORKER and WORKER.is_alive():return
  WORKER=threading.Thread(target=worker,name='hub-evidence-mirror',daemon=True);WORKER.start()
 WAKE.set()
