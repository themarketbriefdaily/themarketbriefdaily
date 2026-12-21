"""Caption-only archive. No AI/provider, broker or trading imports."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from contextlib import closing
import argparse,hashlib,json,os,re,sqlite3,time
HUB=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local/share')))/'MarketBriefDaily/InvestmentHub'
# Official channel IDs (verified in the strategy handover). Each creator keeps a separate archive folder.
import creators_config
CREATORS={k:(v['id'],v['folder']) for k,v in creators_config.CREATORS.items()}
CREATOR='felix';CHANNEL,_folder=CREATORS[CREATOR];ROOT=HUB/_folder
PAUSE_SECONDS=4.0  # gentle pacing; faster requests triggered YouTube IP blocks
def configure(creator):
 global CREATOR,CHANNEL,ROOT
 if creator not in CREATORS:raise ValueError('Unknown creator')
 CREATOR=creator;CHANNEL,folder=CREATORS[creator];ROOT=HUB/folder
def now():return datetime.now(timezone.utc).isoformat()
# YouTube blocks the whole IP, not one creator, so one block pauses every creator for a long cooldown (shared marker file).
COOLDOWN=timedelta(hours=6);BLOCK_FILE=HUB/'transcript-block.json'
def blocked_until():
 try:end=datetime.fromisoformat(json.loads(BLOCK_FILE.read_text(encoding='utf-8'))['blockedAt'])+COOLDOWN
 except Exception:return None
 return end if end>datetime.now(timezone.utc) else None
def mark_blocked():
 HUB.mkdir(parents=True,exist_ok=True);BLOCK_FILE.write_text(json.dumps({'blockedAt':now()}),encoding='utf-8')
def connect():
 ROOT.mkdir(parents=True,exist_ok=True);c=sqlite3.connect(ROOT/'catalog.sqlite');c.row_factory=sqlite3.Row
 c.executescript("CREATE TABLE IF NOT EXISTS videos(id TEXT PRIMARY KEY,title TEXT,channel TEXT,published TEXT,discovered TEXT,status TEXT DEFAULT 'pending',attempted TEXT,error TEXT);CREATE TABLE IF NOT EXISTS transcripts(video TEXT,hash TEXT,retrieved TEXT,generated INTEGER,language TEXT,segments TEXT,PRIMARY KEY(video,hash));");return c
def add(c,entry):
 vid=entry.get('id')
 if not isinstance(vid,str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}',vid):return
 owner=entry.get('channel_id')
 if owner and owner!=CHANNEL:raise ValueError('Channel mismatch')
 stamp=entry.get('timestamp');published=datetime.fromtimestamp(stamp,timezone.utc).isoformat() if isinstance(stamp,(int,float)) else None
 c.execute('INSERT OR IGNORE INTO videos(id,title,channel,published,discovered) VALUES(?,?,?,?,?)',[vid,entry.get('title') or vid,CHANNEL,published,now()]);c.commit()
def store(c,vid,segments,generated,language):
 encoded=json.dumps(segments,ensure_ascii=False,sort_keys=True);digest=hashlib.sha256(encoded.encode()).hexdigest();stamp=now()
 c.execute('INSERT OR IGNORE INTO transcripts VALUES(?,?,?,?,?,?)',[vid,digest,stamp,int(generated),language,encoded]);c.execute("UPDATE videos SET status='saved',attempted=?,error=NULL WHERE id=?",[stamp,vid]);c.commit()
 folder=ROOT/'transcripts'/vid;folder.mkdir(parents=True,exist_ok=True)
 record={'videoId':vid,'url':'https://www.youtube.com/watch?v='+vid,'channelId':CHANNEL,'retrievedAt':stamp,'hash':digest,'generated':generated,'language':language,'segments':segments}
 for ext,text in [('json',json.dumps(record,ensure_ascii=False,indent=2)),('txt','\n'.join('['+str(round(s['start'],2))+'s] '+s['text'] for s in segments))]:
  target=folder/(digest+'.'+ext);tmp=target.with_suffix('.tmp');tmp.write_text(text,encoding='utf-8');tmp.replace(target)
def seed(c):
 for p in (ROOT.parent/'copy-research'/CREATOR).glob('*.json'):
  record=json.loads(p.read_text(encoding='utf-8'))
  if record.get('channelId')==CHANNEL and record.get('transcript'):
   add(c,{'id':record['videoId'],'title':record.get('title'),'channel_id':CHANNEL});store(c,record['videoId'],record['transcript'],record.get('transcriptGenerated',True),'en')
def discover(c):
 from yt_dlp import YoutubeDL
 class Quiet:
  def debug(self,*a):pass
  def warning(self,*a):pass
  def error(self,*a):pass
 opts={'extract_flat':'in_playlist','skip_download':True,'quiet':True,'ignoreerrors':True,'lazy_playlist':True,'socket_timeout':20,'retries':1,'extractor_retries':1,'logger':Quiet()}
 results={}
 with YoutubeDL(opts) as ydl:
  for tab in ('videos','streams'):  # shorts carry no stock analysis and would multiply the work
   try:
    data=ydl.extract_info('https://www.youtube.com/channel/'+CHANNEL+'/'+tab,download=False)
    if not data:results[tab]='unavailable';continue
    if data.get('channel_id') not in (None,CHANNEL):raise ValueError('Wrong channel')
    n=0
    for entry in data.get('entries',[]):
     if entry:add(c,entry);n+=1
    results[tab]=n
   except Exception as exc:results[tab]=type(exc).__name__
 return results
def run(limit=20,refresh=False,retry_now=False,since=None,max_saved=None):
 end=blocked_until()
 if end and not retry_now:return {'status':'blocked_cooldown','aiCalls':0,'resumeAfter':end.isoformat()}
 import msvcrt
 ROOT.mkdir(parents=True,exist_ok=True)
 with (ROOT/'run.lock').open('a+b') as lock:
  lock.seek(0);lock.write(b'1');lock.flush();lock.seek(0)
  try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
  except OSError:return {'status':'already_running'}
  report={'startedAt':now(),'aiCalls':0,'downloads':0,'unavailable':0}
  try:
   prior=ROOT/'last-run.json'
   if prior.exists():
    previous=json.loads(prior.read_text(encoding='utf-8'))
    if not retry_now and previous.get('pausedForRateLimit') and datetime.now(timezone.utc)-datetime.fromisoformat(previous['finishedAt'])<timedelta(minutes=10):
     return {'status':'cooldown_after_youtube_block','aiCalls':0,'resumeAfter':(datetime.fromisoformat(previous['finishedAt'])+timedelta(minutes=10)).isoformat()}
   with closing(connect()) as c:
    seed(c);last=ROOT/'discovery.json';due=not last.exists() or time.time()-last.stat().st_mtime>86400
    if refresh or due:
     report['discovery']=discover(c);last.write_text(json.dumps(report['discovery']),encoding='utf-8')
    from youtube_transcript_api import YouTubeTranscriptApi
    api=YouTubeTranscriptApi();cutoff=(datetime.now(timezone.utc)-timedelta(days=7)).isoformat()
    # since: only videos published on/after this date (a video with no known date is kept). Newest first, so a limited run saves recent ones first.
    saved=c.execute("SELECT COUNT(*) FROM videos WHERE status='saved'").fetchone()[0]
    if max_saved is not None:limit=max(0,min(limit,max_saved-saved))  # stop once this creator has enough saved videos
    rows=c.execute("SELECT * FROM videos WHERE (status='pending' OR (status='retry' AND attempted<?) OR (status='retry' AND error IN ('IpBlocked','RequestBlocked','TooManyRequests') AND attempted<?)) AND (? IS NULL OR published IS NULL OR published>=?) ORDER BY CASE WHEN status='pending' THEN 0 ELSE 1 END,published DESC,discovered,id LIMIT ?",[cutoff,(datetime.now(timezone.utc)-timedelta(minutes=10)).isoformat(),since,since,limit]).fetchall()
    for row in rows:
     try:
      tracks=api.list(row['id']);track=next((t for t in tracks if t.language_code.startswith('en') and not t.is_generated),None) or next((t for t in tracks if t.language_code.startswith('en')),None)
      if track is None:track=next(iter(tracks),None)
      if track is None:raise ValueError('No captions')
      fetched=track.fetch();segments=[{'start':float(s.start),'duration':float(s.duration),'text':s.text} for s in fetched]
      if not segments:raise ValueError('Empty captions')
      store(c,row['id'],segments,track.is_generated,track.language_code);report['downloads']+=1
     except Exception as exc:
      name=type(exc).__name__;c.execute("UPDATE videos SET status='retry',attempted=?,error=? WHERE id=?",[now(),name,row['id']]);c.commit();report['unavailable']+=1
      if name in ('RequestBlocked','IpBlocked','TooManyRequests'):report['pausedForRateLimit']=True;mark_blocked();break
     time.sleep(PAUSE_SECONDS)
    report['counts']={r[0]:r[1] for r in c.execute('SELECT status,COUNT(*) FROM videos GROUP BY status')}
   report['finishedAt']=now();tmp=ROOT/'last-run.tmp';tmp.write_text(json.dumps(report,indent=2),encoding='utf-8');tmp.replace(ROOT/'last-run.json');return report
  finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--creator',choices=sorted(CREATORS),default='felix');p.add_argument('--limit',type=int,default=20);p.add_argument('--refresh',action='store_true');p.add_argument('--since',help='YYYY-MM-DD: only videos published on or after this date (needs known dates)');p.add_argument('--max-saved',type=int,default=None,help='stop once this many videos are saved for the creator');a=p.parse_args()
 configure(a.creator);print(json.dumps({'creator':a.creator,**run(max(1,min(a.limit,10000)),a.refresh,since=a.since,max_saved=a.max_saved)}))
