"""Versioned full-history shape research; no orders, ML claims or backtest changes."""
import math
import numpy as np

VERSION = 'history-swings-v1'
RULES = {'version': VERSION, 'minBars': 40, 'windowStep': 10,
         'pivotConfirmationBars': 3, 'minAlternatingPivots': 6,
         'minSwingFraction': .015, 'maxBaseWidth': .25,
         'scope': 'Our unvalidated daily-chart hypotheses, not verified Felix rules. Searches all supplied history, independent of display zoom.'}

def detect(bars):
    n = len(bars)
    if n < 42:
        return {'rules': RULES, 'barsSearched': n, 'formations': [], 'selected': None}
    times = [b['time'] for b in bars]
    if times != sorted(set(times)):
        raise ValueError('History must be unique and ordered')
    for b in bars:
        if any(not isinstance(b.get(k), (int, float)) or not math.isfinite(b[k]) or b[k] <= 0 for k in ('open','high','low','close')) or b['low'] > min(b['open'],b['close']) or b['high'] < max(b['open'],b['close']):
            raise ValueError('Invalid pattern history OHLC')
    c = np.array([b['close'] for b in bars]); h = np.array([b['high'] for b in bars]); l = np.array([b['low'] for b in bars])
    pivots = []
    for i in range(3, n-3):
        kind = 'high' if c[i] > max(c[i-3:i]) and c[i] >= max(c[i+1:i+4]) else 'low' if c[i] < min(c[i-3:i]) and c[i] <= min(c[i+1:i+4]) else None
        if kind:
            pivots.append({'index': i, 'time': times[i], 'price': float(c[i]), 'kind': kind, 'confirmedAt': times[i+3]})
    candidates = []
    # The final bar is deliberately excluded from every base: it can confirm a breakout.
    for end in sorted(set(range(40, n-1, 10)) | {n-2}):
        for start in range(0, end-38, 10):
            high, low = float(max(h[start:end+1])), float(min(l[start:end+1]))
            width = (high-low)/float(np.mean(c[start:end+1]))
            if not 0 < width <= RULES['maxBaseWidth']: continue
            chain = []
            for p in pivots:
                if not start <= p['index'] <= end-3: continue
                if chain and p['kind'] == chain[-1]['kind']:
                    if (p['price']-chain[-1]['price'])*(1 if p['kind']=='high' else -1) > 0: chain[-1] = p
                elif not chain or abs(p['price']/chain[-1]['price']-1) >= max(.015, .20*(high-low)/chain[-1]['price']): chain.append(p)
            highs = [p for p in chain if p['kind']=='high']; lows = [p for p in chain if p['kind']=='low']
            if len(highs)<3 or len(lows)<3: continue
            # Do not stretch a base into a later trend merely to make a longer window.
            if c[end] > max(p['price'] for p in highs)+.1*(high-low) or c[end] < min(p['price'] for p in lows)-.1*(high-low): continue
            slope = float(np.polyfit(np.arange(end-start+1),c[start:end+1],1)[0]*(end-start)/(high-low))
            higher = sum(b['price']>a['price'] for a,b in zip(lows,lows[1:]))
            tight_highs = max(p['price'] for p in highs)-min(p['price'] for p in highs) <= .4*(high-low)
            tight_lows = max(p['price'] for p in lows)-min(p['price'] for p in lows) <= .4*(high-low)
            kind = 'horizontal_base' if abs(slope)<=.35 and tight_highs and tight_lows else 'rising_base' if slope>.35 and higher>=2 and higher/(len(lows)-1)>=.75 else None
            if not kind: continue
            quality = min(100, 40 + min(len(chain),12)*3 + (15 if kind=='horizontal_base' else 10) + min(9,(end-start+1)/30))
            # A completed historical breakout remains historical, never today's entry.
            crossing = next((i for i in range(end+1,n) if c[i]>high or c[i]<low),None)
            invalidated = crossing is not None and c[crossing]<low
            state = 'invalidated' if invalidated else 'historical_breakout' if crossing is not None else 'historical_base'
            current = end >= n-6 and not invalidated and (crossing is None or crossing>=n-3)
            if current: state = 'current_breakout' if crossing is not None else 'forming'
            candidates.append({'type':kind,'startIndex':start,'endIndex':end,'start':times[start],'end':times[end],
                'recognizedAt':times[end],'barCount':end-start+1,'resistance':high,'support':low,
                'swingCount':len(chain)-1,'pivots':chain,'shapeScore':round(quality,1),'status':state,
                'current':current,'breakoutAt':times[crossing] if crossing is not None and not invalidated else None,
                'invalidatedAt':times[crossing] if invalidated else None})
    # Keep distinct formations; nested overlapping tests are one descriptive formation.
    chosen = []
    for p in sorted(candidates,key=lambda p:(p['current'],p['shapeScore'],p['barCount']),reverse=True):
        if any(p['type']==q['type'] and max(0,min(p['endIndex'],q['endIndex'])-max(p['startIndex'],q['startIndex'])+1)/min(p['barCount'],q['barCount'])>.65 for q in chosen): continue
        chosen.append(p)
    chosen.sort(key=lambda p:p['startIndex'])
    selected = max(chosen,key=lambda p:(p['current'],p['endIndex'],p['shapeScore']),default=None)
    return {'rules':RULES,'barsSearched':n,'historyStart':times[0],'historyEnd':times[-1],
            'formations':chosen,'selected':selected,'retrospective':True}

def entry_assessment(bars,history,data_status='retrieved'):
    p = history['selected']; last = bars[-1]; reasons = []
    if not p or not p['current']:
        return {'state':'historical_only' if p else 'no_setup','reasons':['No current complete swing formation'],'distanceToBreakout':None,'shapeScore':p['shapeScore'] if p else None}
    closes = [b['close'] for b in bars]; ma = sum(closes[-200:])/200 if len(bars)>=200 else None
    volumes = [b.get('volume') for b in bars[-21:]]
    valid_volume = len(volumes)==21 and all(isinstance(v,(int,float)) and math.isfinite(v) and v>=0 for v in volumes) and sum(volumes[:-1])>0
    rv = volumes[-1]/(sum(volumes[:-1])/20) if valid_volume else None
    distance = p['resistance']/last['close']-1; risk = (last['close']-p['support'])/last['close']+.002
    checks = {'freshSource':data_status=='retrieved','breakout':last['close']>p['resistance'],
              'volume':rv is not None and rv>=1.5,'aboveMA200':ma is not None and last['close']>ma,
              'notExtended':last['close']<=p['resistance']*1.02,'validInvalidation':0<risk<=.15}
    labels = {'freshSource':'Source unavailable or stale','breakout':'Waiting for a completed daily close above resistance',
              'volume':'Waiting for volume ≥1.5× prior 20-day average','aboveMA200':'Close must be above an available MA200',
              'notExtended':'Price >2% above breakout; do not chase','validInvalidation':'Invalidation distance exceeds 15% or is invalid'}
    reasons = [labels[k] for k,v in checks.items() if not v]
    state = 'entry_ready' if all(checks.values()) else 'watchlist' if checks['freshSource'] and checks['aboveMA200'] and checks['validInvalidation'] and 0<=distance<=.05 else 'blocked'
    return {'state':state,'checks':checks,'reasons':reasons,'distanceToBreakout':distance,'relativeVolume':rv,
            'shapeScore':p['shapeScore'],'entryReference':last['close'],'invalidation':p['support'],
            'maxNotionalFraction':min(.05,.005/risk) if risk>0 else 0,
            'newsApproval':'not_assessed','authority':'Chart-only research candidate. No perfect entry, news approval, live quote or order authority.'}

def enrich(scan):
    history=detect(scan['chart']);scan['historyPatterns']=history
    scan['entryResearch']=entry_assessment(scan['chart'],history,scan.get('dataStatus','saved_snapshot'))
    return scan
