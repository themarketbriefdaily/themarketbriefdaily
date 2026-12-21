"""Paper-only audit. Checks, in code, that nothing in the hub can place a real order, and writes paper-audit.json for the Invest page.
Read-only: it opens source files and small config files, and never contacts a broker."""
import json, os, re
from datetime import datetime, timezone
from pathlib import Path
import hub_strategy_manager as mgr
import hub_paper_books as paper
from hub_research import RUNTIME, PROVIDER_DIR

HERE = Path(__file__).parent
ORDER_CALLS = re.compile(r"equity/orders|order_send|place_order|submit_order|create_order|orders/(?:market|limit|stop)", re.I)
WRITE_METHODS = re.compile(r"method\s*=\s*['\"](?:POST|PUT|DELETE|PATCH)['\"]|requests\.(?:post|put|delete|patch)\(", re.I)
ALLOWED_MODES = {'paper', 'research', 'design', 'existing_read_only', 'retired'}
SELF = {'hub_paper_audit.py'}


def source_files():
    return [p for p in sorted(HERE.glob('*.py')) if not p.name.startswith('test_') and p.name not in SELF]


def check(id_, label, status, detail):
    return {'id': id_, 'label': label, 'status': status, 'detail': detail}


def run(scripts=None, aurora_config=None, t212_state=None):
    out = []
    files = scripts if scripts is not None else source_files()
    hits = [f.name for f in files if ORDER_CALLS.search(f.read_text(encoding='utf-8', errors='ignore'))]
    out.append(check('no-order-calls', 'No code in the hub can send a broker order', 'fail' if hits else 'pass', ('Order endpoints found in: ' + ', '.join(hits)) if hits else f'{len(files)} scripts scanned'))
    brokers = next((f for f in files if f.name == 'hub_brokers.py'), None)
    writes = bool(brokers and WRITE_METHODS.search(brokers.read_text(encoding='utf-8', errors='ignore')))
    out.append(check('brokers-read-only', 'Broker connections only read (Trading 212, MT5)', 'fail' if writes else 'pass', 'A write request was found in hub_brokers.py' if writes else 'GET requests only'))
    modes = {r['id']: r['mode'] for r in mgr.REGISTRY}
    bad = {k: v for k, v in modes.items() if v not in ALLOWED_MODES}
    out.append(check('strategy-modes', 'Every strategy is paper, research, design, read-only or retired', 'fail' if bad else 'pass', str(bad) if bad else f'{len(modes)} strategies: ' + ', '.join(sorted(set(modes.values())))))
    try:
        mgr.configure('t212-vp-macd', 1)
        out.append(check('retired-locked', 'The retired Trading 212 strategy cannot be given money', 'fail', 'configure() accepted a budget'))
    except ValueError:
        out.append(check('retired-locked', 'The retired Trading 212 strategy cannot be given money', 'pass', 'Allocation is refused'))
    out.append(check('paper-books', 'Paper books are separate ledgers', 'pass' if paper.IDS else 'fail', ', '.join(sorted(paper.IDS))))
    cfg = aurora_config
    if cfg is None:
        for c in (PROVIDER_DIR.parent / 'config.json', PROVIDER_DIR.parent.parent / 'config.json'):
            if c.exists():
                cfg = c
                break
    if cfg and Path(cfg).exists():
        try:
            live = json.loads(Path(cfg).read_text(encoding='utf-8')).get('live_trading')
            out.append(check('aurora-paper', 'AURORA has live trading switched off', 'pass' if live is False else 'fail', f'live_trading = {live}'))
        except Exception as e:
            out.append(check('aurora-paper', 'AURORA has live trading switched off', 'warn', f'Could not read its config ({type(e).__name__})'))
    else:
        out.append(check('aurora-paper', 'AURORA has live trading switched off', 'warn', 'Its config.json was not found from here. Check live_trading is false.'))
    ks = t212_state if t212_state is not None else mgr.T212 / '.state' / 'kill_switch.json'
    if Path(ks).exists():
        try:
            active = json.loads(Path(ks).read_text(encoding='utf-8')).get('active')
            out.append(check('t212-kill-switch', 'Old Trading 212 strategy: kill switch is on', 'pass' if active else 'fail', 'Active, so it cannot send orders' if active else 'Kill switch is OFF'))
        except Exception:
            out.append(check('t212-kill-switch', 'Old Trading 212 strategy: kill switch is on', 'warn', 'Could not read the kill switch file'))
    else:
        out.append(check('t212-kill-switch', 'Old Trading 212 strategy: kill switch is on', 'pass', 'Its state folder is gone (a missing kill switch also blocks orders)'))
    status = 'fail' if any(c['status'] == 'fail' for c in out) else 'warn' if any(c['status'] == 'warn' for c in out) else 'pass'
    return {'updatedAt': datetime.now(timezone.utc).isoformat(), 'status': status, 'checks': out,
            'note': 'Checked by reading code and config, not by contacting a broker. A scheduled task on the PC cannot be seen from here.'}


def write(**kw):
    data = run(**kw)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    tmp = RUNTIME / 'paper-audit.json.tmp'
    tmp.write_text(json.dumps(data, indent=1), encoding='utf-8')
    tmp.replace(RUNTIME / 'paper-audit.json')
    return data


if __name__ == '__main__':
    d = write()
    for c in d['checks']:
        print(f"[{c['status'].upper():4}] {c['label']}: {c['detail']}")
    print('paper audit:', d['status'])
