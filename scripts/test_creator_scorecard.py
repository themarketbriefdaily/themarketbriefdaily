import json, unittest
import creator_scorecard as cs

U = [{'symbol': 'AAPL', 'name': 'Apple Inc.'}, {'symbol': 'TGT', 'name': 'Target Corporation'}, {'symbol': 'AEM', 'name': 'Agnico Eagle Mines'}]


def segs(*texts):
    return [{'start': float(i * 5), 'duration': 5.0, 'text': t} for i, t in enumerate(texts)]


class ScorecardTests(unittest.TestCase):
    def setUp(self):
        self.a = cs.aliases(U)

    def test_first_person_buy_same_segment(self):
        c = cs.extract(segs('intro', 'I just bought more Agnico Eagle this week', 'outro'), self.a)
        self.assertEqual([(x['symbol'], x['action'], x['confidence']) for x in c], [('AEM', 'BUY', 'high')])

    def test_hypothetical_is_flagged(self):
        self.assertTrue(cs.extract(segs('If I bought Apple stock today I would wait'), self.a)[0]['hedged'])

    def test_third_party_and_plain_mentions_ignored(self):
        self.assertEqual(cs.extract(segs('Warren Buffett bought Apple', 'Apple reports earnings'), self.a), [])

    def test_ambiguous_word_needs_context(self):
        self.assertEqual(cs.extract(segs('I bought a target for my training'), self.a), [])
        self.assertEqual(cs.extract(segs('I bought Target stock yesterday'), self.a)[0]['symbol'], 'TGT')

    def test_sell(self):
        self.assertEqual(cs.extract(segs('I trimmed my Apple stock position'), self.a)[0]['action'], 'SELL')

    def test_forward_no_lookahead_and_excess(self):
        days = [f'2026-01-{d:02d}' for d in range(1, 32)] + [f'2026-02-{d:02d}' for d in range(1, 29)] + [f'2026-03-{d:02d}' for d in range(1, 32)]
        stock = [(d, 100.0 + i) for i, d in enumerate(days)]
        flat = [(d, 100.0) for d in days]
        prices = lambda s, start: stock if s == 'AEM' else flat
        v = [{'creator': 'felix', 'videoId': 'x', 'title': 't', 'publishedAt': '2026-01-05T15:00:00Z', 'segments': segs('I bought Agnico Eagle')}]
        calls, summary = cs.score(v, self.a, prices=prices)
        self.assertEqual(calls[0]['entryDate'], '2026-01-06')  # first close AFTER publication
        self.assertAlmostEqual(calls[0]['returns']['1m'], 126 / 105 - 1)
        self.assertGreater(calls[0]['excessVsVWRP']['1m'], 0)
        self.assertEqual(summary['felix']['explicit']['byHorizon']['1m']['beatVWRP'], 1.0)

    def test_ollama_filter_and_unavailable(self):
        v = [{'creator': 'felix', 'videoId': 'x', 'title': 't', 'publishedAt': '2026-01-05', 'segments': segs('I bought Agnico Eagle')}]
        no = lambda body: json.dumps({'response': json.dumps({'answer': False})}).encode()
        calls, _ = cs.score(v, self.a, prices=lambda s, st: [], ollama='m', ollama_post=no)
        self.assertEqual(calls[0]['status'], 'rejected_by_local_model')

        def down(body):
            raise OSError('not running')
        calls, _ = cs.score(v, self.a, prices=lambda s, st: [], ollama='m', ollama_post=down)
        self.assertEqual(calls[0]['status'], 'unverified_ollama_unavailable')

    def test_company_named_before_verb_in_other_line_ignored(self):
        self.assertEqual(cs.extract(segs("Apple stock's full report.", "I've also added a full note explainer"), self.a), [])

    def test_question_is_hedged(self):
        self.assertTrue(cs.extract(segs('Can I buy Apple stock next week?'), self.a)[0]['hedged'])

    def test_sentiment_needs_repeated_mentions_and_clear_tone(self):
        pos = cs.sentiment(segs('Agnico Eagle looks undervalued', 'Agnico Eagle has a strong moat and great growth', 'Agnico Eagle is a clear opportunity', 'Apple stock once'), self.a)
        self.assertEqual([(x['symbol'], x['action'], x['kind']) for x in pos], [('AEM', 'BUY', 'sentiment')])
        neg = cs.sentiment(segs('Agnico Eagle is overvalued', 'I would avoid Agnico Eagle', 'Agnico Eagle looks weak and risky'), self.a)
        self.assertEqual(neg[0]['action'], 'SELL')
        flat = cs.sentiment(segs('Agnico Eagle reported', 'Agnico Eagle mines gold', 'Agnico Eagle has a mine in Canada'), self.a)
        self.assertEqual(flat[0]['action'], 'NEUTRAL')

    def test_negation_flips_a_word(self):
        self.assertLess(cs.line_sentiment('this is not a great business, not strong'), 0)
        self.assertGreater(cs.line_sentiment('this is a great business'), 0)
        self.assertLess(cs.line_sentiment('I am not buying it, stay away'), 0)

    def test_sentiment_leans_are_scored_and_avoid_wins_when_stock_lags(self):
        days = [f'2026-01-{d:02d}' for d in range(1, 32)] + [f'2026-02-{d:02d}' for d in range(1, 29)]
        stock = [(d, 100.0 - i) for i, d in enumerate(days)]  # falls
        flat = [(d, 100.0) for d in days]
        prices = lambda s, st: stock if s == 'AEM' else flat
        v = [{'creator': 'felix', 'videoId': 'x', 'title': 't', 'publishedAt': '2026-01-02',
              'segments': segs('Agnico Eagle is overvalued', 'I would avoid Agnico Eagle', 'Agnico Eagle looks weak and risky', 'I bought Apple stock')}]
        calls, summary = cs.score(v, self.a, prices=prices)
        got = {(c['symbol'], c['kind']): c for c in calls}
        self.assertEqual(sorted(got), [('AAPL', 'explicit'), ('AEM', 'sentiment')])
        self.assertEqual(got[('AEM', 'sentiment')]['action'], 'SELL')
        self.assertGreater(got[('AEM', 'sentiment')]['excessVsVWRP']['1m'], 0)  # avoided a loser
        self.assertEqual(summary['felix']['sentiment']['avoid'], 1)
        self.assertEqual(summary['felix']['sentiment']['bySide']['SELL']['1m']['beatVWRP'], 1.0)

    def test_neutral_tone_is_counted_but_not_scored(self):
        v = [{'creator': 'felix', 'videoId': 'x', 'title': 't', 'publishedAt': '2026-01-02',
              'segments': segs('Agnico Eagle reported', 'Agnico Eagle mines gold', 'Agnico Eagle has a mine')}]
        calls, summary = cs.score(v, self.a, prices=lambda s, st: [])
        self.assertEqual(calls[0]['status'], 'neutral_not_scored')
        self.assertEqual(summary['felix']['sentiment']['neutral'], 1)
        self.assertEqual(summary['felix']['sentiment']['callsFound'], 0)

    def _call(self, who, month, ex, why=2):
        return {'creator': who, 'publishedAt': f'2026-{month:02d}-10', 'status': 'rule_match', 'excessVsVWRP': {'3m': ex}, 'reasoningTerms': why}

    def test_ranking_puts_steady_winner_above_volatile_loser_and_skips_thin_data(self):
        calls = []
        for m in range(1, 7):
            for _ in range(6):
                calls.append(self._call('good', m, 0.04, 3))
                calls.append(self._call('bad', m, -0.05 if m % 2 else 0.01, 0))
        calls += [self._call('thin', 1, 0.5), self._call('thin', 2, 0.5)]
        r = cs.rank(calls)
        names = [c['creator'] for c in r['creators']]
        self.assertEqual(names, ['good', 'bad', 'thin'])
        by = {c['creator']: c for c in r['creators']}
        self.assertTrue(by['good']['qualified'] and by['bad']['qualified'] and not by['thin']['qualified'])
        self.assertGreater(by['good']['score'], by['bad']['score'])
        self.assertEqual(by['good']['maxDrawdown'], 0.0)
        self.assertGreater(by['bad']['maxDrawdown'], 0.0)
        self.assertEqual(by['good']['consistency'], 1.0)
        self.assertIsNone(by['thin']['score'])

    def test_reasoning_counts_thesis_words(self):
        self.assertGreaterEqual(cs.reasoning('strong free cash flow, low valuation and a wide moat'), 3)
        self.assertEqual(cs.reasoning('this is going to the moon'), 0)

    def test_videoconviction_rows_become_scored_calls(self):
        import videoconviction_import as vc
        days = [f'2024-{m:02d}-{d:02d}' for m in range(1, 13) for d in range(1, 29)]
        up = [(d, 100.0 + i) for i, d in enumerate(days)]
        flat = [(d, 100.0) for d in days]
        prices = lambda s, st: up if s == 'NVDA' else flat
        rows = [{'channelId': 'UCx', 'channelTitle': 'Some Channel', 'ticker_name': 'NVDA', 'action': 'Buy', 'publishedAt': '2024-01-05T10:00:00Z', 'conviction_score': 4},
                {'channelId': 'UCx', 'channelTitle': 'Some Channel', 'ticker_name': 'not a ticker', 'action': 'buy', 'publishedAt': '2024-01-05T10:00:00Z'},
                {'channelId': 'UCx', 'channelTitle': 'Some Channel', 'ticker_name': 'NVDA', 'action': 'mention', 'publishedAt': '2024-01-05T10:00:00Z'}]
        calls, skipped = vc.to_calls(rows, prices=prices)
        self.assertEqual(len(calls), 1)
        self.assertEqual(skipped, {'noAction': 1, 'badTicker': 1, 'noDate': 0})
        self.assertEqual(calls[0]['creator'], 'vc-some-channel')
        self.assertGreater(calls[0]['excessVsVWRP']['1m'], 0)
        self.assertEqual(vc.channel_table(rows)[0]['calls'], 2)

    def test_creator_config_ids_are_well_formed(self):
        import re, creators_config as cc
        ids = [c['id'] for c in cc.CREATORS.values()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(re.fullmatch(r'UC[\w-]{22}', i) for i in ids))
        self.assertEqual({k for k, v in cc.CREATORS.items() if v['paid']}, {'felix', 'financial-education'})
        self.assertEqual(cc.archives()['felix'], 'felix-transcript-archive')

    def test_publish_dates_are_looked_up_and_cached(self):
        import tempfile, json as j
        from pathlib import Path
        rt = Path(tempfile.mkdtemp()); d = rt / 'felix-transcript-archive' / 'transcripts' / 'vid1'; d.mkdir(parents=True)
        (d / 'h.json').write_text(j.dumps({'videoId': 'vid1', 'segments': segs('x')}))
        vids = cs.load_videos(rt, date_lookup=lambda v: '2026-03-01T10:00:00-07:00')
        self.assertEqual(vids[0]['publishedAt'][:10], '2026-03-01')
        self.assertEqual(cs.load_videos(rt, date_lookup=None)[0]['publishedAt'][:10], '2026-03-01')  # from cache


    def test_both_creator_archives_are_loaded_with_their_own_names(self):
        import tempfile, json as j
        from pathlib import Path
        rt = Path(tempfile.mkdtemp())
        for folder, vid in (('felix-transcript-archive', 'felixvid001'), ('financial-education-transcript-archive', 'finedvid001')):
            d = rt / folder / 'transcripts' / vid; d.mkdir(parents=True)
            (d / 'h.json').write_text(j.dumps({'videoId': vid, 'segments': segs('x')}))
        vids = cs.load_videos(rt, date_lookup=lambda v: '2026-03-01')
        self.assertEqual(sorted((v['creator'], v['videoId']) for v in vids), [('felix', 'felixvid001'), ('financial-education', 'finedvid001')])

if __name__ == '__main__':
    unittest.main()
