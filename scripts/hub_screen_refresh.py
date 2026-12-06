"""One command: refresh the equity screen, then write the Felix idea feed and update the forward test.
Run:  python scripts\\hub_screen_refresh.py          (about 6+ minutes, needs internet; paper/research only, no orders)
Options: --limit N (try the first N symbols), --skip-forward
"""
import json, sys, time
import hub_equity_screener as screener
import hub_felix_ideas as ideas

def main(argv):
    limit = int(argv[argv.index('--limit') + 1]) if '--limit' in argv else None
    symbols = [i['symbol'] for i in json.loads(screener.CONFIG.read_text(encoding='utf-8'))['items']]
    if limit: symbols = symbols[:limit]
    job = screener.start(symbols)
    print('Screening %d securities...' % job['total'])
    last = -1
    while True:
        time.sleep(5)
        j = job  # start() hands back the live job dict that the worker updates
        if j['processed'] != last:
            last = j['processed']; print('  %d/%d %s' % (last, j['total'], j.get('currentSymbol', '')), flush=True)
        if j['status'] != 'running': break
    print('Screen finished:', j['status'], '| ok', j['completed'], '| failed', j['failed'], j.get('note', ''))
    if j['status'] != 'complete':
        print('Screen did not complete; keeping existing feed. Nothing else updated.'); return 1
    f = ideas.write(); print('Idea feed:', f['count'], 'ideas')
    if '--skip-forward' not in argv:
        import hub_felix_forward as fw; fw.main([])
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
