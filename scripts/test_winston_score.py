import unittest
import hub_winston_score as W

# Metric values and the Winston score shown on Winston's own pages (15 Nov 2026).
AAPL = {'grossMargin': 47.887, 'operatingMargin': 31.125, 'roce': 138.54, 'salesYoY': 15.06, 'epsYoY': 20.45,
        'epsConsistency': 100, 'cashConversion': 109.78, 'fcfMargin': 27.48, 'debtToEquity': 0.0178,
        'interestCover': 100, 'pe': 39.54, 'peDiff': 6.65, 'insider': 0.172, 'dividendYield': 0.309,
        'dividendGrowth': 3.92, 'paysDividend': True}

class TestWinstonReplica(unittest.TestCase):
    def test_apple_matches_winston_exactly(self):
        s = W.score(AAPL)
        raw = {p['key']: p['raw'] for p in s['pillars']}
        self.assertEqual(raw, {'quality': 26, 'growth': 18, 'cashflow': 9, 'stability': 10, 'valuation': 6, 'ownership': 1, 'dividends': 2})
        self.assertEqual(s['score'], 72)

    def test_no_dividend_pillar_is_left_out(self):
        f = dict(AAPL, paysDividend=False)
        s = W.score(f)
        self.assertEqual(s['rawMax'], 95); self.assertEqual(s['score'], round(100 * 70 / 95))

    def test_lower_is_better_metrics(self):
        r = dict((n, (st, b, lo)) for n, mx, st, b, lo in W.RULES['valuation'] + W.RULES['stability'])
        pe = lambda v: W.points(v, *r['pe']); de = lambda v: W.points(v, *r['debtToEquity'])
        self.assertEqual([pe(8), pe(12), pe(18), pe(25), pe(40), pe(80), pe(-5), pe(None)], [6, 5, 4, 3, 2, 1, 0, 0])
        self.assertEqual([de(0.1), de(0.5), de(0.9), de(1.5), de(2.5), de(4), de(-1)], [5, 4, 3, 2, 1, 0, 5])

    def test_zero_consistency_still_earns_a_point(self):
        r = dict((n, (st, b, lo)) for n, mx, st, b, lo in W.RULES['growth'])
        self.assertEqual(W.points(0, *r['epsConsistency']), 1); self.assertEqual(W.points(None, *r['epsConsistency']), 0)

    def test_missing_insider_data_drops_ownership(self):
        f = dict(AAPL); f.pop('insider')
        s = W.score(f)
        self.assertFalse(next(p for p in s['pillars'] if p['key'] == 'ownership')['included'])
        self.assertEqual(s['rawMax'], 85)

if __name__ == '__main__':
    unittest.main()
