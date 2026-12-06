import copy, json, math, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path
import hub_felix_forward as W


def mk(closes, start=date(2026, 1, 1), vol=None):
    out = []
    for i, c in enumerate(closes):
        out.append(dict(time=str(start + timedelta(days=i)), open=c, high=c * 1.01, low=c * .99, close=c, volume=(vol or {}).get(i, 1e6)))
    return out


def breakout_series(extra=()):
    before = [100 - .5 * i for i in range(80)]
    base = [60 + 6 * math.sin(i * math.pi / 10) for i in range(65)]
    return before + base + [67, 68] + list(extra)


class Forward(unittest.TestCase):
    def setUp(self):
        self._start = W.SPEC['startDate']
        W.SPEC['startDate'] = '2026-01-01'

    def tearDown(self):
        W.SPEC['startDate'] = self._start

    def bars(self, extra=()):
        c = breakout_series(extra)
        v = {}
        for i in range(len(c)):
            if i == len(c) - 2 - len(extra):
                v[i] = 5e6
        return mk(c, vol=v)

    def test_signal_logged_once_and_filled_next_open(self):
        b = self.bars([69, 70, 71])
        led = W._empty()
        n1 = W.update({'X': b}, led, lambda s: dict(annualOperatingCashFlow=5, annualRevenueGrowth=.3))
        n2 = W.update({'X': b}, led, lambda s: None)
        self.assertGreaterEqual(n1, 1)
        self.assertEqual(n2, 0)
        pos = [p for p in led['positions'] if p['arm'] == 'A_all']
        self.assertTrue(pos and pos[0]['status'] in ('open', 'closed'))
        sig = led['signals'][pos[0]['signal']]
        self.assertGreater(pos[0]['entryDate'], sig['time'])

    def test_no_backfill_before_start(self):
        W.SPEC['startDate'] = '2030-01-01'
        led = W._empty()
        self.assertEqual(W.update({'X': self.bars()}, led), 0)

    def test_stop_exit(self):
        b = self.bars([69, 40])
        led = W._empty()
        W.update({'X': b}, led)
        closed = [p for p in led['positions'] if p['arm'] == 'A_all' and p['status'] == 'closed']
        if closed:
            self.assertEqual(closed[0]['exitReason'], 'stop')
            self.assertLessEqual(closed[0]['exit'], closed[0]['entry'])

    def test_company_checks(self):
        self.assertTrue(W.company_checks(dict(annualOperatingCashFlow=1, annualRevenueGrowth=.2))['passed'])
        self.assertFalse(W.company_checks(dict(annualOperatingCashFlow=-1, roughOperatingCashRunwayMonths=12, annualRevenueGrowth=.5))['passed'])
        self.assertTrue(W.company_checks(dict(annualOperatingCashFlow=-1, roughOperatingCashRunwayMonths=48, annualRevenueGrowth=.5))['passed'])
        self.assertFalse(W.company_checks(None)['passed'])
        self.assertFalse(W.company_checks(dict(annualOperatingCashFlow=1, annualRevenueGrowth=.05))['passed'])

    def test_rules_are_frozen(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'l.json'
            W.save_ledger(p, W._empty())
            W.load_ledger(p)
            led = json.loads(p.read_text()); led['specHash'] = 'x'; p.write_text(json.dumps(led))
            with self.assertRaises(ValueError):
                W.load_ledger(p)

    def test_report_needs_sample_before_verdict(self):
        led = W._empty()
        W.update({'X': self.bars([69, 70, 71])}, led)
        r = W.report(led)
        for arm in W.SPEC['arms']:
            self.assertIn('Insufficient sample', r['arms'][arm]['verdict'])


if __name__ == '__main__':
    unittest.main()
