import json, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch
import hub_valuation as v


def weekly(start, end, fn):
    out, d = [], start
    while d <= end:
        out.append((d.isoformat(), fn(d)))
        d += timedelta(days=7)
    return out


def nvda_like():
    """Fast grower, very profitable, buying back stock, price fell hard so its forward P/E sits far below its average."""
    annual = [
        dict(end='2022-01-30', revenue=26.9e9, grossProfit=17.4e9, operatingIncome=10.0e9, netIncome=9.8e9, eps=0.39, shares=25e9, fcf=8.1e9, capex=-1.0e9, buybacks=0, dividends=0.4e9, equity=26.6e9, totalDebt=11e9, cash=1.9e9, curAssets=28e9, curLiab=4e9),
        dict(end='2023-01-29', revenue=27.0e9, grossProfit=15.4e9, operatingIncome=4.2e9, netIncome=4.4e9, eps=0.17, shares=25e9, fcf=3.8e9, capex=-1.8e9, buybacks=10e9, dividends=0.4e9, equity=22.1e9, totalDebt=12e9, cash=3.4e9, curAssets=23e9, curLiab=6e9),
        dict(end='2024-01-28', revenue=60.9e9, grossProfit=44.3e9, operatingIncome=32.9e9, netIncome=29.8e9, eps=1.19, shares=25e9, fcf=27e9, capex=-1.1e9, buybacks=9.5e9, dividends=0.4e9, equity=42.9e9, totalDebt=11e9, cash=7.3e9, curAssets=44e9, curLiab=10.6e9),
        dict(end='2025-01-26', revenue=130e9, grossProfit=97e9, operatingIncome=81.5e9, netIncome=72.9e9, eps=2.94, shares=24.8e9, fcf=60.7e9, capex=-3.2e9, buybacks=33.7e9, dividends=0.8e9, equity=79e9, totalDebt=10.3e9, cash=8.6e9, curAssets=80e9, curLiab=18.0e9),
        dict(end='2026-01-25', revenue=216e9, grossProfit=160e9, operatingIncome=130e9, netIncome=115e9, eps=4.7, shares=24.4e9, fcf=100e9, capex=-6e9, buybacks=40e9, dividends=1.0e9, equity=130e9, totalDebt=10e9, cash=30e9, curAssets=140e9, curLiab=30e9),
    ]
    # price follows 25x forward-ish earnings, then collapses to ~11x
    prices = weekly(date(2021, 11, 20), date(2026, 11, 14), lambda d: 12 if d < date(2022, 6, 1) else 25 if d < date(2026, 6, 1) else 18)
    prices = [(d, 0.39 * 30 + (date.fromisoformat(d) - date(2021, 11, 20)).days * 0.075 if d < '2026-06-01' else 161) for d, _ in prices]
    return dict(symbol='NVDA', name='NVIDIA', sector='Technology', industry='Semiconductors', summary='Chips.', currency='USD', price=161.0, marketCap=3.9e12, employees=36000, beta=1.9,
                insiders=0.037, sharesOutstanding=24.4e9, officers=[dict(name='Jen-Hsun Huang', title='Founder, President & CEO', age=63)], forwardEps=14.0, trailingEps=7.9,
                high52=243.0, low52=90.0, annual=annual, ttm=dict(revenue=303e9, operatingIncome=198e9, netIncome=170e9, fcf=150e9), quarterRevenueGrowth=0.83, prices=prices,
                epsHistory=[dict(date=f'2025-0{i}-01', actual=1.1 + i * 0.1, estimate=1.0 + i * 0.09) for i in range(1, 9)],
                news=[dict(id='NEWS1', title='Nvidia expands data center partnership', publisher='Wire', date='2026-11-10', summary='A new customer deal.')], warnings=[])


class PhaseTests(unittest.TestCase):
    def test_nvidia_is_capital_return_even_when_growing_fast(self):
        self.assertEqual(v.classify_phase(0.83, True, True, 0.65), 4)

    def test_other_phases(self):
        self.assertEqual(v.classify_phase(0.05, False, False), 1)
        self.assertEqual(v.classify_phase(0.6, False, False), 2)
        self.assertEqual(v.classify_phase(0.3, True, False, 0.05), 2)
        self.assertEqual(v.classify_phase(0.12, True, False, 0.2), 3)
        self.assertEqual(v.classify_phase(-0.10, True, True, 0.2), 5)

    def test_multiple_follows_phase_and_speed(self):
        self.assertEqual(v.choose_multiple(1, 0.1, None)[:2], ('P/S', False))
        self.assertEqual(v.choose_multiple(5, -0.1, None)[:2], ('P/B', False))
        self.assertEqual(v.choose_multiple(4, 0.05, 0.05)[:2], ('P/E', False))
        self.assertEqual(v.choose_multiple(4, 0.83, 0.5)[:2], ('P/E', True))


class ScoreTests(unittest.TestCase):
    def test_bands_and_score(self):
        hist = [20, 22, 24] * 20
        cheap = v.score_valuation(10, hist)
        self.assertEqual(cheap['score'], 5)
        self.assertAlmostEqual(cheap['average'], 22)
        self.assertEqual(v.score_valuation(22, hist)['score'], 3)
        self.assertEqual(v.score_valuation(40, hist)['score'], 1)

    def test_not_enough_history(self):
        self.assertIsNone(v.score_valuation(10, [20, 22]))
        self.assertIsNone(v.score_valuation(None, [20] * 50))


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.r = v.analyse(nvda_like(), today=date(2026, 11, 17))

    def test_phase_and_checks(self):
        self.assertEqual(self.r['phase']['phase'], 4)
        self.assertTrue(all(c['yes'] for c in self.r['phase']['checks']))
        self.assertEqual(self.r['phase']['metric'], 'Operating profit')
        self.assertEqual(self.r['phase']['chart'][-1]['label'], 'LTM')

    def test_uses_forward_pe_for_fast_capital_return(self):
        val = self.r['valuation']
        self.assertEqual(val['label'], 'Forward P/E')
        self.assertAlmostEqual(val['current'], 161 / 14, places=3)
        self.assertEqual(val['secondary'], ['P/FCF'])
        self.assertIn('stale', val['why'])

    def test_cheap_against_own_history(self):
        val = self.r['valuation']
        self.assertGreaterEqual(val['score'], 4)
        self.assertLess(val['current'], val['average'])
        self.assertLess(val['priceBands']['cheap'], val['priceBands']['average'])
        self.assertLess(val['priceBands']['average'], val['priceBands']['expensive'])
        self.assertEqual(self.r['verdict']['tone'], 'buy')
        self.assertTrue(any('why it is cheap' in c for c in self.r['verdict']['caveats']))

    def test_summary_reads_like_the_video(self):
        text = ' '.join(self.r['summary'])
        for part in ('cheap or expensive at $161', 'phase 4, the capital return phase', 'trailing numbers are stale', 'forward price-to-earnings',
                     'averaged around', 'currently trading at 11.5 times', 'looks very cheap against its own history', '34% below its 52-week high'):
            self.assertIn(part, text)
        self.assertEqual(len(self.r['summary']), 3)

    def test_summary_without_history_still_has_phase_paragraphs(self):
        raw = nvda_like()
        raw.update(prices=[])
        r = v.analyse(raw, today=date(2026, 11, 17))
        self.assertEqual(len(r['summary']), 2)

    def test_growth_and_other_tabs(self):
        g = self.r['growth']
        self.assertEqual(g['score'], 5)
        self.assertAlmostEqual(g['revenue']['1y'], 216 / 130 - 1, places=4)
        self.assertIsNotNone(g['revenue']['3y'])
        self.assertGreaterEqual(self.r['moat']['score'], 4)
        self.assertEqual(self.r['management']['epsBeats'], 8)
        self.assertIn('Huang', self.r['management']['ceo']['name'])
        self.assertLessEqual(self.r['risk']['score'], 3)
        self.assertTrue(self.r['disclaimer'])

    def test_unprofitable_company_uses_price_to_sales(self):
        raw = nvda_like()
        for a in raw['annual']:
            a['operatingIncome'] = -1e9
            a['fcf'] = -1e9
            a['netIncome'] = -1e9
            a['eps'] = -0.1
            a['buybacks'] = 0
            a['dividends'] = 0
        raw['ttm'] = dict(revenue=303e9, operatingIncome=-1e9, fcf=-1e9)
        raw['forwardEps'] = raw['trailingEps'] = None
        r = v.analyse(raw, today=date(2026, 11, 17))
        self.assertEqual(r['phase']['phase'], 2)
        self.assertEqual(r['valuation']['multiple'], 'P/S')
        self.assertFalse(r['phase']['checks'][1]['yes'])

    def test_missing_pieces_do_not_crash(self):
        raw = nvda_like()
        raw.update(prices=[], forwardEps=None, trailingEps=None, officers=[], epsHistory=[], insiders=None, beta=None)
        r = v.analyse(raw, today=date(2026, 11, 17))
        self.assertIsNone(r['valuation']['score'])
        self.assertEqual(r['verdict']['headline'], 'Not enough history to judge the price')


HUANG = dict(id='NEWS2', title='Jensen Huang resigns as Nvidia CEO, Kress named interim chief', publisher='Wire', date='2026-11-12', summary='Board accepts resignation effective immediately.')


class NewsTests(unittest.TestCase):
    def flags(self, *titles, date_='2026-11-12'):
        return v.flag_news([dict(id=f'N{i}', title=t, date=date_, summary='') for i, t in enumerate(titles)], today=date(2026, 11, 17))

    def test_flags_the_kinds_of_news_that_matter(self):
        cases = {'Jensen Huang resigns as Nvidia CEO': 'leadership', 'Apple CEO steps down after 14 years': 'leadership', 'Company names new CEO': 'leadership',
                 'Colette Kress CFO to exit role next month': 'leadership', 'Regulators open investigation into chipmaker': 'legal', 'Firm sued over chip exports': 'legal',
                 'Retailer cuts full-year guidance': 'guidance', 'Analyst downgrades the stock': 'guidance', 'Lender files for bankruptcy': 'distress'}
        for title, cat in cases.items():
            f = self.flags(title)
            self.assertEqual([x['category'] for x in f], [cat], title)

    def test_ordinary_news_and_old_news_are_not_flagged(self):
        self.assertEqual(self.flags('Nvidia raises dividend', 'Shares exit bear market territory', 'New chip launches at trade show'), [])
        self.assertEqual(self.flags('Jensen Huang resigns as Nvidia CEO', date_='2026-09-01'), [])

    def test_leadership_news_caps_management_and_turns_the_verdict_cautious(self):
        raw = nvda_like()
        raw['news'] = raw['news'] + [HUANG]
        r = v.analyse(raw, today=date(2026, 11, 17))
        self.assertEqual([f['category'] for f in r['newsFlags']], ['leadership'])
        self.assertLessEqual(r['management']['score'], 2)
        self.assertTrue(r['management']['leadershipChange'])
        self.assertNotEqual(r['verdict']['tone'], 'buy')
        self.assertIn('check the news', r['verdict']['headline'])
        self.assertIn('resigns', r['verdict']['caveats'][0])
        self.assertEqual(len(r['summary']), 4)
        self.assertIn('read the news', r['summary'][3])

    def test_no_news_is_said_plainly(self):
        raw = nvda_like()
        raw['news'] = []
        r = v.analyse(raw, today=date(2026, 11, 17))
        self.assertEqual(r['newsFlags'], [])
        self.assertTrue(any('news check did not run' in c for c in r['verdict']['caveats']))

    def test_true_low_is_not_clipped(self):
        hist = [10.0] + [20, 22, 24] * 20 + [60.0]
        out = v.score_valuation(9, hist)
        self.assertEqual(out['low'], 10.0)
        self.assertEqual(out['high'], 60.0)


class ScoreNewsTests(unittest.TestCase):
    T = date(2026, 11, 17)

    def score(self, title, names=None, d='2026-11-12'):
        return v.score_news([dict(id='N1', title=title, date=d, summary='')], self.T, names)[0]

    def test_good_bad_neutral(self):
        self.assertEqual(self.score('Company raises full-year guidance')['tone'], 'good')
        self.assertEqual(self.score('Company cuts full-year guidance')['tone'], 'bad')
        self.assertEqual(self.score('Company opens new office')['tone'], 'neutral')
        self.assertEqual(self.score('Stock plunges in heavy trading')['severity'], 1)

    def test_bad_beats_good_in_one_headline(self):
        self.assertEqual(self.score('Record revenue, but CEO resigns')['tone'], 'bad')

    def test_other_companies_news_does_not_block(self):
        names = v.news_names('NVDA', 'NVIDIA Corporation', [dict(name='Mr. Jensen Huang', title='Founder, President & Chief Executive Officer')])
        self.assertIn('huang', names)
        self.assertTrue(self.score('Intel CEO resigns', names)['about'] is False)
        self.assertFalse(self.score('Intel CEO resigns', names)['material'])
        self.assertTrue(self.score('Jensen Huang resigns', names)['material'])
        self.assertTrue(self.score('Nvidia faces antitrust probe', names)['material'])

    def test_severity_one_and_old_news_do_not_block(self):
        self.assertFalse(self.score('Stock plunges')['material'])
        self.assertFalse(self.score('CEO resigns', d='2026-08-01')['material'])


class FetchNewsTests(unittest.TestCase):
    class TK:
        def __init__(self, get=None, news=None):
            self._get, self._news = get, news
        def get_news(self, count=20):
            if isinstance(self._get, Exception):
                raise self._get
            return self._get
        @property
        def news(self):
            return self._news

    def test_new_shape(self):
        item = {'id': 'x', 'content': {'title': 'CEO resigns', 'pubDate': '2026-11-12T10:00:00Z', 'provider': {'displayName': 'Wire'}, 'canonicalUrl': {'url': 'https://e.test'}, 'summary': '<p>Board</p>'}}
        out = v.fetch_news(self.TK(get=[item]))
        self.assertEqual((out[0]['id'], out[0]['date'], out[0]['publisher'], out[0]['summary']), ('NEWS1', '2026-11-12', 'Wire', 'Board'))

    def test_falls_back_and_records_why(self):
        problems = []
        old = {'title': 'Old shape', 'providerPublishTime': 1763000000, 'publisher': 'P', 'link': 'https://o.test'}
        out = v.fetch_news(self.TK(get=RuntimeError('boom'), news=[old]), problems=problems)
        self.assertEqual(out[0]['title'], 'Old shape')
        self.assertTrue(any('boom' in x for x in problems))

    def test_nothing_returns_empty_with_reasons(self):
        problems = []
        self.assertEqual(v.fetch_news(self.TK(get=[], news=[]), problems=problems), [])
        self.assertEqual(len(problems), 2)


class FileTests(unittest.TestCase):
    def test_writes_report_and_index_and_rejects_bad_symbols(self):
        with tempfile.TemporaryDirectory() as d, patch.object(v, 'HUB', Path(d)):
            r = v.run_symbol('nvda', fetcher=lambda s: nvda_like())
            self.assertEqual(r['symbol'], 'NVDA')
            self.assertEqual(json.loads((Path(d) / 'valuation' / 'NVDA.json').read_text())['phase']['phase'], 4)
            v.run_symbol('NVDA', fetcher=lambda s: nvda_like())
            self.assertEqual(len(json.loads((Path(d) / 'valuation' / 'index.json').read_text())), 1)
            for bad in ('../x', 'a b', '', 'X' * 30, 'NV;DA'):
                with self.assertRaises(ValueError):
                    v.run_symbol(bad, fetcher=lambda s: nvda_like())
            with self.assertRaises(ValueError):
                v.run_symbol('TINY', fetcher=lambda s: dict(nvda_like(), annual=[]))


if __name__ == '__main__':
    unittest.main()
