import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from datetime import date,timedelta
import hub_felix_scanner as s

def bars():
 return [{'time':str(date(2024,1,1)+timedelta(days=i)),'open':100,'high':102,'low':98,'close':100,'volume':1000} for i in range(230)]
class ScannerTests(unittest.TestCase):
 def test_breakout_uses_prior_window_and_volume(self):
  b=bars();b[-1].update(open=102,high=106,low=101,close=105,volume=2000);r=s.features(b)
  json.dumps(r,allow_nan=False);self.assertEqual(r['rangeHigh'],102);self.assertTrue(r['breakout']);self.assertTrue(r['volumeConfirmed']);self.assertIn('horizontal_base',r['matches'])
 def test_no_breakout_is_watch(self):self.assertEqual(s.features(bars())['state'],'watch')
 def test_missing_volume_does_not_invent_confirmation(self):
  b=bars();b[-1]['volume']=None;r=s.features(b);self.assertIsNone(r['features']['relativeVolume']);self.assertFalse(r['volumeConfirmed'])
 def test_duplicate_and_bad_ohlc_rejected(self):
  b=bars();b[-1]['time']=b[-2]['time']
  with self.assertRaises(ValueError):s.features(b)
  b=bars();b[-1]['low']=103
  with self.assertRaises(ValueError):s.features(b)
 def test_short_history_rejected(self):
  with self.assertRaises(ValueError):s.features(bars()[:200])
 def test_risk_limited_notional_and_zero_invalid(self):
  result=s.features(bars());r=s.risk_example(result,10000);self.assertLessEqual(r['notionalGBP'],500);self.assertLessEqual(r['plannedLossGBP'],50)
  with self.assertRaises(ValueError):s.risk_example(result,0)
 def test_no_model_is_honest_and_train_requires_labels(self):
  with tempfile.TemporaryDirectory() as d,patch.object(s,'ROOT',Path(d)):
   self.assertEqual(s.predict(s.features(bars())['features'])['status'],'untrained')
   with self.assertRaises(ValueError):s.train()
 def test_unknown_news_source_or_sentiment_rejected(self):
  for source,sentiment in [('INVENTED','positive'),('N1','BUY')]:
   with self.assertRaises(ValueError):s.validate_news(json.dumps({'summary':'test','unknowns':[],'items':[{'sourceId':source,'sentiment':sentiment,'relevance':'company','reason':'test'}]}),{'N1'})
 def test_no_matching_news_never_calls_provider(self):
  with patch.object(s,'read',return_value={'symbol':'RGTI','name':'Rigetti'}),patch.object(s,'news_read',return_value={'status':'not_requested'}),patch.object(s.feeds,'cached',return_value={'items':[]}),patch.object(s.research,'provider') as provider:
   self.assertEqual(s.news_start('x')['status'],'no_matching_news');provider.assert_not_called()
 def test_completed_news_is_archived_without_real_provider(self):
  from contextlib import nullcontext
  from datetime import datetime,timezone,timedelta
  from types import SimpleNamespace
  response={'summary':'Limited evidence','unknowns':['Full article unavailable'],'items':[{'sourceId':'N1','sentiment':'mixed','relevance':'company','reason':'Headline suggests conflicting implications'}]}
  provider=SimpleNamespace(Budget=lambda **kwargs:nullcontext(),completion=lambda *args,**kwargs:{'usage_tokens':42,'content':json.dumps(response)})
  job={'scanId':'a'*64,'symbol':'TEST','companyName':'Test','createdAt':'2026-11-09T12:00:00Z','sources':[{'id':'N1','title':'Test company update','url':'https://example.com/news','publishedAt':'2026-11-09T12:00:00Z','publisher':'Example'}]}
  with tempfile.TemporaryDirectory() as d,patch.object(s,'ROOT',Path(d)),patch.object(s.research,'provider',return_value=provider),patch.object(s.research,'config',return_value=({},datetime.now(timezone.utc)+timedelta(days=1))),patch.object(s.research,'usage',return_value={'todayAccountedTokens':0}),patch.object(s.archive,'record_job') as archived:
   s.NEWS_LOCK.acquire();s.news_run(job)
   saved=json.loads((Path(d)/'news'/('a'*64+'.json')).read_text())
   self.assertEqual(saved['status'],'complete');self.assertEqual(saved['tokens'],42);self.assertEqual(archived.call_args.args[0]['stages'][0]['result']['evidence_labels'][0]['sentiment'],'mixed')
 def test_failed_or_completed_news_is_not_paid_again(self):
  with patch.object(s,'read',return_value={}),patch.object(s,'news_read',return_value={'status':'error'}),patch.object(s.research,'provider') as provider:
   self.assertEqual(s.news_start('x')['status'],'error');provider.assert_not_called()
if __name__=='__main__':unittest.main()
