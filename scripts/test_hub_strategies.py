import unittest,tempfile,sys,importlib.util
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import hub_paper_books as p
import hub_options_research as o
import hub_copy_research as c

class StrategyTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.runtime=patch.object(p,'RUNTIME',Path(self.temp.name));self.runtime.start()
 def tearDown(self):self.runtime.stop();self.temp.cleanup()
 def test_capital_is_isolated_and_invalid_values_rejected(self):
  p.initialize('copy-felix',500);p.initialize('copy-financial-education',200)
  self.assertEqual(p.view('copy-felix')['cash'],500);self.assertEqual(p.view('copy-financial-education')['cash'],200)
  for v in [-1,float('nan'),float('inf'),True]:
   with self.assertRaises(ValueError):p.initialize('copy-felix',v)
 def test_queue_idempotent_no_short_or_options_path(self):
  p.initialize('copy-felix',500)
  p.queue('copy-felix','abc','AAPL','BUY',90);p.queue('copy-felix','abc','AAPL','BUY',90)
  self.assertEqual(len(p.view('copy-felix')['orders']),1)
  with self.assertRaises(ValueError):p.queue('options-ai','x','SPY','BUY',90)
 def test_capital_cannot_reset_after_fill(self):
  p.initialize('copy-felix',500)
  with closing(p.connect()) as con:con.execute("INSERT INTO fills VALUES ('a','copy-felix','AAPL','BUY',1,100,1,'2026-11-08T12:00:00Z')");con.commit()
  with self.assertRaises(ValueError):p.initialize('copy-felix',1000)
 def test_defined_loss_and_bad_option_payoffs(self):
  self.assertAlmostEqual(o.payoff(100,105,2)['maxLossUSD'],202.6)
  self.assertAlmostEqual(o.payoff(105,100,2,'put')['maxProfitUSD'],297.4)
  for args in [(100,105,6),(105,100,2),(100,105,-1)]:
   with self.assertRaises(ValueError):o.payoff(*args)
 def test_unassigned_options_scan_stays_cash(self):
  with patch.object(o,'PATH',Path(self.temp.name)/'scan.json'):
   data=o.scan();self.assertEqual(data['status'],'hold_cash');self.assertIsNone(data['candidate'])
 def test_paper_order_cannot_fill_without_future_bar(self):
  p.initialize('copy-felix',500);p.queue('copy-felix','abc','AAPL','BUY',90)
  with patch.object(p.market,'asset',return_value={'history':[],'stale':True}):p.step('copy-felix')
  self.assertEqual(p.view('copy-felix')['cash'],500);self.assertEqual(p.view('copy-felix')['orders'][0]['status'],'pending')

 def test_felix_scanner_paper_book_is_retired_and_queues_nothing(self):
  import hub_equity_screener as sc
  p.initialize('felix-scanner',1000)
  rows=[{'symbol':'WPM','eligibleForRanking':True,'lastBar':'2026-11-13','distance200':.12,'entryResearch':{'state':'entry_ready','invalidation':80.0}}]
  self.assertEqual(sc.paper_daily(rows)['status'],'retired')
  self.assertEqual(p.view('felix-scanner')['orders'],[])
 def test_retired_scanner_cannot_be_funded_and_gotobi_is_paper(self):
  import hub_strategy_manager as m
  with self.assertRaises(ValueError):m.configure('felix-scanner',500)
  modes={r['id']:r['mode'] for r in m.REGISTRY}
  self.assertEqual(modes['felix-scanner'],'retired');self.assertEqual(modes['gotobi-usdjpy'],'paper')

if __name__=='__main__':unittest.main()
