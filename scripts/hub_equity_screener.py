"""Isolated multi-security research screen. No broker, GLM or execution imports."""
import hashlib, json, threading
from datetime import datetime,timezone
from pathlib import Path
import hub_felix_scanner as scanner

ROOT=scanner.ROOT/'screen'; RUN_LOCK=threading.Lock(); IO_LOCK=threading.RLock(); CANCEL=threading.Event()
CONFIG=Path(__file__).resolve().parents[1]/'config'/'equity-screen-universe.json'

from hub_pattern_score import pattern_score

def row(scan):
    f=scan['features'];bars=scan['chart'];previous=bars[-2]['close'] if len(bars)>1 else None
    assessment=None;fp=scanner.ROOT/'financials'/(scan['id']+'.json')
    if fp.exists():
        try:assessment=json.loads(fp.read_text(encoding='utf-8')).get('assessment')
        except (OSError,ValueError):pass
    data_status=scan.get('dataStatus','saved_snapshot')
    return {'symbol':scan['symbol'],'name':scan['name'],'id':scan['id'],'price':scan['close'],'currency':scan.get('currency'),
        'changePercent':100*(scan['close']/previous-1) if previous else None,'lastBar':scan['lastBar'],
        'retrievedAt':scan['retrievedAt'],'quoteTime':scan.get('quoteTime'),'checkedAt':scan.get('freshnessCheckedAt',scan['retrievedAt']),
        'dataStatus':data_status,'eligibleForRanking':data_status=='retrieved',
        'pattern':pattern_score(scan),'matches':scan['matches'],'relativeVolume':f['relativeVolume'],
        'distance200':f['distance200'],'baseWidth':f['rangeWidth'],'breakout':scan['breakout'],
        'businessScore':assessment.get('score') if assessment else None,
        'businessCoverage':assessment.get('coveragePercent') if assessment else None,
        'error':scan.get('refreshError'),'httpStatus':scan.get('httpStatus'),'sourceUrl':scan['sourceUrl']}

def records():
    p=ROOT/'rows.json'
    with IO_LOCK:
        try:return json.loads(p.read_text(encoding='utf-8'))
        except FileNotFoundError:return {}

def save_job(job):
    with IO_LOCK:scanner.save(ROOT/'latest.json',job)

def catalog():
    data=json.loads(CONFIG.read_text(encoding='utf-8'))
    return {**data,'scope':'Curated US/UK names and ETFs plus a public constituents snapshot. Not certified live membership or a survivorship-free backtest universe. Global symbol search is also available.'}

def register(scan):
    data=row(scan)
    with IO_LOCK:
        saved=records();saved[data['symbol']]=data;scanner.save(ROOT/'rows.json',saved)
    return data

def financial_update(scan,bundle):
    with IO_LOCK:
        saved=records();old=saved.get(scan['symbol'])
        if old and old.get('id')==scan['id']:
            old['businessScore']=bundle['assessment']['score'];old['businessCoverage']=bundle['assessment']['coveragePercent']
            scanner.save(ROOT/'rows.json',saved)

def status():
    p=ROOT/'latest.json'
    with IO_LOCK:
        try:job=json.loads(p.read_text(encoding='utf-8'))
        except FileNotFoundError:job={'status':'running' if RUN_LOCK.locked() else 'idle'}
    if job.get('status')=='running' and not RUN_LOCK.locked():job={**job,'status':'interrupted','note':'Worker is no longer running; saved results retained. No automatic restart or paid calls.'}
    rows=list(records().values())
    for r in rows:
        if r.get('id'):
            try:
                derived=scanner.read(r['id']);h=derived['historyPatterns'];e=derived['entryResearch']
                r.update(historyMatches=list(dict.fromkeys(p['type'] for p in h['formations'])),historyCount=len(h['formations']),entryResearch=e,historyBars=h['barsSearched'],selectedFormation=h['selected'])
            except (OSError,ValueError,KeyError):r['entryResearch']={'state':'unavailable','reasons':['Full-history analysis unavailable']}
    for r in rows:
        try:
            stamp=datetime.fromisoformat((r.get('quoteTime') or r.get('lastBar') or '').replace('Z','+00:00'))
            if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=timezone.utc)
            if r.get('eligibleForRanking') and (datetime.now(timezone.utc)-stamp).total_seconds()>4*86400:
                r.update(dataStatus='quote_old',eligibleForRanking=False)
        except (ValueError,TypeError):r['eligibleForRanking']=False
    for r in rows:
        if not r.get('eligibleForRanking') and r.get('entryResearch',{}).get('state') in ('entry_ready','watchlist'):
            r['entryResearch']={**r['entryResearch'],'state':'blocked','reasons':['Source stale or unavailable']}
    return {'job':job,'rows':rows,'authority':'research_only','paidCalls':0}

def start(symbols):
    if not isinstance(symbols,list) or not 1<=len(symbols)<=1000:raise ValueError('Choose 1–1000 symbols per batch')
    symbols=list(dict.fromkeys(scanner.market.validate_symbol(s) for s in symbols))
    if not RUN_LOCK.acquire(blocking=False):raise ValueError('A screen is already running; wait or cancel it')
    CANCEL.clear()
    job={'status':'running','startedAt':scanner.now(),'total':len(symbols),'completed':0,'failed':0,'processed':0,'symbols':symbols,'paidCalls':0}
    try:
        save_job(job)
        threading.Thread(target=run,args=(job,),daemon=True).start()
    except Exception:RUN_LOCK.release();raise
    return job

def run(job):
    failures=0
    try:
        for symbol in job['symbols']:
            if CANCEL.is_set():job['status']='cancelled';break
            job['currentSymbol']=symbol;save_job(job)
            try:
                scan=scanner.scan(symbol);data=register(scan)
                if data['dataStatus']=='retrieved' and data.get('breakout') is True:
                    # Breakouts get a business score automatically (free statements, no paid/AI calls).
                    # Best-effort: a missing statement never fails the chart screen.
                    try:financial_update(scan,scanner.financial_filters(scan['id']));job['businessScored']=job.get('businessScored',0)+1
                    except Exception:job['businessScoreFailed']=job.get('businessScoreFailed',0)+1
                if data['dataStatus']=='retrieved':job['completed']+=1;failures=0
                else:job['failed']+=1;failures+=1
                if data.get('httpStatus') in (401,403,429):job['status']='paused_provider';job['note']='Provider denied or rate-limited the request. No bypass or automatic retry.'
            except Exception as exc:
                job['failed']+=1;failures+=1
                with IO_LOCK:
                    saved=records();old=saved.get(symbol,{})
                    saved[symbol]={**old,'symbol':symbol,'name':old.get('name',symbol),'dataStatus':'refresh_failed' if old else 'unavailable','eligibleForRanking':False,'error':str(exc)[:450],'checkedAt':scanner.now()}
                    scanner.save(ROOT/'rows.json',saved)
                if any(x in str(exc).lower() for x in ('rate limit','access denied')):job['status']='paused_provider';job['note']='Provider restriction; no automatic retries.'
            job['processed']+=1;save_job(job)
            if job['status']!='running':break
            if failures>=3:job['status']='paused_provider';job['note']='Three consecutive retrieval failures; saved results retained. Retry only when provider availability improves.';break
            CANCEL.wait(.4)
        if job['status']=='running':
            job['status']='complete'
            try:job['paper']=paper_daily()
            except Exception as exc:job['paper']={'status':'paper_update_failed','failureType':type(exc).__name__}
    except Exception:job['status']='error';job['note']='Screen stopped. Existing results retained.'
    finally:
        job['finishedAt']=scanner.now()
        try:save_job(job)
        finally:RUN_LOCK.release()

def cancel():
    CANCEL.set();return {'status':'cancellation_requested','note':'Stops between requests; an in-flight read may take up to its timeout.'}

PAPER_BOOK='felix-scanner'
def paper_daily(rows=None):
    """Forward paper test of the scanner's own rules. Virtual GBP only; no broker, AI or paid calls.
    Entry: ENTRY READY (fresh close above resistance, 1.5x volume, above MA200, not extended), stop at the
    formation support. Exit: protective stop (handled by the paper book) or a completed close below MA200.
    Orders fill only at a later hourly bar with the book's usual risk gates."""
    return {'status':'retired','note':'The Felix scanner paper book was replaced by Gotobi USD/JPY on 20 Nov 2026. The scanner still produces research ideas.'}
    import hub_paper_books as paper
    book=paper.view(PAPER_BOOK)
    if not book.get('initialized'):return {'status':'paper_book_not_initialized'}
    rows=rows if rows is not None else status()['rows']
    held={p['symbol'] for p in book.get('positions',[])};queued=sells=0
    for r in rows:
        e=r.get('entryResearch') or {}
        if r.get('eligibleForRanking') and e.get('state')=='entry_ready' and r['symbol'] not in held:
            stop=e.get('invalidation')
            if isinstance(stop,(int,float)) and stop>0:
                pid=hashlib.sha256((PAPER_BOOK+'|'+r['symbol']+'|BUY|'+str(r.get('lastBar'))).encode()).hexdigest()
                paper.queue(PAPER_BOOK,pid,r['symbol'],'BUY',stop);queued+=1
        if r['symbol'] in held and r.get('eligibleForRanking') and isinstance(r.get('distance200'),(int,float)) and r['distance200']<0:
            stop=next(p['stop'] for p in book['positions'] if p['symbol']==r['symbol'])
            pid=hashlib.sha256((PAPER_BOOK+'|'+r['symbol']+'|SELL|'+str(r.get('lastBar'))).encode()).hexdigest()
            paper.queue(PAPER_BOOK,pid,r['symbol'],'SELL',stop);sells+=1
    paper.step(PAPER_BOOK)
    return {'status':'updated','queuedBuys':queued,'queuedSells':sells}
