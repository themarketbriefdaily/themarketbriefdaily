import unittest, math
from pathlib import Path
import numpy as np, pandas as pd
import trends_ai as T

def synthetic(seed=1, n=2900, start='2014-01-02', regimes=True):
    r = np.random.default_rng(seed); idx = pd.bdate_range(start, periods=n)
    reg = 1; rets = []
    for _ in range(n):
        if regimes and r.random() < 0.01: reg = -reg
        rets.append((0.0009 if reg > 0 else -0.0007) + 0.013 * r.standard_normal())
    c = 50 * np.exp(np.cumsum(rets)); o = c * (1 + 0.003 * r.standard_normal(n))
    h = np.maximum(o, c) * (1 + 0.006 * np.abs(r.standard_normal(n))); l = np.minimum(o, c) * (1 - 0.006 * np.abs(r.standard_normal(n)))
    return pd.DataFrame({'open': o, 'high': h, 'low': l, 'close': c, 'volume': r.integers(1e5, 1e6, n).astype(float)}, idx)

class TestTrendsAI(unittest.TestCase):
    def test_supertrend_flips_with_trend(self):
        idx = pd.bdate_range('2020-01-01', periods=200)
        c = pd.Series(np.r_[np.linspace(10, 20, 100), np.linspace(20, 10, 100)], idx)
        d, line = T.supertrend(c * 1.01, c * 0.99, c, 10, 3)
        self.assertEqual(d.iloc[90], 1); self.assertEqual(d.iloc[-1], -1)

    def test_v0_has_no_lookahead(self):
        df = synthetic(); p = T.GRID[7]
        full, _ = T.v0_signals(df, p); cut, _ = T.v0_signals(df.iloc[:2000], p)
        self.assertTrue((full.iloc[:2000] == cut).all())

    def test_strategy_costs_and_timing(self):
        idx = pd.bdate_range('2020-01-01', periods=4)
        c = pd.Series([100, 110, 121, 121], idx); pos = pd.Series([0, 1, 1, 0], idx, dtype=float)
        r = T.strategy_returns(c, pos)
        self.assertAlmostEqual(r.iloc[1], 0.0)                    # signal at close 1, not paid the day-1 move
        self.assertAlmostEqual(r.iloc[2], 0.1 - T.COST)          # held day 2, cost of the entry
        self.assertAlmostEqual(r.iloc[3], 0.0)

    def test_walk_forward_params_ignore_the_future(self):
        df = synthetic(3)
        a = T.walk_forward(df, today=pd.Timestamp('2024-12-31').date())
        b = T.walk_forward(df[df.index < '2024-01-01'], today=pd.Timestamp('2023-12-31').date())
        self.assertEqual(a['chosenByYear']['2023'], b['chosenByYear']['2023'])
        self.assertEqual(a['chosenByYear']['2022'], b['chosenByYear']['2022'])
        self.assertTrue(a['oos']['from'].startswith('2022'))

    def test_signal_state_labels(self):
        idx = pd.bdate_range('2020-01-01', periods=10); c = pd.Series(range(10, 20), idx, dtype=float)
        line = c * 0.9
        self.assertEqual(T.signal_state(pd.Series([0]*8 + [1, 1], idx, dtype=float), line, c)['state'], 'BULLISH')
        self.assertEqual(T.signal_state(pd.Series([1]*10, idx, dtype=float), line, c)['state'], 'HOLD')
        s = T.signal_state(pd.Series([1]*8 + [0, 0], idx, dtype=float), line, c)
        self.assertEqual(s['state'], 'BEARISH'); self.assertIsNone(s['stop'])

    def test_v1_score_range(self):
        df = synthetic(5); v = T.v1_score(df, df['close'] * 1.0)
        self.assertTrue(1 <= v['score'] <= 10); self.assertEqual(len(v['bands']), 10)

    def test_breakout_detected_from_flat_base(self):
        r = np.random.default_rng(0); idx = pd.bdate_range('2018-01-01', periods=890)
        c = np.r_[np.linspace(40, 50, 400), 50 + 1.5 * np.sin(np.arange(480) / 6) + 0.3 * r.standard_normal(480), np.linspace(52, 58, 10)]
        v = np.r_[np.full(880, 1e5), np.full(10, 6e5)]
        df = pd.DataFrame({'open': c, 'high': c * 1.005, 'low': c * 0.995, 'close': c, 'volume': v}, idx)
        state, events, _ = T.breakout_state(df)
        self.assertTrue(events); self.assertTrue(state['fresh'])
        self.assertLess(events[-1]['stop'], events[-1]['close'])

    def test_v3_label_uses_future_only_for_label(self):
        df = synthetic(2); X, y = T.v3_frame(df)
        self.assertTrue(y.iloc[-30:].isna().all()); self.assertFalse(X.iloc[-1].isna().any())

    def test_v3_model_reports_baseline(self):
        frames = {f'S{i}': synthetic(10 + i) for i in range(4)}
        latest, meta = T.v3_model(frames)
        self.assertEqual(meta['status'], 'ok'); self.assertEqual(set(latest), set(frames))
        self.assertTrue(0 <= meta['oosAccuracy'] <= 1)

    def test_picker_requires_quality_and_fresh_signal(self):
        base = lambda state, inn, fresh=False: {'close': 10, 'lastBar': '2026-11-13', 'currency': 'USD',
            'v0': {'state': state, 'in': inn, 'stop': 9 if inn else None, 'lastSignalDate': '2026-11-12'}, 'breakout': {'fresh': fresh}}
        out = {'stocks': {'A': base('BULLISH', True), 'B': base('BULLISH', True), 'C': base('HOLD', True),
                          'D': base('HOLD', True, True), 'E': base('BEARISH', False)}}
        q = lambda s, *a: {'score': {'A': 80, 'B': 55, 'C': 90, 'D': 75}.get(s)}
        buys, sells, _ = T.picker_proposals(out, held={'E'}, quality_fn=q)
        self.assertEqual([b['symbol'] for b in buys], ['A', 'D'])
        self.assertEqual([s['symbol'] for s in sells], ['E'])

class TestWinston(unittest.TestCase):
    def _write(self, folder, retrieved):
        import json
        cols = ['ticker', 'goatScore', 'scoreable', 'total', 'rawMax', 'isBank', ['quality', 'growth', 'cashflow', 'stability', 'valuation', 'ownership', 'dividends']]
        rows = [['AAPL', 72, 1, 72, 100, 0, [[26, 30, 1]] * 7], ['XYZ', None, 0, None, None, 0, [None] * 7]]
        (folder / 'winston-scores-2026-11-15.json').write_text(json.dumps({'retrievedAt': retrieved, 'columns': cols, 'rows': rows}))

    def test_felix_ideas_are_advisory_and_stale_feed_ignored(self):
        import tempfile, json as _j
        from datetime import datetime, timezone, timedelta
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'idea-feed.json'
            def feed(age):
                f.write_text(_j.dumps(dict(generatedAt=(datetime.now(timezone.utc) - timedelta(days=age)).isoformat(),
                    ideas=[dict(symbol='A', state='entry_ready', shapeScore=80), dict(symbol='B', state='entry_ready', shapeScore=70)])))
            feed(1); ideas = T.felix_ideas(f)
            buys = [dict(symbol='A', stop=1)]
            review = T.annotate_with_felix(buys, ideas)
            self.assertEqual(len(buys), 1)                       # nothing added to the buys
            self.assertIn('felixChart', buys[0])
            self.assertEqual([r['symbol'] for r in review], ['B'])
            feed(9); self.assertEqual(T.felix_ideas(f), {})
            self.assertEqual(T.felix_ideas(Path(d) / 'missing.json'), {})

    def test_loads_recent_snapshot_and_skips_unscored(self):
        import tempfile, pathlib, datetime as dt
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d); self._write(p, dt.datetime.now(dt.timezone.utc).isoformat())
            w = T.winston_scores(p)
            self.assertEqual(w['AAPL']['score'], 72); self.assertEqual(w['AAPL']['source'], 'winston'); self.assertNotIn('XYZ', w)

    def test_ignores_stale_snapshot(self):
        import tempfile, pathlib
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d); self._write(p, '2025-01-01T00:00:00Z')
            self.assertEqual(T.winston_scores(p), {})

if __name__ == '__main__':
    unittest.main()
