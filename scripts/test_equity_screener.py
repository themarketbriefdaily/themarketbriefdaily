import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
import hub_equity_screener as screen
import hub_felix_scanner as scanner
from test_felix_scanner import bars

def snapshot():
    return {**scanner.features(bars()),'id':'a'*64,'symbol':'TEST','name':'Example','currency':'USD','chart':bars(),'retrievedAt':'2026-11-09T12:00:00Z','dataStatus':'retrieved','sourceUrl':'https://example.com'}

class ScreenTests(unittest.TestCase):
    def test_score_fixed_scale_and_missing_volume(self):
        r=snapshot();p=screen.pattern_score(r);self.assertTrue(0<=p['score']<=100);self.assertEqual(sum(c['maximum'] for c in p['criteria']),100)
        r['features']['relativeVolume']=None;p=screen.pattern_score(r);self.assertIsNone(p['score']);self.assertEqual(p['coverage'],85)
    def test_stale_rows_never_rank(self):
        with tempfile.TemporaryDirectory() as root,patch.object(scanner,'ROOT',Path(root)):
            r=snapshot();r['dataStatus']='cached_refresh_failed';self.assertFalse(screen.row(r)['eligibleForRanking'])
    def test_three_failures_stop_batch_and_preserve_rows(self):
        with tempfile.TemporaryDirectory() as root,patch.object(screen,'ROOT',Path(root)),patch.object(scanner,'scan',side_effect=ValueError('Unavailable')) as scan,patch.object(screen.CANCEL,'wait'):
            screen.RUN_LOCK.acquire();screen.run({'status':'running','symbols':['A','B','C','D'],'processed':0,'failed':0,'completed':0})
            self.assertEqual(scan.call_count,3);self.assertEqual(screen.status()['job']['status'],'paused_provider');self.assertEqual(len(screen.records()),3)
    def test_provider_restriction_stops_immediately(self):
        with tempfile.TemporaryDirectory() as root,patch.object(screen,'ROOT',Path(root)),patch.object(scanner,'scan',side_effect=ValueError('Provider rate limit')) as scan:
            screen.RUN_LOCK.acquire();screen.run({'status':'running','symbols':['A','B'],'processed':0,'failed':0,'completed':0});self.assertEqual(scan.call_count,1)
    def test_invalid_batch_rejected(self):
        for symbols in ([],['A']*1001,['BAD/SYMBOL'],None):
            with self.assertRaises(ValueError):screen.start(symbols)
    def test_catalog_unique_and_broad(self):
        rows=screen.catalog()['items'];self.assertGreater(len(rows),150);self.assertEqual(len(rows),len({r['symbol'] for r in rows}))
    def test_expanded_batch_is_not_truncated(self):
        symbols=[f'A{i}' for i in range(609)]
        with patch.object(screen,'save_job'),patch.object(screen.threading.Thread,'start'):
            try:self.assertEqual(screen.start(symbols)['total'],609)
            finally:screen.RUN_LOCK.release()
    def test_cached_recovery_keeps_old_timestamp_and_warning(self):
        with tempfile.TemporaryDirectory() as root,patch.object(scanner,'ROOT',Path(root)),patch.object(scanner.market,'asset',return_value={'stale':True,'error':'Refresh failed','history':[]}):
            r=snapshot();scanner.save(Path(root)/'scans'/('a'*64+'.json'),r)
            recovered=scanner.scan('TEST');self.assertEqual(recovered['retrievedAt'],r['retrievedAt']);self.assertEqual(recovered['dataStatus'],'cached_refresh_failed');self.assertEqual(recovered['state'],'watch')
    def test_uncached_failure_is_explicit(self):
        with tempfile.TemporaryDirectory() as root,patch.object(scanner,'ROOT',Path(root)),patch.object(scanner.market,'asset',return_value={'stale':True,'error':'Unavailable'}):
            with self.assertRaisesRegex(ValueError,'No saved history'):scanner.scan('TEST')
    def test_transient_windows_replace_lock_retries_without_refetch(self):
        original=Path.replace;calls=[]
        def replace(path,target):
            calls.append(1)
            if len(calls)==1:raise PermissionError('Temporary reader lock')
            return original(path,target)
        with tempfile.TemporaryDirectory() as root,patch.object(Path,'replace',replace),patch.object(scanner.time,'sleep'):
            p=Path(root)/'result.json';scanner.save(p,{'test':1});self.assertEqual(json.loads(p.read_text()),{'test':1});self.assertEqual(len(calls),2)
if __name__=='__main__':unittest.main()
