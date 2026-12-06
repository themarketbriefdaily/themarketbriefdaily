import csv,io,unittest
from expand_equity_universe import merge

class UniverseTests(unittest.TestCase):
    def source(self):
        f=io.StringIO();w=csv.DictWriter(f,fieldnames=['Symbol','Security','GICS Sector']);w.writeheader()
        for i in range(500):w.writerow({'Symbol':f'A{i:03}','Security':f'Example {i}','GICS Sector':'Test'})
        w.writerow({'Symbol':'BRK.B','Security':'Class B example','GICS Sector':'Test'})
        return f.getvalue().encode()
    def test_deduplicate_preserve_groups_and_map_share_classes(self):
        original={'items':[{'symbol':'A000','name':'Existing','group':'Original'},{'symbol':'UK.L','name':'UK','group':'UK equities'}]}
        result,added=merge(original,self.source(),'2026-11-10T00:00:00Z')
        self.assertEqual(len(result['items']),502);self.assertEqual(len(added),500);self.assertEqual(result['items'][0]['group'],'Original');self.assertTrue(any(r['symbol']=='BRK-B' for r in result['items']));self.assertNotIn('sector',original['items'][0])
        again,new=merge(result,self.source(),'2026-11-10T01:00:00Z');self.assertEqual(len(again['items']),502);self.assertFalse(new)
    def test_bad_source_is_rejected(self):
        with self.assertRaises(ValueError):merge({'items':[]},b'wrong,data\n1,2','2026-11-10')
if __name__=='__main__':unittest.main()
