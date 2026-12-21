import json, tempfile, unittest
from pathlib import Path
import hub_paper_audit as a
import hub_strategy_manager as mgr


class PaperAuditTests(unittest.TestCase):
    def tmp(self, name, text):
        d = Path(tempfile.mkdtemp())
        p = d / name
        p.write_text(text, encoding='utf-8')
        return p

    def status(self, d, id_):
        return next(c['status'] for c in d['checks'] if c['id'] == id_)

    def test_real_scripts_pass(self):
        d = a.run(aurora_config=self.tmp('config.json', json.dumps({'live_trading': False})), t212_state=self.tmp('k.json', json.dumps({'active': True})))
        self.assertEqual(d['status'], 'pass', [c for c in d['checks'] if c['status'] != 'pass'])

    def test_order_endpoint_is_caught(self):
        bad = self.tmp('hub_new.py', "requests.get('https://live.trading212.com/api/v0/equity/orders/market')")
        d = a.run(scripts=[bad])
        self.assertEqual(self.status(d, 'no-order-calls'), 'fail')
        self.assertEqual(d['status'], 'fail')

    def test_write_request_in_brokers_is_caught(self):
        bad = self.tmp('hub_brokers.py', "urllib.request.Request(url, method='POST')")
        self.assertEqual(self.status(a.run(scripts=[bad]), 'brokers-read-only'), 'fail')

    def test_aurora_live_and_kill_switch_off_are_caught(self):
        d = a.run(aurora_config=self.tmp('c.json', json.dumps({'live_trading': True})), t212_state=self.tmp('k.json', json.dumps({'active': False})))
        self.assertEqual(self.status(d, 'aurora-paper'), 'fail')
        self.assertEqual(self.status(d, 't212-kill-switch'), 'fail')

    def test_retired_strategy_cannot_be_funded(self):
        with self.assertRaises(ValueError):
            mgr.configure('t212-vp-macd', 500)

    def test_every_registry_mode_is_allowed(self):
        self.assertTrue({r['mode'] for r in mgr.REGISTRY} <= a.ALLOWED_MODES)


if __name__ == '__main__':
    unittest.main()
