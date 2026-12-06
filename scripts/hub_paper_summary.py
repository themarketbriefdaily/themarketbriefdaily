"""One file summarising every paper book (value, open positions, waiting orders), for the Invest overview page.
Paper only. Written by hub_paper_step.py after each step; reads the ledgers, places no orders."""
import json
from contextlib import closing
from datetime import datetime, timezone
import hub_paper_books as paper
from hub_research import RUNTIME

LABELS = {'stock-picker': 'Stock picker', 'valuation-ai': 'Valuation analysts', 'copy-felix': 'Copy Felix', 'copy-financial-education': 'Copy Financial Education',
          'options-ai': 'Options AI'}   # felix-scanner's paper book was retired 20 Nov 2026


def _json(rel):
    try:
        return json.loads((RUNTIME / rel).read_text(encoding='utf-8'))
    except Exception:
        return None


def why(ident, open_n, pending, filled, initialized=True):
    """One plain sentence on what this book is doing, so a book with no trades is explained, not just empty."""
    if pending:
        return f"{pending} order{'s' if pending != 1 else ''} waiting to fill at the next paper update."
    if ident == 'valuation-ai' and not initialized:
        return 'No buys yet. It buys only when both AI analysts agree and the code checks pass (Valuation, then Analysts).'
    if open_n:
        return f"{open_n} position{'s' if open_n != 1 else ''} open. Sells on its stop or sell signal."
    if filled:
        return 'All positions closed. Waiting for the next signal.'
    if ident == 'felix-scanner':
        feed = _json('felix-scanner/idea-feed.json') or {}
        ideas = feed.get('ideas') or []
        ready = sum(1 for i in ideas if i.get('state') == 'entry_ready')
        return f"{ready} entry-ready setups right now ({len(ideas)} on the watchlist). It buys only on a confirmed breakout." if feed else 'No scanner results yet. The nightly refresh creates them.'
    if ident.startswith('copy-'):
        chk = _json('copy-research/last-check.json') or {}
        when = (chk.get('startedAt') or '')[:10]
        return 'Buys only on a new, explicit buy call in the creator\'s latest videos.' + (f" Last checked {when}, {chk.get('newVideos', 0)} new." if when else '')
    if ident == 'stock-picker':
        return 'No fresh buy signals above the quality bar.'
    return 'No signals yet.'


def summarise():
    books = []
    with closing(paper.connect()) as con:
        for ident in LABELS:
            row = con.execute('SELECT capital, cash FROM books WHERE id=?', [ident]).fetchone()
            if not row:
                continue
            open_n = con.execute('SELECT COUNT(*) FROM positions WHERE book=?', [ident]).fetchone()[0]
            pend = con.execute("SELECT COUNT(*) FROM orders WHERE book=? AND status='pending'", [ident]).fetchone()[0]
            filled = con.execute("SELECT COUNT(*) FROM orders WHERE book=? AND status='paper_filled'", [ident]).fetchone()[0]
            mark = con.execute('SELECT stamp, nav FROM marks WHERE book=? ORDER BY stamp DESC LIMIT 1', [ident]).fetchone()
            latch = con.execute('SELECT reason FROM latches WHERE book=?', [ident]).fetchone()
            nav = float(mark['nav']) if mark else float(row['cash'])
            books.append({'id': ident, 'label': LABELS[ident], 'capital': float(row['capital']), 'cash': float(row['cash']), 'nav': nav,
                          'pnl': nav - float(row['capital']), 'open': open_n, 'pending': pend, 'filled': filled,
                          'markedAt': mark['stamp'] if mark else None, 'halted': latch['reason'] if latch else None,
                          'why': why(ident, open_n, pend, filled)})
        if not any(b['id'] == 'valuation-ai' for b in books):   # no book until its first agreed buy: show it anyway, with the reason
            books.append({'id': 'valuation-ai', 'label': LABELS['valuation-ai'], 'capital': 0.0, 'cash': 0.0, 'nav': 0.0, 'pnl': 0.0, 'open': 0, 'pending': 0, 'filled': 0,
                          'markedAt': None, 'halted': None, 'notStarted': True, 'why': why('valuation-ai', 0, 0, 0, initialized=False)})
    try:
        import hub_gotobi as gotobi
        g = gotobi.summary()
        gotobi.write_page()
        left = f"Next gotobi day {g['next']}." if g['next'] else ''
        why_g = (f"{g['trades']} trades, {g['wins']} won, average {g['avgNetPips']:+.1f} pips after costs. " if g['trades'] else 'No trades yet. First one is 25 Nov at 09:55 Tokyo time. ') + f" 75x, size now x{g['nextSizeMult']:g}. " + left
        books.append({'id': gotobi.BOOK_ID, 'label': gotobi.LABEL, 'capital': g['capital'], 'cash': g['nav'], 'nav': g['nav'], 'pnl': g['pnl'], 'open': 0, 'pending': 0,
                      'filled': g['trades'], 'markedAt': None, 'halted': None, 'why': why_g})
    except Exception:
        pass
    return {'updatedAt': datetime.now(timezone.utc).isoformat(), 'books': books,
            'totals': {'capital': sum(b['capital'] for b in books), 'nav': sum(b['nav'] for b in books), 'open': sum(b['open'] for b in books), 'pending': sum(b['pending'] for b in books)}}


def write():
    data = summarise()
    RUNTIME.mkdir(parents=True, exist_ok=True)
    tmp = RUNTIME / 'paper-summary.json.tmp'
    tmp.write_text(json.dumps(data, indent=1), encoding='utf-8')
    tmp.replace(RUNTIME / 'paper-summary.json')
    return data


if __name__ == '__main__':
    d = write()
    print(f"paper summary: {len(d['books'])} books, nav {d['totals']['nav']:.2f}, {d['totals']['open']} open, {d['totals']['pending']} pending")
