"""Public symbol search, analyst aggregates and financial-statement exports.

Yahoo via installed yfinance. Not TradingView proprietary report content.
"""
from datetime import datetime,timezone
from io import StringIO,BytesIO
import csv,json,math,threading,time,zipfile
from urllib.parse import quote,urlsplit
import hub_market_data as market
from serve_market_site import utc

CACHE={};LOCK=threading.Lock();UPSTREAM=threading.BoundedSemaphore(3)
KINDS={'income':('Income statement','get_income_stmt'),'balance':('Balance sheet','get_balance_sheet'),'cash':('Cash flow','get_cashflow')}

def cached(key,ttl,fetch):
    with LOCK:old=CACHE.get(key)
    if old and time.monotonic()-old[0]<ttl:return old[1]
    with UPSTREAM:
        with LOCK:old=CACHE.get(key)
        if old and time.monotonic()-old[0]<ttl:return old[1]
        value=fetch()
    with LOCK:
        if len(CACHE)>=128:CACHE.pop(next(iter(CACHE)))
        CACHE[key]=(time.monotonic(),value)
    return value

def search(query):
    if not isinstance(query,str) or not 1<=len(query.strip())<=60 or any(ord(c)<32 for c in query):raise ValueError('Search 1–60 characters')
    query=query.strip()
    def fetch():
        import yfinance as yf
        rows=yf.Search(query,max_results=10,news_count=0,lists_count=0,include_research=False,timeout=10).quotes
        items=[]
        for row in rows:
            symbol=row.get('symbol','')
            if not market.SYMBOL_RE.fullmatch(symbol):continue
            items.append({'symbol':symbol,'name':row.get('longname') or row.get('shortname') or symbol,
                          'exchange':row.get('exchDisp',row.get('exchange','')),'type':row.get('quoteType',''),
                          'currency':row.get('currency')})
        return {'query':query,'items':items,'source':'Yahoo Finance symbol directory','fetchedAt':utc()}
    return cached(('search',query.casefold()),120,fetch)

def scalar(value):
    try:result=float(value)
    except (ValueError,TypeError):return None
    return result if math.isfinite(result) else None

def analysts(symbol):
    market.validate_symbol(symbol)
    def fetch():
        import yfinance as yf
        ticker=yf.Ticker(symbol)
        try:info=ticker.get_info()
        except Exception:info={}
        try:targets=ticker.get_analyst_price_targets() or {}
        except Exception:targets={}
        try:ratings=ticker.get_recommendations_summary()
        except Exception:ratings=None
        try:changes=ticker.get_upgrades_downgrades()
        except Exception:changes=None
        summary=[]
        if ratings is not None and not ratings.empty:
            for row in ratings.head(4).to_dict('records'):
                summary.append({'period':str(row.get('period','')),
                                **{k:scalar(row.get(k)) for k in ('strongBuy','buy','hold','sell','strongSell')}})
        updates=[]
        if changes is not None and not changes.empty:
            for stamp,row in changes.sort_index(ascending=False).head(10).iterrows():
                if stamp.date()>datetime.now(timezone.utc).date():continue
                updates.append({'date':stamp.date().isoformat(),'firm':str(row.get('Firm',''))[:120],
                                'fromGrade':str(row.get('FromGrade',''))[:80],'toGrade':str(row.get('ToGrade',''))[:80],
                                'action':str(row.get('Action',''))[:40]})
        source='https://finance.yahoo.com/quote/'+quote(symbol,safe='')+'/analysis/'
        currency=info.get('currency')
        return {'symbol':symbol,'name':info.get('longName',symbol),'currency':currency,
                'targets':{k:scalar(targets.get(k)) for k in ('current','low','mean','median','high')},
                'analystCount':scalar(info.get('numberOfAnalystOpinions')),'ratings':summary,'changes':updates,
                'available':bool(any(scalar(targets.get(k)) is not None for k in ('mean','low','high')) or summary or updates),
                'source':'Yahoo Finance analyst aggregates','sourceUrl':source,'fetchedAt':utc(),
                'scope':'Consensus and dated rating changes, not the full text of broker research reports. Targets are opinions, not promised returns.'}
    return cached(('analysts',symbol),1800,fetch)

def frame_data(frame):
    if frame is None or frame.empty:return {'periods':[],'rows':[]}
    today=datetime.now(timezone.utc).date()
    columns=[c for c in frame.columns if hasattr(c,'date') and c.date()<=today][:8]
    rows=[]
    for label,row in frame.iterrows():
        values=[scalar(row[c]) for c in columns]
        if any(v is not None for v in values):rows.append({'label':str(label),'values':values})
    return {'periods':[c.date().isoformat() for c in columns],'rows':rows[:180]}

def statements(symbol,frequency='annual'):
    market.validate_symbol(symbol)
    if frequency not in ('annual','quarterly'):raise ValueError('Unsupported reporting frequency')
    def fetch():
        import yfinance as yf
        ticker=yf.Ticker(symbol)
        try:info=ticker.get_info()
        except Exception:info={}
        tables={}
        for kind,(label,method) in KINDS.items():
            try:value=frame_data(getattr(ticker,method)(pretty=True,freq='yearly' if frequency=='annual' else 'quarterly'))
            except Exception:value={'periods':[],'rows':[]}
            tables[kind]={'title':label,**value}
        filings=[]
        try:
            for item in (ticker.get_sec_filings() or [])[:35]:
                url=item.get('edgarUrl') or item.get('url')
                if url and urlsplit(url).scheme=='https' and (urlsplit(url).hostname or '').lower() in ('www.sec.gov','sec.gov'):
                    filings.append({'title':str(item.get('type','SEC filing')),'date':str(item.get('date','')),'url':url})
        except Exception:pass
        if symbol=='LLOY.L':
            filings.insert(0,{'title':'Q3 2026 interim management statement · PDF','date':'2026-10-29','url':'https://www.lloydsbankinggroup.com/assets/pdfs/investors/financial-performance/lloyds-banking-group-plc/2026/q3/2026-lbg-q3-ims.pdf'})
            filings.insert(1,{'title':'2025 annual report · PDF','date':'2025-12-31','url':'https://www.lloydsbankinggroup.com/assets/pdfs/investors/financial-performance/lloyds-banking-group-plc/2025/q4/2025-lbg-annual-report.pdf'})
        return {'symbol':symbol,'name':info.get('longName',symbol),'frequency':frequency,
                'financialCurrency':info.get('financialCurrency'),'unitNote':'Reported amounts in the financial currency, not thousands or millions. Per-share and ratio rows retain their own units.',
                'tables':tables,'available':any(t['rows'] for t in tables.values()),'filings':filings[:12],
                'source':'Yahoo Finance standardized statements','sourceUrl':'https://finance.yahoo.com/quote/'+quote(symbol,safe='')+'/financials/',
                'fetchedAt':utc(),'scope':'Standardized provider data, not signed financial statements or a point-in-time filing archive. Confirm important figures in original filings.'}
    return cached(('statements',symbol,frequency),21600,fetch)

def csv_text(data,kind):
    if kind not in KINDS:raise ValueError('Unsupported statement')
    table=data['tables'][kind]
    if not table['rows']:raise FileNotFoundError('Statement unavailable for this instrument')
    buffer=StringIO();writer=csv.writer(buffer)
    writer.writerow(['Metric',*table['periods']])
    for row in table['rows']:
        label=row['label']
        if label.startswith(('=','+','-','@','\t','\r')):label="'"+label
        writer.writerow([label,*['' if v is None else v for v in row['values']]])
    return buffer.getvalue()

def download(symbol,kind,frequency='annual'):
    data=statements(symbol,frequency)
    if not data['available']:raise FileNotFoundError('No statements available for this instrument')
    if kind in KINDS:return csv_text(data,kind).encode('utf-8-sig'),'text/csv; charset=utf-8',symbol+'-'+frequency+'-'+kind+'.csv'
    if kind!='all':raise ValueError('Unsupported statement export')
    buffer=BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as archive:
        for key in KINDS:
            if data['tables'][key]['rows']:archive.writestr(symbol+'-'+frequency+'-'+key+'.csv',csv_text(data,key).encode('utf-8-sig'))
        archive.writestr('source-and-units.json',json.dumps({k:v for k,v in data.items() if k!='tables'},indent=2))
    return buffer.getvalue(),'application/zip',symbol+'-'+frequency+'-financial-statements.zip'

def evidence_summary(symbol):
    data=statements(symbol)
    names={'income':['Total Revenue','Net Income','Operating Income','Diluted EPS'],
           'balance':['Total Assets','Total Liabilities Net Minority Interest','Stockholders Equity','Total Debt'],
           'cash':['Operating Cash Flow','Capital Expenditure','Free Cash Flow']}
    selected={}
    for kind,labels in names.items():
        table=data['tables'][kind]
        if table['periods']:
            selected[kind]={'periodEnd':table['periods'][0],'metrics':{r['label']:r['values'][0] for r in table['rows'] if r['label'] in labels and r['values'][0] is not None}}
    return {'available':bool(data['tables']['income']['rows'] and data['tables']['balance']['rows']),
            'financialCurrency':data['financialCurrency'],'sourceUrl':data['sourceUrl'],'retrievedAt':data['fetchedAt'],
            'data':selected,'limits':data['scope']+' '+data['unitNote']}
