import unittest
from datetime import datetime,timezone
from backtest_felix_patterns import simulate,FX,prepare,metrics
from test_felix_scanner import bars

def fixture(opens=(100,105,110),lows=(99,104,109),stop=90):
    data=[]
    for i,(o,l) in enumerate(zip(opens,lows)):
        day=f'2020-01-0{i+2}';ts=int(datetime.fromisoformat(day+'T14:30:00+00:00').timestamp())
        data.append({'time':day,'openTS':ts,'closeTS':ts+6*3600,'open':o,'low':l,'high':o+2,'close':o+1,'volume':2000})
    return {'currency':'USD','bars':data,'signals':{0:{'stop':stop,'score':80,'patterns':['horizontal_base'],'signalDate':data[0]['time'],'signalTS':data[0]['closeTS']}},'below':{1:True}}

class BacktestTests(unittest.TestCase):
    def test_signal_fills_next_open_and_ma_exit_next_open(self):
        r=simulate({'TEST':fixture()},FX({'bars':[]}),start='2020-01-01');t=r['trades'][0]
        self.assertEqual(t['entryUSD'],105);self.assertEqual(t['exitUSD'],110);self.assertEqual(t['entryDate'],'2020-01-03');self.assertGreater(t['entryTS'],fixture()['signals'][0]['signalTS'])
    def test_entry_day_intraday_stop_costs_and_no_worse_than_open(self):
        r=simulate({'TEST':fixture(lows=(99,85,109))},FX({'bars':[]}),start='2020-01-01');t=r['trades'][0]
        self.assertEqual(t['exitUSD'],90);self.assertEqual(t['entryDate'],t['exitDate']);self.assertGreater(t['exitTS'],t['entryTS']);self.assertLess(t['netPnL'],0)
    def test_adverse_gap_stop_uses_worse_open(self):
        a=fixture(opens=(100,105,80),lows=(99,100,79));a['below']={}
        t=simulate({'TEST':a},FX({'bars':[]}),start='2020-01-01')['trades'][0];self.assertEqual(t['exitUSD'],80);self.assertEqual(t['exitReason'],'gap_stop')
    def test_open_below_stop_rejects_entry(self):
        a=fixture(stop=106);r=simulate({'TEST':a},FX({'bars':[]}),start='2020-01-01');self.assertFalse(r['trades']);self.assertEqual(r['blocked']['gap_invalidated_entry'],1)
    def test_cost_degradation_on_identical_single_trade(self):
        low=simulate({'TEST':fixture()},FX({'bars':[]}),cost=.0005,start='2020-01-01');high=simulate({'TEST':fixture()},FX({'bars':[]}),cost=.002,start='2020-01-01');self.assertGreater(low['daily'][-1][1],high['daily'][-1][1])
    def test_cash_and_gross_caps_for_simultaneous_entries(self):
        r=simulate({f'S{i}':fixture() for i in range(20)},FX({'bars':[]}),start='2020-01-01')
        entries=[t for t in r['trades']];self.assertLessEqual(sum(t['entryValue'] for t in entries),50000);self.assertTrue(all(t['entryValue']<=5000 for t in entries));self.assertTrue(all(v>0 for _,v in r['daily']))
    def test_fx_not_available_before_36_hour_lag(self):
        fx=FX({'bars':[{'openTS':0,'close':1.25}]});self.assertIsNone(fx.factor('GBP',35*3600));self.assertEqual(fx.factor('GBp',36*3600),.0125);self.assertIsNone(fx.factor('EUR',36*3600))
    def test_future_signal_is_rejected(self):
        a=fixture();a['signals'][0]['signalTS']=a['bars'][1]['openTS']
        with self.assertRaises(AssertionError):simulate({'TEST':a},FX({'bars':[]}),start='2020-01-01')
    def test_prefix_signal_unaffected_by_future_bars(self):
        b=bars();b[-1].update(open=102,high=106,low=101,close=105,volume=2000)
        for i,x in enumerate(b):x.update(openTS=i*86400,closeTS=i*86400+30000)
        a=prepare({'bars':b})['signals'];future={**b[-1],'time':'2025-01-01','openTS':999999999,'closeTS':999999999+30000,'close':1000,'high':1001}
        later=prepare({'bars':b+[future]})['signals'];self.assertIn(229,a);self.assertEqual(a[229],later[229])
    def test_flat_nav_does_not_invent_sharpe(self):
        result=metrics([('2020-01-01',100000),('2021-01-01',100000)]);self.assertIsNone(result['Sharpe']);self.assertEqual(result['maxDD'],0)
if __name__=='__main__':unittest.main()
