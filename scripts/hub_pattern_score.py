"""Descriptive shape rubric; no trading authority or return probabilities."""
def pattern_score(scan):
    f=scan['features']
    rows=[('Base width ≤25%',25,25 if f['rangeWidth']<=.25 else 0),
          ('Above MA200',10,10 if f['distance200']>0 else 0),
          ('Positive 20-session return',10,10 if f['return20']>0 else 0),
          ('Higher confirmed lows',15,min(3,max(0,f['higherLows']))*5),
          ('Volatility compression',15,15 if f['compression']<=.7 else 8 if f['compression']<=1 else 0),
          ('Relative volume',15,None if f['relativeVolume'] is None else 15 if f['relativeVolume']>=1.5 else 8 if f['relativeVolume']>=1 else 0),
          ('Close above prior 40-bar high',10,10 if scan['breakout'] else 0)]
    available=sum(w for _,w,p in rows if p is not None);earned=sum(p for _,_,p in rows if p is not None)
    # A fixed 100-point scale: missing volume does not boost the remaining criteria.
    return {'score':earned if available==100 else None,'observedPoints':earned,'coverage':available,
            'criteria':[{'name':n,'maximum':w,'points':p} for n,w,p in rows],
            'version':'pattern-v1','scope':'Unvalidated rule-based setup score, not a return forecast or probability of profit. Pattern classes and strategy thresholds are unchanged.'}

