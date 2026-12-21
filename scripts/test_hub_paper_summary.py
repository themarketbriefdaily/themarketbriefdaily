import unittest
import hub_paper_summary as s


class WhyTests(unittest.TestCase):
    def test_pending_and_open_and_unstarted(self):
        self.assertIn('2 orders waiting', s.why('copy-felix', 0, 2, 0))
        self.assertIn('1 position open', s.why('stock-picker', 1, 0, 3))
        self.assertIn('both AI analysts agree', s.why('valuation-ai', 0, 0, 0, initialized=False))

    def test_empty_books_say_what_they_wait_for(self):
        self.assertIn('explicit buy call', s.why('copy-financial-education', 0, 0, 0))
        self.assertTrue(s.why('felix-scanner', 0, 0, 0))

    def test_summary_always_lists_valuation_book(self):
        d = s.summarise()
        self.assertTrue(any(b['id'] == 'valuation-ai' for b in d['books']))


if __name__ == '__main__':
    unittest.main()
