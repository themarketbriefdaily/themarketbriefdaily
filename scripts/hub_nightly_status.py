"""Record one nightly step's result: python hub_nightly_status.py <step> <exit code>. The Invest overview shows it."""
import json, sys
from datetime import datetime, timezone
from hub_research import RUNTIME

STEPS = ('screen', 'picker', 'paper step', 'valuation')


def record(step, rc, now=None):
    path = RUNTIME / 'nightly-status.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        data = {}
    at = (now or datetime.now(timezone.utc)).isoformat()
    data.setdefault('steps', {})[step] = {'ok': int(rc) == 0, 'exit': int(rc), 'at': at}
    data['updatedAt'] = at
    RUNTIME.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=1), encoding='utf-8')
    tmp.replace(path)
    return data


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in STEPS or not sys.argv[2].lstrip('-').isdigit():
        sys.exit(f"usage: hub_nightly_status.py {{{'|'.join(STEPS)}}} <exit code>")
    record(sys.argv[1], sys.argv[2])
