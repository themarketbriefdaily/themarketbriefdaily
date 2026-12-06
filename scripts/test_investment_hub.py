"""Offline research, quote-integrity, broker scope and request-isolation checks."""
import copy,json,tempfile,unittest
from pathlib import Path
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
import hub_market_data as m
import hub_research as r
import hub_brokers as b

def payload():
    stamp=int(datetime(2026,11,8,12,tzinfo=timezone.utc).timestamp())
    return {'chart':{'result':[{'meta':{'regularMarketPrice':110,'regularMarketTime':stamp,'currency':'USD','instrumentType':'CRYPTOCURRENCY','exchangeTimezoneName':'UTC'},
        'timestamp':[stamp-86400,stamp], 'indicators':{'quote':[{'open':[98,104],'high':[105,112],'low':[95,100],'close':[102,110],'volume':[12,15]}]}}]}}

class DataTests(unittest.TestCase):
    def test_current_crypto_daily_bar_is_not_closed(self):
        p=payload();value=m.parse_chart(p,'BTC-USD',now=p['chart']['result'][0]['meta']['regularMarketTime'])
        self.assertEqual(len(value['history']),1);self.assertAlmostEqual(value['changePercent'],(110/102-1)*100)
    def test_bad_ohlc_and_duplicate_dates_are_rejected(self):
        p=payload();a=p['chart']['result'][0];a['timestamp']=[a['timestamp'][0]]*2;a['indicators']['quote'][0]['high'][0]=90
        value=m.parse_chart(p,'BTC-USD',now=a['meta']['regularMarketTime']);self.assertEqual(value['rejectedBars'],1);self.assertEqual(len(value['history']),1)
        a['indicators']['quote'][0]['high'][0]=105
        self.assertEqual(m.parse_chart(p,'BTC-USD',now=a['meta']['regularMarketTime'])['rejectedBars'],1)
    def test_symbol_cannot_be_url_or_traversal(self):
        for value in ['https://example.com','../env','AAPL?x=1','AAPL/SECRET','AAPL\n',None]:
            with self.assertRaises(ValueError):m.validate_symbol(value)
    def test_failed_refresh_does_not_retimestamp_source(self):
        key=('TEST','1d');m.CACHE[key]={'history':[],'price':3,'fetchedAt':'original','_at':0,'stale':False}
        try:
            with patch.object(m.feeds,'read_url',side_effect=RuntimeError()):value=m.asset('TEST')
            self.assertTrue(value['stale']);self.assertEqual(value['fetchedAt'],'original')
        finally:m.CACHE.pop(key,None)
    def test_unavailable_asset_never_becomes_zero(self):
        with patch.object(m.feeds,'read_url',side_effect=RuntimeError()):value=m.asset('MISSING')
        self.assertNotIn('price',value);self.assertTrue(value['stale'])

class ResearchTests(unittest.TestCase):
    def setUp(self):
        archive_patch=patch.object(r.archive,'record_job');archive_patch.start();self.addCleanup(archive_patch.stop)
    def valid(self):return {'summary':'Evidence [PRICE]','stance':'watchlist','positives':[],'risks':[],'unknowns':[],'catalysts':[],'monitoring':[],'source_ids':['PRICE']}
    def test_unknown_or_missing_sources_cannot_pass(self):
        value=self.valid();value['source_ids']=['INVENTED']
        with self.assertRaises(ValueError):r.validate_response(json.dumps(value),{'PRICE'})
    def test_arbitrary_action_fields_do_not_create_execution(self):
        value=self.valid();value['stance']='execute_buy'
        with self.assertRaises(ValueError):r.validate_response(json.dumps(value),{'PRICE'})
    def test_existing_request_reuses_job_without_a_provider_call(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(r,'RUNTIME',Path(tmp)):
            job={'id':'a'*32,'symbol':'LLOY.L','horizon':'3–5 years','status':'running'};r.save_job(job)
            with patch.object(r,'provider',side_effect=AssertionError('must not call provider')):
                self.assertEqual(r.start('LLOY.L','3–5 years','a'*32),job)
    def test_recent_completed_review_is_reused(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(r,'RUNTIME',Path(tmp)),patch.object(r,'status',return_value={'enabled':True}):
            job={'id':'a'*32,'pipelineVersion':2,'symbol':'LLOY.L','horizon':'3–5 years','status':'complete','finishedAt':datetime.now(timezone.utc).isoformat()};r.save_job(job)
            with patch.object(r,'provider',side_effect=AssertionError('must not call provider')):
                self.assertTrue(r.start('LLOY.L','3–5 years','b'*32)['cached'])
    def test_expiry_blocks_paid_work(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(r,'RUNTIME',Path(tmp)),patch.object(r,'status',return_value={'enabled':False}):
            with self.assertRaises(RuntimeError):r.start('LLOY.L','3–5 years','a'*32)
    def test_failure_stops_chain_and_preserves_completed_stages(self):
        module=type('Fake',(),{})()
        class Budget:
            def __init__(self,**kw):pass
            def __enter__(self):return self
            def __exit__(self,*a):pass
        module.Budget=Budget
        value=self.valid();calls=[]
        def completion(*a,**kw):
            calls.append(kw['agent_name'])
            if len(calls)>1:raise RuntimeError('Provider timeout; reservation retained')
            return {'content':json.dumps(value),'usage_tokens':42}
        module.completion=completion
        with tempfile.TemporaryDirectory() as tmp,patch.object(r,'RUNTIME',Path(tmp)),patch.object(r,'provider',return_value=module),patch.object(r,'config',return_value=({},datetime.now(timezone.utc)+timedelta(days=1))),patch.object(r,'evidence',return_value={'hasReviewedFinancials':True,'sources':[{'id':'PRICE'}]}):
            job={'id':'c'*32,'symbol':'LLOY.L','horizon':'3–5 years','stages':[],'tokens':0};r.RUN_LOCK.acquire();r.run_job(job)
            self.assertEqual(job['status'],'error');self.assertEqual(job['tokens'],42);self.assertEqual(len(calls),2);self.assertFalse(r.RUN_LOCK.locked())

class BrokerTests(unittest.TestCase):
    def test_no_trading_endpoint_can_be_requested(self):
        for path in ['/equity/orders/market','/equity/orders','/equity/account/cash','https://other.example']:
            with self.assertRaises(ValueError):b.t212_get(path,'fake','fake')
    def test_account_values_do_not_confuse_prices_with_currency_or_lots(self):
        summary={'currency':'GBP','totalValue':120,'investments':{'unrealizedProfitLoss':20},'cash':{'availableToTrade':10}}
        positions=[{'instrument':{'ticker':'AAPL_US_EQ','currency':'USD','name':'Apple'},'quantity':2,'currentPrice':180,'averagePricePaid':150,'walletImpact':{'currency':'GBP','currentValue':110,'unrealizedProfitLoss':20}}]
        with patch.object(b,'t212_get',side_effect=[summary,positions]):value=b.t212_snapshot('Test','fake','fake','live')
        self.assertTrue(value['connected']);self.assertEqual(value['equity'],120);self.assertEqual(value['positions'][0]['currentPrice'],180);self.assertEqual(value['positions'][0]['marketValue'],110);self.assertEqual(value['positions'][0]['priceCurrency'],'USD');self.assertEqual(value['positions'][0]['quantityUnit'],'shares')

if __name__=='__main__':unittest.main()
