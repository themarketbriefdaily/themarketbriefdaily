"""Transparent annual-statement research rubric. Not Winston's proprietary score."""
import math
from datetime import date

VERSION = 'mbd-fundamentals-v1'

def score(statements, price=None, price_currency=None, price_date=None):
    tables = statements.get('tables', {})
    def value(kind, name, offset=0):
        for row in tables.get(kind, {}).get('rows', []):
            values = row.get('values', [])
            if row.get('label') == name and len(values) > offset:
                v = values[offset]
                return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None
        return None
    def ratio(a, b):
        return a/b if a is not None and b is not None and b > 0 else None
    periods = {k: tables.get(k, {}).get('periods', []) for k in ('income','balance','cash')}
    current = {k: p[0] if p else None for k,p in periods.items()}
    aligned = len(set(current.values())) == 1 and None not in current.values()
    try: annual_comparison = 300 <= (date.fromisoformat(periods['income'][0])-date.fromisoformat(periods['income'][1])).days <= 430
    except (ValueError,IndexError,TypeError): annual_comparison = False
    rev=value('income','Total Revenue'); profit=value('income','Net Income')
    ebit=value('income','EBIT'); ebit=ebit if ebit is not None else value('income','Operating Income')
    eps=value('income','Diluted EPS'); oldeps=value('income','Diluted EPS',1)
    oldrev=value('income','Total Revenue',1)
    assets=value('balance','Total Assets'); liabilities=value('balance','Current Liabilities')
    fcf=value('cash','Free Cash Flow'); ocf=value('cash','Operating Cash Flow'); capex=value('cash','Capital Expenditure')
    if fcf is None and ocf is not None and capex is not None: fcf=ocf-abs(capex)
    same_currency=bool(price_currency and price_currency == statements.get('financialCurrency'))
    metrics={
        'grossMargin':ratio(value('income','Gross Profit'),rev),
        'operatingMargin':ratio(value('income','Operating Income'),rev),
        'roce':ratio(ebit, assets-liabilities if assets is not None and liabilities is not None and aligned else None),
        'revenueGrowth':ratio(rev,oldrev)-1 if annual_comparison and ratio(rev,oldrev) is not None else None,
        'epsGrowth':eps/oldeps-1 if annual_comparison and eps is not None and oldeps is not None and eps>0 and oldeps>0 else None,
        'cashConversion':ratio(fcf,profit) if aligned else None,
        'fcfMargin':ratio(fcf,rev) if aligned else None,
        'debtEquity':ratio(value('balance','Total Debt'),value('balance','Stockholders Equity')),
        'interestCover':ratio(ebit,abs(value('income','Interest Expense'))) if value('income','Interest Expense') not in (None,0) else None,
        'annualPE':ratio(price,eps) if same_currency and isinstance(price,(int,float)) and math.isfinite(price) and price>0 else None,
    }
    # Each criterion awards 0 / half / full points at the published thresholds.
    specs=[
        ('Quality',30,[('grossMargin',10,.20,.60,False),('operatingMargin',10,.05,.20,False),('roce',10,.10,.20,False)]),
        ('Growth',20,[('revenueGrowth',10,.05,.20,False),('epsGrowth',10,.05,.20,False)]),
        ('Cash flow',10,[('cashConversion',5,.50,1.,False),('fcfMargin',5,.05,.20,False)]),
        ('Stability',10,[('debtEquity',5,1.,.5,True),('interestCover',5,3.,8.,False)]),
        ('Valuation',10,[('annualPE',10,30.,15.,True)]),
        ('Ownership',15,[]),('Dividends',5,[]),
    ]
    pillars=[]; earned=available=0
    for name,maximum,criteria in specs:
        rows=[]; pe=pa=0
        for key,weight,half,full,inverse in criteria:
            v=metrics[key];points=None
            if v is not None:
                points=weight if (v<=full if inverse else v>=full) else weight/2 if (v<=half if inverse else v>=half) else 0
                pe+=points;pa+=weight
            rows.append({'metric':key,'value':v,'points':points,'maximum':weight,'halfThreshold':half,'fullThreshold':full,'lowerIsBetter':inverse})
        earned+=pe;available+=pa
        pillars.append({'name':name,'maximum':maximum,'earned':pe if pa else None,'available':pa,'criteria':rows,'status':'complete' if pa==maximum else 'partial' if pa else 'unavailable'})
    return {'version':VERSION,'score':round(100*earned/available,1) if available>=50 else None,
        'earned':earned,'available':available,'coveragePercent':available,'pillars':pillars,'metrics':metrics,
        'periodEnds':current,'periodsAligned':aligned,'retrievedAt':statements.get('fetchedAt'),'sourceUrl':statements.get('sourceUrl'),
        'financialCurrency':statements.get('financialCurrency'),'priceDate':price_date,
        'statementEvidence':tables,'priceInput':price,'priceCurrency':price_currency,
        'scope':'Our unvalidated annual-statement rubric, not Winston Score, investment advice, or a probability of profit. Score withheld below 50% weighted coverage. Missing criteria are excluded, negative observations score zero. Ownership and dividends are unassessed, not inapplicable.',
        'limitations':['Annual periods only; no quarterly acceleration or eight-quarter consistency claim.',
            'Provider-standardized retrospective data; retrieval time is availability, not historical filing availability.',
            'ROCE uses closing capital employed, not average capital. FCF conversion uses FCF / net income.',
            'P/E uses the scanned close / latest annual diluted EPS, not TTM or forward P/E; withheld on currency mismatch or non-positive EPS.',
            'Generic ratios may be unsuitable for banks, insurers, REITs and pre-revenue companies. No sector adjustment or quality approval.',
            'A high score with incomplete coverage is not directly comparable to a fully covered business.']}
