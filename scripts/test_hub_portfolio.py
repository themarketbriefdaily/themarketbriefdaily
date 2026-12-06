import unittest
from datetime import datetime,timezone
from unittest.mock import patch
import hub_portfolio as p
import hub_market_data as m

class PortfolioTests(unittest.TestCase):
 def test_minimum_summary_excludes_private_account_data(self):
  data=p.validate({'holdings':[{'symbol':'AAPL','name':'Apple Inc','weight':100,'quantity':12,'account':'private'}],'balance':1000})
  self.assertNotIn('quantity',data['holdings'][0]);self.assertNotIn('account',data['holdings'][0]);self.assertNotIn('balance',data)
 def test_weights_must_be_complete_and_finite(self):
  for weight in [float('nan'),float('inf'),-1,0,110,'100']:
   with self.assertRaises(ValueError):p.validate({'holdings':[{'symbol':'AAPL','name':'Apple','weight':weight}]})
 def test_one_minute_bar_is_not_used_before_close(self):
  now=int(datetime(2026,11,8,12,tzinfo=timezone.utc).timestamp())
  data={'chart':{'result':[{'meta':{'regularMarketPrice':10,'regularMarketTime':now,'currency':'USD'},'timestamp':[now-120,now-60,now-30],
    'indicators':{'quote':[{'open':[9,9,9],'high':[11,11,11],'low':[8,8,8],'close':[10,10,10],'volume':[1,2,3]}]}}]}}
  bars=m.parse_chart(data,'TEST',now=now,interval='1m')['history'];self.assertEqual([b['time'] for b in bars],[now-120,now-60])
 def test_each_interval_uses_its_actual_duration(self):
  self.assertEqual(m.INTERVALS['1m'],(60,'5d'));self.assertEqual(m.INTERVALS['5m'][0],300)
  with self.assertRaises(ValueError):m.asset('TEST','1s')

if __name__=='__main__':unittest.main()
