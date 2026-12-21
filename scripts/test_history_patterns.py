import copy, math, unittest
from datetime import date,timedelta
from hub_history_patterns import detect, entry_assessment

def wave(n=260):
    out=[]
    for i in range(n):
        v=100+5*math.sin(i*math.pi/12)
        out.append({'time':str(date(2025,1,1)+timedelta(days=i)), 'open':v-.2,'high':v+.5,'low':v-.5,'close':v,'volume':1000})
    return out

class HistoryTests(unittest.TestCase):
    def test_long_formation_not_limited_to_40_or_200(self):
        d=detect(wave(320));p=d['selected']
        self.assertGreater(p['barCount'],200);self.assertGreaterEqual(p['swingCount'],5)
        self.assertEqual(d['barsSearched'],320)
    def test_sideways_without_repeated_swings_is_not_heartbeat(self):
        b=wave()
        for x in b:x.update(open=100,high=101,low=99,close=100)
        self.assertEqual(detect(b)['formations'],[])
    def test_monotonic_trend_not_repeated_swings(self):
        b=wave()
        for i,x in enumerate(b):x.update(open=100+i,close=100+i,low=99+i,high=101+i)
        self.assertEqual(detect(b)['formations'],[])
    def test_old_pattern_outside_latest_40_still_found(self):
        b=wave(260)
        for i in range(170,260):
            v=110+(i-170)*2;b[i].update(open=v,close=v,high=v+.5,low=v-.5)
        d=detect(b);self.assertTrue(any(p['endIndex']<170 for p in d['formations']))
        self.assertNotEqual(entry_assessment(b,d)['state'],'entry_ready')
    def test_entry_requires_breakout_volume_and_not_chasing(self):
        b=wave();b[-1].update(open=105,high=106.5,low=104.8,close=106,volume=2000)
        d=detect(b);self.assertEqual(entry_assessment(b,d)['state'],'entry_ready')
        b[-1]['volume']=None;self.assertNotEqual(entry_assessment(b,detect(b))['state'],'entry_ready')
        b[-1].update(close=110,high=111,volume=2000)
        self.assertNotEqual(entry_assessment(b,detect(b))['state'],'entry_ready')
    def test_stale_data_never_entry_or_watch(self):
        b=wave();b[-1].update(open=105,high=106.5,low=104.8,close=106,volume=2000)
        self.assertEqual(entry_assessment(b,detect(b),'quote_old')['state'],'blocked')
    def test_prefix_recognition_never_uses_unconfirmed_pivots(self):
        b=wave(320);before=detect(b[:220]);detect(b)
        self.assertEqual(before,detect(b[:220]))
        for p in before['formations']:
            for q in p['pivots']:self.assertLessEqual(q['confirmedAt'],p['recognizedAt'])
    def test_duplicate_history_rejected(self):
        b=wave();b[-1]['time']=b[-2]['time']
        with self.assertRaises(ValueError):detect(b)
    def test_input_unchanged(self):
        b=wave();original=copy.deepcopy(b);detect(b);self.assertEqual(b,original)

if __name__=='__main__':unittest.main()
