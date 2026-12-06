"""Feed parser, caching and degradation checks; no provider requests."""
import unittest
from unittest.mock import patch
import serve_market_site as m
class FeedTests(unittest.TestCase):
 def setUp(self):m.CACHE.clear()
 def test_headlines_validate_links_dates_and_duplicates(self):
  raw=b'''<rss><channel><item><title>Market &amp; rates</title><link>https://www.bbc.com/news/business/a</link><pubDate>Sat, 31 Oct 2026 20:00:00 GMT</pubDate></item><item><title>Market &amp; rates</title><link>https://www.bbc.com/news/business/a</link><pubDate>Sat, 31 Oct 2026 20:00:00 GMT</pubDate></item><item><title>Bad host</title><link>https://evilbbc.com/a</link><pubDate>Sat, 31 Oct 2026 20:00:00 GMT</pubDate></item></channel></rss>'''
  items=m.parse_news(raw);self.assertEqual(len(items),1);self.assertEqual(items[0]['title'],'Market & rates');self.assertTrue(items[0]['publishedAt'].endswith('+00:00'))
 def test_cached_result_does_not_refetch(self):
  with patch.object(m,'fetch_quotes',return_value={'items':[{'price':12}]} ) as fetch:
   self.assertFalse(m.cached('quotes')['stale']);m.cached('quotes');self.assertEqual(fetch.call_count,1)
 def test_failed_refresh_preserves_original_availability(self):
  m.CACHE['quotes']={'items':[{'price':12}],'fetchedAt':'2026-10-31T20:00:00+00:00','stale':False,'_at':0}
  with patch.object(m,'fetch_quotes',side_effect=RuntimeError()):
   result=m.cached('quotes');self.assertTrue(result['stale']);self.assertEqual(result['fetchedAt'],'2026-10-31T20:00:00+00:00');self.assertEqual(result['items'][0]['price'],12)
 def test_initial_failure_has_no_synthetic_values(self):
  with patch.object(m,'fetch_news',side_effect=RuntimeError()):
   result=m.cached('news');self.assertEqual(result['items'],[]);self.assertIsNone(result['fetchedAt']);self.assertTrue(result['stale'])
 def test_invalid_quote_is_not_replaced_with_zero(self):
  with patch.object(m,'read_url',return_value=b'{"chart":{"result":[{"meta":{"regularMarketPrice":null}}]}}'):
   result=m.quote_item(('AAPL','APPLE'));self.assertNotIn('price',result);self.assertIn('error',result)
 def test_financial_sources_are_isolated_and_attributed(self):
  source=m.NEWS_FEEDS[0]
  raw=b'''<rss><channel><item><title><![CDATA[<b>Bank</b> &amp; earnings]]></title><link>https://www.cnbc.com/markets/story</link><pubDate>Sat, 31 Oct 2026 20:00:00 GMT</pubDate></item><item><title>Wrong publisher</title><link>https://evilcnbc.com/story</link><pubDate>Sat, 31 Oct 2026 20:00:00 GMT</pubDate></item></channel></rss>'''
  items=m.parse_news(raw,source);self.assertEqual(len(items),1);self.assertEqual(items[0]['title'],'Bank & earnings');self.assertEqual(items[0]['source'],'CNBC Finance')
 def test_one_failed_publisher_does_not_hide_healthy_news(self):
  def response(source):
   if source['name']=='MarketWatch':return {'name':source['name'],'available':False,'items':[]}
   return {'name':source['name'],'available':True,'items':[{'title':source['name']+' headline','source':source['name'],'publishedAt':'2026-10-31T20:00:00+00:00'}]}
  with patch.object(m,'news_source',side_effect=response):
   result=m.fetch_news();self.assertTrue(result['partial']);self.assertEqual(len(result['items']),2);self.assertEqual(len(result['sources']),3)
 def test_news_duplicate_across_publishers_only_appears_once(self):
  with patch.object(m,'news_source',side_effect=lambda source:{'name':source['name'],'available':True,'items':[{'title':'Same headline','source':source['name']}]}):
   self.assertEqual(len(m.fetch_news()['items']),1)
 def test_all_news_providers_fail_without_invented_headlines(self):
  with patch.object(m,'news_source',side_effect=lambda source:{'name':source['name'],'available':False,'items':[]}):
   with self.assertRaises(RuntimeError):m.fetch_news()
if __name__=='__main__':unittest.main()
