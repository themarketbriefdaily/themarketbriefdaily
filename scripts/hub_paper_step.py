"""Advance every equity paper book once: fill pending orders from the next hourly bar, apply stops, record a mark.
Paper only. Cheap (only the symbols already held or queued), so it runs even when the big Stock Picker scan fails."""
import sys
import hub_paper_books as paper
import hub_paper_summary as summary
import hub_paper_audit as audit

for book in ('stock-picker', 'valuation-ai', 'copy-felix', 'copy-financial-education'):
    try:
        v = paper.view(book)
        if not v.get('initialized'):
            continue
        r = paper.step(book)
        pending = sum(1 for o in r['orders'] if o['status'] == 'pending')
        filled = sum(1 for o in r['orders'] if o['status'] == 'paper_filled')
        nav = r['marks'][-1]['nav'] if r['marks'] else r['cash']
        print(f"{book}: nav {nav:.2f}, {len(r['positions'])} open, {filled} filled, {pending} pending")
    except Exception as e:
        print(f"{book}: FAILED {type(e).__name__}: {e}")
        sys.exit(1)

try:
    import hub_gotobi as gotobi
    g = gotobi.summary(gotobi.run())   # fetches finished gotobi days only; paper ledger, no orders
    print(f"gotobi-usdjpy: nav {g['nav']:.2f}, {g['trades']} trades, {g['missed']} missed, next {g['next']}")
except Exception as e:
    print(f"gotobi-usdjpy: FAILED {type(e).__name__}: {e}")   # not fatal: it catches up on the next run

try:
    summary.write()   # the Invest overview reads this
except Exception as e:
    print(f"summary: FAILED {type(e).__name__}: {e}")

try:
    print('paper-only audit:', audit.write()['status'])   # shown on the Invest overview
except Exception as e:
    print(f"audit: FAILED {type(e).__name__}: {e}")
