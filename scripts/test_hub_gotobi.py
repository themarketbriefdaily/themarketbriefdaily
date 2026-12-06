import unittest
from datetime import date, datetime, timezone
import hub_gotobi as g


def bars_for(day, entry=150.0, path=None, exit_open=None):
    """One-minute bars from 09:55 to 10:30 Tokyo. path: {minute offset: (high, low)}."""
    t0 = g.utc_ts(day, g.ENTRY_HM); out = []
    for i in range(36):
        h, l = (path or {}).get(i, (entry, entry))
        o = exit_open if (i == 35 and exit_open is not None) else entry
        out.append({'time': t0 + 60 * i, 'open': o, 'high': max(h, o), 'low': min(l, o), 'close': o})
    return out


class ClockTests(unittest.TestCase):
    def test_tokyo_0955_is_0055_utc(self):
        # JST = UTC+9 all year. A 9-hour slip here was the bug that made the first backtest trade at 00:55 Tokyo time.
        self.assertEqual(datetime(2026, 11, 25, 0, 55, tzinfo=timezone.utc).timestamp(), g.utc_ts(date(2026, 11, 25), g.ENTRY_HM))
        self.assertEqual(datetime(2026, 7, 10, 1, 30, tzinfo=timezone.utc).timestamp(), g.utc_ts(date(2026, 7, 10), g.EXIT_HM))


class DateTests(unittest.TestCase):
    def test_weekend_and_holiday_move_back(self):
        self.assertIn(date(2026, 11, 13), g.gotobi_dates(2026, 11))   # 15th is a Sunday
        self.assertIn(date(2026, 12, 18), g.gotobi_dates(2026, 12))   # 20th is a Sunday
        self.assertIn(date(2026, 9, 18), g.gotobi_dates(2026, 9))     # 20th Sun -> Fri... 21-23 are holidays, not relevant
        self.assertNotIn(date(2026, 11, 23), g.gotobi_dates(2026, 11))

    def test_month_end_rules(self):
        self.assertIn(date(2026, 11, 30), g.gotobi_dates(2026, 11))
        self.assertIn(date(2027, 2, 26), g.gotobi_dates(2027, 2))     # 28th is a Sunday
        self.assertEqual(6, len(g.gotobi_dates(2026, 12)))

    def test_holiday_roll_back(self):
        # 5 May 2026 is a holiday and 3-6 May are closed, so the 5th rolls back to 30 April? 29 April is a holiday too
        d = g.gotobi_dates(2026, 5)
        self.assertTrue(all(g.is_business_day(x) for x in d))


class TradeTests(unittest.TestCase):
    day = date(2026, 11, 25)

    def test_winning_short(self):
        t = g.plan_trade(self.day, bars_for(self.day, 150.0, exit_open=149.968), 200.0)
        self.assertEqual('traded', t['status']); self.assertAlmostEqual(3.2, t['grossPips'], 4); self.assertEqual('time', t['exitedBy'])

    def test_stop_hit_is_twelve_pips_above(self):
        t = g.plan_trade(self.day, bars_for(self.day, 150.0, path={5: (150.2, 150.0)}), 200.0)
        self.assertEqual('stop', t['exitedBy']); self.assertAlmostEqual(-12.0, t['grossPips'], 4)

    def test_gap_through_stop_fills_at_the_worse_open(self):
        b = bars_for(self.day, 150.0); b[3].update(open=150.3, high=150.4, low=150.3)
        t = g.plan_trade(self.day, b, 200.0)
        self.assertAlmostEqual(-30.0, t['grossPips'], 4)

    def test_missing_bars_are_recorded_not_invented(self):
        t = g.plan_trade(self.day, [], 200.0)
        self.assertEqual('missed', t['status'])
        self.assertEqual('missed', g.plan_trade(self.day, bars_for(self.day), None)['status'])

    def test_costs_and_leverage_sizing(self):
        t = g.plan_trade(self.day, bars_for(self.day, 150.0, path={5: (150.2, 150.0)}), 200.0)
        s = g.settle(t, 2000.0)
        self.assertAlmostEqual(-13.3, s['netPips'], 4)        # 12-pip stop plus 1.3 pips of Standard-account costs
        self.assertAlmostEqual(150000.0, s['notionalGBP'], 2)  # 75x of 2,000
        self.assertAlmostEqual(-133.0, s['pnlGBP'], 3)         # 150,000 x 13.3 pips / 150.00 per pip scale

    def test_throttle_halves_then_quarters(self):
        self.assertEqual(1.0, g.throttle_mult(1700, 2000))
        self.assertEqual(0.5, g.throttle_mult(1600, 2000))
        self.assertEqual(0.5, g.throttle_mult(1300, 2000))
        self.assertEqual(0.25, g.throttle_mult(1200, 2000))
        t = g.plan_trade(self.day, bars_for(self.day, 150.0, path={5: (150.2, 150.0)}), 200.0)
        hist = [{'equityAfter': 2000.0, 'netPips': 1.0, 'shadowEquityAfter': 2000.0}]
        s = g.settle(t, 1500.0, hist)                           # 25% below peak: half size
        self.assertEqual(0.5, s['sizeMult']); self.assertAlmostEqual(0.5 * 75 * 1500, s['notionalGBP'], 2)

    def test_convex_rule_is_shadow_only(self):
        hist = [{'equityAfter': 2000.0 + 10 * i, 'netPips': 3.0, 'shadowEquityAfter': 2000.0 + 10 * i} for i in range(1, 4)]
        t = g.plan_trade(self.day, bars_for(self.day, 150.0, exit_open=149.9), 200.0)
        s = g.settle(t, 2030.0, hist)
        self.assertEqual(1.0, s['sizeMult'])                    # the real book is not doubled
        self.assertEqual(2.0, s['shadowSizeMult'])              # the shadow book is
        self.assertAlmostEqual(2 * s['pnlGBP'], s['shadowPnlGBP'], 4)
        self.assertEqual(1.0, g.settle(t, 2030.0, hist[:2])['shadowSizeMult'])

    def test_a_loss_cannot_exceed_the_account(self):
        t = {'date': '2026-11-25', 'status': 'traded', 'entry': 150.0, 'grossPips': -3000.0, 'gbpjpy': 200.0}
        s = g.settle(t, 2000.0)
        self.assertAlmostEqual(-2000.0, s['pnlGBP'], 6)


class LedgerTests(unittest.TestCase):
    def test_idempotent_and_compounding(self):
        l = g.blank(); d = date(2026, 11, 25)
        rate = lambda day: 200.0
        g.apply_days(l, [d], bars_for(d, 150.0, exit_open=149.97), rate)
        g.apply_days(l, [d], bars_for(d, 150.0, exit_open=149.97), rate)
        self.assertEqual(1, len(l['trades']))
        self.assertGreater(g.equity(l), g.CAPITAL_GBP)

    def test_due_days_start_after_start_date_and_wait_for_the_exit(self):
        after = datetime(2026, 11, 25, 1, 40, tzinfo=timezone.utc)     # 10:40 Tokyo
        self.assertEqual([date(2026, 11, 25)], g.due_days(after, set()))
        before = datetime(2026, 11, 25, 1, 20, tzinfo=timezone.utc)
        self.assertEqual([], g.due_days(before, set()))
        self.assertEqual([], g.due_days(datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc), set()))   # 20 Nov precedes START

    def test_next_gotobi(self):
        self.assertEqual(date(2026, 11, 25), g.next_gotobi(date(2026, 11, 21)))
        self.assertEqual(date(2026, 12, 4), g.next_gotobi(date(2026, 11, 30)))


if __name__ == '__main__':
    unittest.main()
