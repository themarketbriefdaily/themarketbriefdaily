import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import hub_archive as a
import hub_research as r

class ArchiveTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  p=patch.object(a,'RUNTIME',Path(self.tmp.name));p.start();self.addCleanup(p.stop)
 def item(self):return {'title':'Microsoft beats profit estimates','url':'https://example.org/story?utm_source=x','publishedAt':'2026-01-01T12:00:00+00:00','source':'Test publisher'}
 def test_dedup_corrections_and_ticker_relevance(self):
  item=self.item();a.ingest_news([item,item],'MSFT','Microsoft Corporation')
  data=a.browse('MSFT');self.assertEqual(data['counts']['versions'],1);self.assertEqual(data['items'][0]['content_scope'],'headline_only')
  self.assertEqual(data['items'][0]['sentiments'][0]['sentiment'],'positive')
  self.assertNotEqual(data['items'][0]['first_seen_at'],item['publishedAt'])
  self.assertEqual(a.browse('LLOY.L')['items'],[])
  item['title']='Correction: Microsoft misses profit estimates';a.ingest_news([item],'MSFT')
  self.assertEqual(a.browse()['counts']['documents'],1);self.assertEqual(a.browse()['counts']['versions'],2)
 def test_context_does_not_tag_unrelated_news(self):
  a.ingest_news([{'**':'','title':'Oil markets await central banks','url':'https://example.org/macro'}],'MSFT','Microsoft')
  self.assertFalse(a.browse('MSFT')['items']);self.assertEqual(a.browse()['counts']['versions'],1)
 def test_rule_uncertainty_and_ambiguity(self):
  self.assertEqual(a.headline_sentiment('Company publishes results'),'unclassified')
  self.assertEqual(a.headline_sentiment('Profits beat estimates but shares plunge'),'mixed')
  self.assertFalse(a.matches('It is a new day','A'))
 def test_snapshot_links_labels_and_history(self):
  job={'id':'abc','symbol':'MSFT','status':'complete','evidence':{'companyName':'Microsoft','sources':[{'id':'NEWS1',**self.item()}]},'stages':[{'role':'scout','result':{'evidence_labels':[{'source_id':'NEWS1','sentiment':'mixed','relevance':'company','rationale':'Costs also rose.'}]}}]}
  a.record_job(job);a.record_job(job);data=a.browse('MSFT','mixed')
  self.assertEqual(data['counts']['run_versions'],1);self.assertEqual(data['counts']['runs'],1)
  self.assertTrue(any(s['method']=='glm_source_assessment' for s in data['items'][0]['sentiments']))
 def test_snapshot_sqlite_consistency(self):
  a.ingest_news([self.item()]);import sqlite3
  from contextlib import closing
  with a.connect() as source,closing(sqlite3.connect(Path(self.tmp.name)/'copy.sqlite')) as dest:source.backup(dest)
  with closing(sqlite3.connect(Path(self.tmp.name)/'copy.sqlite')) as con:self.assertEqual(con.execute('PRAGMA integrity_check').fetchone()[0],'ok')
 def test_filter_and_url_validation(self):
  for url in ['http://example.org','https://user:pass@example.org','file:///etc/passwd']:
   with self.assertRaises(ValueError):a.canonical(url)
  with self.assertRaises(ValueError):a.browse(sentiment="bad' OR 1=1")
  with self.assertRaises(ValueError):a.browse(after='not-a-date')
 def test_model_labels_cannot_invent_sources(self):
  data={'summary':'Test','stance':'watchlist',**{k:[] for k in ['positives','risks','unknowns','catalysts','monitoring']},'source_ids':['PRICE'],'evidence_labels':[{'source_id':'FAKE','sentiment':'positive','relevance':'company','rationale':'x'}]}
  with self.assertRaises(ValueError):r.validate_response(json.dumps(data),{'PRICE'})
 def test_analyst_research_is_in_prompt_for_every_worker(self):
  from datetime import datetime,timezone,timedelta
  prompts=[]
  class Budget:
   def __init__(self,**kwargs):pass
   def __enter__(self):return self
   def __exit__(self,*args):pass
  result={'summary':'Consensus is an opinion [ANALYSTS]','stance':'watchlist',**{k:[] for k in ['positives','risks','unknowns','catalysts','monitoring']},'source_ids':['ANALYSTS']}
  def completion(messages,**kw):prompts.append(messages);return {'content':json.dumps(result),'usage_tokens':1}
  fake=type('Provider',(),{'Budget':Budget,'completion':staticmethod(completion)})
  bundle={'hasReviewedFinancials':True,'sources':[{'id':'ANALYSTS','title':'Consensus','url':'https://example.org/analysis','data':{'targets':{'mean':100}}}]}
  with patch.object(r,'RUNTIME',Path(self.tmp.name)/'jobs-runtime'),patch.object(r,'provider',return_value=fake),patch.object(r,'config',return_value=({},datetime.now(timezone.utc)+timedelta(days=1))),patch.object(r,'evidence',return_value=bundle):
   job={'id':'a'*32,'symbol':'MSFT','horizon':'3–5 years','stages':[],'tokens':0};r.RUN_LOCK.acquire();r.run_job(job)
  self.assertEqual(job['status'],'complete');self.assertEqual(len(prompts),4)
  self.assertTrue(all('ANALYSTS' in messages[0]['content'] and 'ANALYSTS' in messages[1]['content'] for messages in prompts))
  self.assertEqual(a.browse()['counts']['runs'],1)

if __name__=='__main__':unittest.main()
