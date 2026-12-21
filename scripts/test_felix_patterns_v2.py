import math, unittest
import hub_felix_patterns_v2 as F

def bars_from(closes, vol=None):
    out = []
    for i, c in enumerate(closes):
        out.append(dict(time='2026-%03d' % i, open=c, high=c * 1.01, low=c * 0.99, close=c, volume=(vol or {}).get(i, 1e6)))
    return out

def heartbeat(n_before=80, legs=6, breakout=True):
    xs = [100 - 0.5 * i for i in range(n_before)]                     # prior decline to ~60
    base = [60 + 6 * math.sin(i * math.pi / 10) for i in range(legs * 10 + 5)]  # clear up-down swings 54..66
    tail = [67, 68] if breakout else []
    return xs + base + tail

class V2(unittest.TestCase):
    def test_finds_heartbeat_and_breakout(self):
        c = heartbeat(); b = bars_from(c, {len(c) - 2: 3e6})
        rows = F.scan_history(b)
        types = {r['formation']['type'] for r in rows if r['state'] != 'no_setup'}
        self.assertIn('heartbeat', types)
        self.assertTrue(any(r['state'] in ('entry_ready', 'breakout_unconfirmed') for r in rows[-3:]))

    def test_plain_trend_is_not_a_base(self):
        c = [50 * (1.004 ** i) * (1 + 0.01 * math.sin(i)) for i in range(260)]
        self.assertTrue(all(r['state'] == 'no_setup' for r in F.scan_history(bars_from(c))))

    def test_no_lookahead(self):
        c = heartbeat(breakout=False); b = bars_from(c)
        t = len(b) - 1
        before = F.assess(b, t)
        later = F.scan_history(bars_from(c + [70, 40, 90, 30]))
        self.assertEqual(before.get('state'), F.assess(bars_from(c + [70, 40, 90, 30]), t).get('state'))

if __name__ == '__main__':
    unittest.main()
