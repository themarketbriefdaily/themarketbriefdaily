import json, tempfile, unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import hub_paper_books as paper
import hub_valuation as v
import hub_valuation_agents as ag
from test_hub_valuation import nvda_like


def report(**over):
    raw = nvda_like()
    raw.update(over)
    return v.analyse(raw, today=date(2026, 11, 17))


def agent_reply(decision='BUY', figures=None, challenges=None, **extra):
    d = {'decision': decision, 'conviction': 4, 'summary': 'Cheap against its own history.', 'reasons': ['Forward P/E far below average'], 'concerns': ['Price is far off its high'],
         'figures': figures if figures is not None else [{'key': 'multipleNow', 'value': 11.5}, {'key': 'multipleAverage', 'value': 30.8}]}
    if challenges is not None:
        d['challenges'] = challenges
    d.update(extra)
    return json.dumps(d)


def script(*replies):
    """A fake provider that returns the given replies in order and records each call."""
    calls, it = [], iter(replies)

    def completion(messages, max_tokens, agent_name):
        calls.append((agent_name, messages))
        return {'content': next(it), 'usage_tokens': 100}
    completion.calls = calls
    return completion


GOOD = lambda: script(agent_reply('BUY'), agent_reply('BUY', challenges=[{'claim': 'Forward P/E is 11.5x', 'verdict': 'supported', 'note': 'matches'}]), agent_reply('BUY', changed_mind=False, response='Holds.'))


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [patch.object(paper, 'RUNTIME', Path(self.tmp.name)), patch.object(v, 'HUB', Path(self.tmp.name))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_facts_hold_the_numbers_and_no_free_text(self):
        f = ag.build_facts(report())
        self.assertAlmostEqual(f['multipleNow'], 161 / 14, places=3)
        self.assertEqual(f['phase'], 4)
        self.assertNotIn('summary', f)
        self.assertTrue(all(isinstance(x, float) for x in f.values()))

    def test_three_calls_two_roles_and_reviewer_sees_the_analyst(self):
        c = GOOD()
        r = ag.run_agents(report(), c, queue=False)
        self.assertEqual([n for n, _ in c.calls], ['valuation_analyst', 'risk_reviewer', 'valuation_analyst_reply'])
        reviewer_input = json.loads(c.calls[1][1][1]['content'])
        self.assertIn('analystView', reviewer_input)
        self.assertEqual(reviewer_input['facts']['phase'], 4)
        self.assertEqual(r['tokens'], 300)
        self.assertEqual(r['decision']['outcome'], 'buy')

    def test_both_agree_and_gates_pass_queues_a_paper_buy(self):
        r = ag.run_agents(report(), GOOD())
        self.assertEqual(r['decision']['outcome'], 'buy')
        self.assertIn('Paper buy queued', r['order'])
        orders = paper.view('valuation-ai')['orders']
        self.assertEqual(len(orders), 1)
        self.assertEqual((orders[0]['symbol'], orders[0]['side'], orders[0]['status']), ('NVDA', 'BUY', 'pending'))
        self.assertAlmostEqual(orders[0]['stop'], 161 * 0.85, places=2)

    def test_pence_listings_get_a_stop_in_pence(self):
        rep = report()
        rep['symbol'], rep['business']['currency'], rep['business']['price'] = 'LLOY.L', 'GBp', 0.55
        status = ag.queue_buy(rep, {})
        self.assertIn('stop 46.75', status)

    def test_no_second_order_for_a_held_stock_and_idempotent_same_day(self):
        rep = report()
        ag.queue_buy(rep, {})
        ag.queue_buy(rep, {})
        self.assertEqual(len(paper.view('valuation-ai')['orders']), 1)
        with patch.object(paper, 'view', return_value={'initialized': True, 'positions': [{'symbol': 'NVDA'}]}):
            self.assertEqual(ag.queue_buy(rep, {}), 'Already held in the valuation paper book.')

    def test_reviewer_pass_blocks_the_buy(self):
        c = script(agent_reply('BUY'), agent_reply('PASS', challenges=[{'claim': 'x', 'verdict': 'supported'}]), agent_reply('WATCH', changed_mind=True, response='Fair point.'))
        r = ag.run_agents(report(), c)
        self.assertNotEqual(r['decision']['outcome'], 'buy')
        self.assertIsNone(r['order'])
        self.assertEqual(paper.view('valuation-ai').get('orders', []), [])

    def test_unsupported_challenge_blocks_even_if_both_say_buy(self):
        c = script(agent_reply('BUY'), agent_reply('BUY', challenges=[{'claim': 'Growth will continue', 'verdict': 'unsupported', 'note': 'not in facts'}]), agent_reply('BUY', changed_mind=False, response='x'))
        r = ag.run_agents(report(), c)
        self.assertNotEqual(r['decision']['outcome'], 'buy')
        self.assertTrue(any('unsupported or misleading' in x for x in r['decision']['reasons']))

    def test_a_made_up_number_blocks_the_buy(self):
        wrong = [{'key': 'multipleNow', 'value': 6.0}, {'key': 'invented', 'value': 1}]
        c = script(agent_reply('BUY', figures=wrong), agent_reply('BUY', figures=wrong), agent_reply('BUY', challenges=[]), agent_reply('BUY', changed_mind=False, response='x'))
        r = ag.run_agents(report(), c)
        self.assertEqual(len(r['figureMismatches']), 2)
        self.assertNotEqual(r['decision']['outcome'], 'buy')
        self.assertIsNone(r['order'])

    def test_leadership_news_blocks_the_buy_even_if_both_agents_say_buy(self):
        rep = report()
        rep['news'] = [dict(id='NEWS1', title='CEO resigns', date='2026-11-12', summary='')]
        rep['newsFlags'] = [dict(id='NEWS1', category='leadership', label='Leadership change', title='CEO resigns', date='2026-11-12')]
        r = ag.run_agents(rep, GOOD())
        self.assertNotEqual(r['decision']['outcome'], 'buy')
        self.assertIsNone(r['order'])
        self.assertTrue(any('leadership' in x.lower() for x in r['decision']['reasons']))

    def test_malformed_news_findings_are_dropped_not_fatal(self):
        rep = report()
        bad = [{'id': 'NEWS1', 'effect': 'Negative', 'note': 'ok'}, {'id': 'NEWS1', 'effect': 'scary'}, 'text', {'id': 'NEWS9', 'effect': 'neutral', 'note': 'unknown id'}]
        c = script(agent_reply('WATCH', news_findings=bad), agent_reply('WATCH', challenges=[]), agent_reply('WATCH', changed_mind=False, response='x'))
        r = ag.run_agents(rep, c, queue=False)
        self.assertEqual(r['analyst']['news_findings'], [{'id': 'NEWS1', 'effect': 'negative', 'note': 'ok'}])

    def test_engine_gates_beat_the_agents(self):
        rep = report()
        rep['risk']['score'] = 5
        r = ag.run_agents(rep, GOOD())
        self.assertNotEqual(r['decision']['outcome'], 'buy')
        self.assertTrue(any('Risk score' in x for x in r['decision']['reasons']))
        rep2 = report()
        rep2['valuation']['score'] = 3
        self.assertNotEqual(ag.run_agents(rep2, GOOD(), queue=False)['decision']['outcome'], 'buy')

    def test_bad_json_is_retried_once_then_fails_cleanly(self):
        c = script('not json', agent_reply('BUY'), agent_reply('BUY', challenges=[]), agent_reply('BUY', changed_mind=False, response='x'))
        r = ag.run_agents(report(), c, queue=False)
        self.assertEqual(len(c.calls), 4)
        self.assertEqual(r['tokens'], 400)
        with self.assertRaises(ValueError):
            ag.run_agents(report(), script('nope', 'still nope'), queue=False)

    def test_invalid_decisions_and_challenges_are_rejected(self):
        facts = ag.build_facts(report())
        for bad in (agent_reply('MAYBE'), json.dumps({'decision': 'BUY', 'conviction': 9, 'summary': 's', 'reasons': [], 'concerns': []}),
                    agent_reply('BUY', figures=[{'key': 'x', 'value': 'abc'}])):
            with self.assertRaises(ValueError):
                ag.parse_agent(bad, facts)
        with self.assertRaises(ValueError):
            ag.parse_agent(agent_reply('BUY', challenges=[{'claim': 'c', 'verdict': 'maybe'}]), facts, challenges=True)

    def test_files_and_input_checks(self):
        v.run_symbol('NVDA', fetcher=lambda s: nvda_like())
        r = ag.run_symbol('nvda', completion=GOOD())
        saved = json.loads((Path(self.tmp.name) / 'valuation' / 'NVDA.agents.json').read_text())
        self.assertEqual(saved['decision']['outcome'], r['decision']['outcome'])
        self.assertTrue(saved['paperOnly'])
        book = json.loads((Path(self.tmp.name) / 'valuation' / 'book.json').read_text())
        self.assertEqual(book['capital'], 500)
        for bad in ('../x', 'a b', ''):
            with self.assertRaises(ValueError):
                ag.run_symbol(bad, completion=GOOD())
        with self.assertRaises(ValueError):
            ag.run_symbol('MSFT', completion=GOOD())


if __name__ == '__main__':
    unittest.main()
