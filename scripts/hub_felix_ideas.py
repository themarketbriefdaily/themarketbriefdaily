"""Idea feed from the Felix chart scanner. Writes felix-scanner/idea-feed.json from the saved screen results.

This is an IDEA FEED, not a signal. The 10-year backtest of felix-swings-v2 did not beat SPY, so a chart setup only
means 'worth researching'. AURORA's Scout and the Stock Picker may read the file; neither may treat it as a buy.
No network calls, no orders, no paid AI. Run: python scripts/hub_felix_ideas.py
"""
import json, os
from datetime import datetime, timezone
import hub_equity_screener as screener
import hub_felix_scanner as scanner

FEED = scanner.ROOT / 'idea-feed.json'
STATES = ('entry_ready', 'watchlist')
DISCLAIMER = ('Chart-shape observation only. Backtest of this detector (2017-2026, 191 securities) did not beat SPY, so this is a research '
              'lead, never a buy instruction. News, company quality and your own review are separate and still required.')


def build(rows=None, limit=40, now=None):
    rows = screener.status()['rows'] if rows is None else rows
    ideas = []
    for r in rows:
        e = r.get('entryResearch') or {}
        if not r.get('eligibleForRanking') or e.get('state') not in STATES:
            continue
        ideas.append(dict(symbol=r['symbol'], name=r.get('name'), state=e['state'], formations=r.get('historyMatches') or [],
                          shapeScore=e.get('shapeScore'), context=e.get('context'), priorDecline=e.get('priorDecline'),
                          sellingClimax=e.get('sellingClimax'), accumulation=e.get('accumulation'), relativeVolume=e.get('relativeVolume'),
                          distanceToBreakout=e.get('distanceToBreakout'), invalidation=e.get('invalidation'), reasonsNotReady=e.get('reasons', []),
                          lastBar=r.get('lastBar'), currency=r.get('currency'), businessScore=r.get('businessScore')))
    ideas.sort(key=lambda i: (i['state'] != 'entry_ready', -(i['shapeScore'] or 0), i['symbol']))
    ideas = ideas[:limit]
    return dict(version='felix-idea-feed-1', generatedAt=(now or datetime.now(timezone.utc)).isoformat(), detector='felix-swings-v2',
                count=len(ideas), disclaimer=DISCLAIMER, ideas=ideas)


def write(feed=None):
    feed = feed or build()
    scanner.save(FEED, feed)
    return feed


if __name__ == '__main__':
    f = write()
    print(json.dumps(dict(path=str(FEED), count=f['count'], ready=sum(i['state'] == 'entry_ready' for i in f['ideas']))))
