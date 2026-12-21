"""Private, read-only broker views; deliberately no order endpoint or write method."""
from pathlib import Path
import base64, json, os, subprocess, sys, threading, time, urllib.request, urllib.error
from hub_research import RUNTIME, PROVIDER_DIR
from serve_market_site import utc
from hub_credentials import load as protected_credentials

CACHE=None
LOCK=threading.Lock()
ALLOWED={'/equity/positions','/equity/account/summary'}

def settings():
    values=protected_credentials()
    path=Path(os.environ.get('HUB_BROKER_ENV_FILE',str(RUNTIME/'brokers.env')))
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if '=' in line and not line.lstrip().startswith('#'):
                k,v=line.split('=',1);values[k.strip()]=v.strip().strip('"').strip("'")
    names=['TRADING212_API_KEY','TRADING212_API_SECRET','TRADING212_ACCOUNT_LABEL','TRADING212_ENV','T212_ISA_API_KEY','T212_ISA_API_SECRET','T212_INVEST_API_KEY','T212_INVEST_API_SECRET','HUB_MT5_PYTHON']
    return {k:os.environ.get(k,values.get(k,'')) for k in names}

def t212_get(path,key,secret,environment='live'):
    if path not in ALLOWED:raise ValueError('Only account and position reads are allowed')
    if environment not in ('live','demo'):raise ValueError('Unsupported Trading212 environment')
    auth='Basic '+base64.b64encode((key+':'+secret).encode()).decode() if secret else key
    req=urllib.request.Request('https://'+environment+'.trading212.com/api/v0'+path,headers={'Authorization':auth,'Accept':'application/json'},method='GET')
    with urllib.request.urlopen(req,timeout=15) as response:return json.load(response)

def t212_snapshot(label,key,secret,environment):
    try:
        summary=t212_get('/equity/account/summary',key,secret,environment)
        positions=t212_get('/equity/positions',key,secret,environment)
        if not isinstance(summary,dict) or not isinstance(positions,list):raise ValueError()
        rows=[]
        for p in positions:
            instrument=p.get('instrument',{});wallet=p.get('walletImpact',{})
            rows.append({'symbol':instrument.get('ticker','Unknown'),'name':instrument.get('name'),
                         'quantity':p.get('quantity'),'quantityUnit':'shares','side':'long',
                         'averagePrice':p.get('averagePricePaid'),'currentPrice':p.get('currentPrice'),
                         'priceCurrency':instrument.get('currency'),'currency':wallet.get('currency',summary.get('currency')),
                         'marketValue':wallet.get('currentValue'),'totalCost':wallet.get('totalCost'),'unrealizedPnl':wallet.get('unrealizedProfitLoss')})
        return {'broker':'Trading212','accountLabel':label,'connected':True,'demo':environment=='demo','currency':summary.get('currency'),
                'equity':summary.get('totalValue'),'investedCost':summary.get('investments',{}).get('totalCost'),'cashAvailable':summary.get('cash',{}).get('availableToTrade'),
                'unrealizedPnl':summary.get('investments',{}).get('unrealizedProfitLoss'),'positions':rows,'asOf':utc(),
                'note':'Broker-native symbols retained. Wallet values use the account currency. No instrument mapping is guessed.'}
    except urllib.error.HTTPError as exc:return {'broker':'Trading212','accountLabel':label,'connected':False,'reason':'Trading212 read failed: HTTP '+str(exc.code)}
    except Exception:return {'broker':'Trading212','accountLabel':label,'connected':False,'reason':'Trading212 snapshot unavailable'}

def mt5_snapshot(cfg):
    python=cfg.get('HUB_MT5_PYTHON') or str(PROVIDER_DIR.parents[1]/'.venv-phase1/Scripts/python.exe')
    if not Path(python).is_file():python=sys.executable
    try:
        result=subprocess.run([python,str(Path(__file__).with_name('hub_mt5_worker.py'))],capture_output=True,text=True,timeout=18,
                              creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        if result.returncode:raise ValueError()
        return json.loads(result.stdout)
    except Exception:return {'broker':'MT5','connected':False,'reason':'MT5 bridge unavailable or timed out. No terminal restart was attempted.'}

def status():
    cfg=settings();labels=[]
    if cfg['T212_ISA_API_KEY']:labels.append('Trading212 ISA')
    if cfg['T212_INVEST_API_KEY']:labels.append('Trading212 Invest')
    if cfg['TRADING212_API_KEY']:labels.append(cfg['TRADING212_ACCOUNT_LABEL'] or 'Trading212')
    return {'configuredTrading212Accounts':labels,'mt5':'Attach to an already running Windows terminal on explicit refresh',
            'authority':'read_only','automaticRefresh':False,'holdingsSentToLLM':False}

def snapshot():
    global CACHE
    with LOCK:
        if CACHE and time.monotonic()-CACHE['_at']<60:return {k:v for k,v in CACHE.items() if k!='_at'}
        cfg=settings();accounts=[];environment=cfg['TRADING212_ENV'] or 'live'
        for prefix,label in [('T212_ISA','Trading212 ISA'),('T212_INVEST','Trading212 Invest'),('TRADING212',cfg['TRADING212_ACCOUNT_LABEL'] or 'Trading212')]:
            if cfg[prefix+'_API_KEY']:accounts.append(t212_snapshot(label,cfg[prefix+'_API_KEY'],cfg[prefix+'_API_SECRET'],environment))
        if not accounts:accounts.append({'broker':'Trading212','connected':False,'reason':'Server-side API configuration not supplied yet'})
        accounts.append(mt5_snapshot(cfg))
        value={'accounts':accounts,'fetchedAt':utc(),'authority':'read_only','scope':'Snapshots are held in server memory, not written to website files. Manual holdings are not added to broker NAV.'}
        CACHE={**value,'_at':time.monotonic()};return value
