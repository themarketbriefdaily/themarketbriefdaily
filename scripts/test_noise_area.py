import unittest
import numpy as np
import pandas as pd
import noise_area as na

BD = pd.bdate_range('2025-02-03', periods=60)  # winter dates
SUMMER = pd.bdate_range('2025-07-07', periods=3)


def frame(date, C, open0=None, vol=1000.0):
    C = np.asarray(C, float)
    O = np.concatenate(([C[0] if open0 is None else open0], C[:-1]))
    idx = pd.date_range(pd.Timestamp(date).strftime('%Y-%m-%d') + ' 09:30', periods=390, freq='min', tz=na.NY).tz_convert('UTC')
    return pd.DataFrame(dict(o=O, h=np.maximum(O, C), l=np.minimum(O, C), c=C, v=vol), index=idx)


def hist_day(date):
    C = np.full(390, 101.0); C[-1] = 100.0   # |move| = 1% at every checked minute, closes at 100
    return frame(date, C, open0=100.0)


def build(test_C, n_hist=14, test_open=100.0):
    fr = [hist_day(BD[i]) for i in range(n_hist)]
    fr.append(frame(BD[n_hist], test_C, open0=test_open))
    return na.make_days(pd.concat(fr))


class ClockTests(unittest.TestCase):
    def test_open_bar_is_minute_zero_in_winter_and_summer(self):
        for date in (BD[0], SUMMER[0]):
            f = frame(date, np.full(390, 100.0), open0=123.0)
            D = na.make_days(f)
            self.assertEqual(D.O[0, 0], 123.0)
            self.assertEqual(len(D.dates), 1)
        # winter 09:30 NY = 14:30 UTC, summer = 13:30 UTC
        self.assertEqual(frame(BD[0], np.ones(390)).index[0].hour, 14)
        self.assertEqual(frame(SUMMER[0], np.ones(390)).index[0].hour, 13)

    def test_session_check_flags_wrong_clock(self):
        f = pd.concat([frame(BD[i], np.full(390, 100.0)) for i in range(3)])
        f.loc[f.index.hour * 60 + f.index.minute == 14 * 60 + 30, 'v'] = 9e6
        self.assertTrue(na.session_check(f)[1])
        shifted = f.copy(); shifted.index = shifted.index + pd.Timedelta(hours=5)
        self.assertFalse(na.session_check(shifted)[1])


class SigmaTests(unittest.TestCase):
    def test_sigma_is_mean_of_previous_days_only(self):
        C = np.full(390, 100.0)
        D = build(C)
        sig = na.sigma_matrix(D, 14)
        self.assertAlmostEqual(sig[14, 29], 0.01)
        self.assertTrue(np.isnan(sig[13, 29]))           # only 13 prior days
        C2 = np.full(390, 150.0)                          # change today's prices
        D2 = build(C2)
        self.assertAlmostEqual(na.sigma_matrix(D2, 14)[14, 29], 0.01)

    def test_short_days_excluded_from_history_and_trading(self):
        fr = [hist_day(BD[i]) for i in range(14)]
        half = hist_day(BD[14]).iloc[:210]
        fr.append(half)
        D = na.make_days(pd.concat(fr))
        self.assertFalse(D.ok[14])


class TradeTests(unittest.TestCase):
    def test_long_held_to_close(self):
        C = np.full(390, 100.0); C[29:] = 102.0; C[200:] = 103.0
        D = build(C)
        t = na.run(D, na.Params())
        self.assertEqual(len(t), 1)
        r = t.iloc[0]
        self.assertEqual((r.side, r.ei, r.xi), (1, 30, 389))
        self.assertAlmostEqual(r.entry, 102.0)
        self.assertAlmostEqual(r.gross, (103 - 102) / 102)

    def test_costs_charged_half_per_fill(self):
        C = np.full(390, 100.0); C[29:] = 102.0; C[200:] = 103.0
        D = build(C)
        t = na.run(D, na.Params(cost_bps=10.0))
        h = 10 / 2e4
        e = 102 * (1 + h); x = 103 * (1 - h)
        self.assertAlmostEqual(t.iloc[0].net, (x - e) / e)

    def test_long_stopped_when_back_inside_band(self):
        C = np.full(390, 100.0); C[29:] = 102.0; C[59:] = 100.5
        D = build(C)
        t = na.run(D, na.Params())
        self.assertEqual(len(t), 1)
        r = t.iloc[0]
        self.assertEqual((r.ei, r.xi), (30, 60))
        self.assertAlmostEqual(r.exit, 100.5)
        self.assertAlmostEqual(r.gross, (100.5 - 102) / 102)

    def test_short_mirror(self):
        C = np.full(390, 100.0); C[29:] = 98.0; C[200:] = 97.0
        D = build(C)
        t = na.run(D, na.Params())
        r = t.iloc[0]
        self.assertEqual((r.side, r.ei, r.xi), (-1, 30, 389))
        self.assertAlmostEqual(r.gross, (98 - 97) / 98)

    def test_no_trade_inside_band(self):
        D = build(np.full(390, 100.5))
        self.assertEqual(len(na.run(D, na.Params())), 0)

    def test_gap_day_uses_prior_close_on_gap_side(self):
        # open 110 (gap up from prior close 100): upper band = 110*1.01 = 111.1, lower = 100*0.99 = 99
        C = np.full(390, 110.0)
        D = build(C, test_open=110.0)
        self.assertEqual(len(na.run(D, na.Params())), 0)      # 110 sits inside the wide gap band
        C2 = np.full(390, 98.5)                                # below 99 -> short
        D2 = build(C2, test_open=110.0)
        self.assertEqual(na.run(D2, na.Params()).iloc[0].side, -1)

    def test_vwap_exit(self):
        # price above upper band but VWAP higher than the band: long exits at next check
        C = np.full(390, 100.0); C[29:60] = 120.0; C[60:] = 105.0
        D = build(C)
        t = na.run(D, na.Params())
        self.assertEqual(t.iloc[0].xi, 90)  # price 105 < vwap (~110) at 10:30 check -> exit at 90

    def test_vwap_does_not_see_the_bar_that_starts_at_the_check(self):
        C = np.full(390, 100.0); C[29:] = 120.0
        C[60] = 2000.0          # a spike in the bar that STARTS at the 10:30 check: unknowable at 10:30
        D = build(C)
        t = na.run(D, na.Params())
        self.assertNotEqual(t.iloc[0].xi, 60)   # at 10:30 price 120 > vwap(bars 0..59) so the long must be held

    def test_delay_moves_fill(self):
        C = np.full(390, 100.0); C[29:] = 102.0; C[30:] = 104.0
        D = build(C)
        t0 = na.run(D, na.Params(delay=0)); t1 = na.run(D, na.Params(delay=1))
        self.assertAlmostEqual(t0.iloc[0].entry, 102.0)   # open of bar 30 = close of bar 29
        self.assertAlmostEqual(t1.iloc[0].entry, 104.0)   # open of bar 31 = close of bar 30
        self.assertEqual(t1.iloc[0].ei, 31)


class LookAheadAudit(unittest.TestCase):
    def test_future_bars_do_not_change_earlier_decisions(self):
        rng = np.random.default_rng(1)
        fr = []
        for i in range(40):
            C = 100 * np.exp(np.cumsum(rng.normal(0, 0.0007, 390)))
            fr.append(frame(BD[i], C))
        D = na.make_days(pd.concat(fr))
        for p in (na.Params(), na.Params(delay=1), na.Params(exit_step=1)):
            base = na.run(D, p)
            K = 210   # a check minute: the bar's OPEN is known at K, its high/low/close are not
            self.assertGreater(len(base[base.ei <= K]), 10)   # audit must not be vacuous
            fr2 = [f.copy() for f in fr]
            last = fr2[-1]
            junk = 100 * np.exp(rng.normal(0, 0.05, 390 - K))
            cols = last.columns.get_indexer(['h', 'l', 'c'])
            last.iloc[K:, cols] = junk[:, None]
            last.iloc[K + 1:, last.columns.get_indexer(['o'])] = junk[1:, None] if False else junk[1:, None]
            D2 = na.make_days(pd.concat(fr2))
            alt = na.run(D2, p)
            d = len(D.dates) - 1
            a = base[(base.day == d) & (base.ei <= K)][['side', 'ei', 'entry']].reset_index(drop=True)
            b = alt[(alt.day == d) & (alt.ei <= K)][['side', 'ei', 'entry']].reset_index(drop=True)
            pd.testing.assert_frame_equal(a, b)
            # earlier days entirely unchanged
            pd.testing.assert_frame_equal(base[base.day < d].reset_index(drop=True), alt[alt.day < d].reset_index(drop=True))


class StatTests(unittest.TestCase):
    def test_direction_placebo_p_value_reasonable_on_noise(self):
        rng = np.random.default_rng(2)
        t = pd.DataFrame(dict(entry=100.0, exit=100 * (1 + rng.normal(0, 0.003, 400)), side=rng.choice([-1, 1], 400)))
        out = na.direction_placebo(t, reps=500)
        self.assertGreater(out['p_value_ge_actual'], 0.02)

    def test_direction_placebo_detects_real_edge(self):
        rng = np.random.default_rng(3)
        mv = rng.normal(0, 0.003, 400)
        t = pd.DataFrame(dict(entry=100.0, exit=100 * (1 + mv), side=np.sign(mv)))
        self.assertLess(na.direction_placebo(t, reps=500)['p_value_ge_actual'], 0.01)

    def test_max_drawdown(self):
        dd, uw = na.max_dd(np.array([1, 1.2, 0.9, 1.0, 1.3]))
        self.assertAlmostEqual(dd, 0.9 / 1.2 - 1)
        self.assertEqual(uw, 2)


if __name__ == '__main__':
    unittest.main()
