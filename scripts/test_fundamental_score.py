import unittest
from hub_fundamental_score import score

def statements():
    def table(rows):return {'periods':['2025-12-31','2024-12-31'],'rows':[{'label':k,'values':v} for k,v in rows.items()]}
    return {'financialCurrency':'USD','fetchedAt':'2026-11-09T12:00:00Z','sourceUrl':'https://example.com', 'tables':{
        'income':table({'Total Revenue':[100,80],'Gross Profit':[65,50],'Operating Income':[25,20],'EBIT':[25,20],'Net Income':[20,15],'Diluted EPS':[2,1.5],'Interest Expense':[2,2]}),
        'balance':table({'Total Assets':[200,180],'Current Liabilities':[100,90],'Total Debt':[10,10],'Stockholders Equity':[80,70]}),
        'cash':table({'Free Cash Flow':[25,20]})}}

class ScoreTests(unittest.TestCase):
    def test_normalization_and_explicit_coverage(self):
        s=score(statements(),20,'USD');self.assertEqual(s['score'],100);self.assertEqual(s['available'],80)
        self.assertEqual(s['pillars'][-1]['status'],'unavailable');self.assertEqual(s['pillars'][-2]['status'],'unavailable')
    def test_negative_observation_is_counted_zero_not_missing(self):
        d=statements();d['tables']['cash']['rows'][0]['values'][0]=-5
        s=score(d,20,'USD');self.assertEqual(s['available'],80);self.assertEqual(s['pillars'][2]['earned'],0);self.assertLess(s['score'],100)
    def test_currency_mismatch_and_negative_eps_withhold_pe(self):
        self.assertIsNone(score(statements(),20,'GBP')['metrics']['annualPE'])
        d=statements();d['tables']['income']['rows'][5]['values'][0]=-1
        self.assertIsNone(score(d,20,'USD')['metrics']['annualPE'])
    def test_unaligned_statements_do_not_form_cross_period_ratios(self):
        d=statements();d['tables']['cash']['periods'][0]='2024-12-31'
        s=score(d,20,'USD');self.assertFalse(s['periodsAligned']);self.assertIsNone(s['metrics']['cashConversion']);self.assertIsNone(s['metrics']['roce'])
    def test_missing_data_never_scores_perfectly(self):
        self.assertIsNone(score({'tables':{}})['score'])
    def test_nonfinite_inputs_excluded(self):
        d=statements();d['tables']['income']['rows'][1]['values'][0]=float('nan')
        s=score(d,20,'USD');self.assertIsNone(s['metrics']['grossMargin']);self.assertEqual(s['available'],70)
    def test_nonadjacent_annual_growth_withheld(self):
        d=statements();d['tables']['income']['periods'][1]='2022-12-31'
        self.assertIsNone(score(d,20,'USD')['metrics']['revenueGrowth'])
if __name__=='__main__':unittest.main()
