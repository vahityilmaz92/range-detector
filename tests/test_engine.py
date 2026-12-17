import unittest
from decimal import Decimal

from range_detector.engine import Candle, HOUR_MS, RangeRules, detect_ranges


def bars(values: list[str]) -> list[Candle]:
    return [Candle(i * HOUR_MS, Decimal(value), Decimal(value), Decimal(value), Decimal(value))
            for i, value in enumerate(values)]


BASE = [
    "97", "98", "100", "98", "96", "95", "97", "98", "96", "97",
    "99", "97", "95.5", "97", "98", "97",
]
UPPER_FIRST = [
    "98", "99", "100", "99", "98.5", "98", "98.4", "98.8", "98.2", "98.4",
    "99.5", "98.4", "97", "95", "97", "97.8", "97", "96", "97", "97.9",
    "95.5", "97", "98",
]


class EngineTests(unittest.TestCase):
    def test_upper_pair_can_finish_before_lower_pair_but_needs_eq_between_touches(self):
        self.assertEqual(detect_ranges("TEST", bars(UPPER_FIRST)), [])
        with_eq = UPPER_FIRST.copy()
        with_eq[6] = "97"
        result = detect_ranges("TEST", bars(with_eq))
        selected = next(r for r in result if r.rh == 100 and r.rl == 95)
        self.assertEqual(selected.upper_touch_ms, (2 * HOUR_MS, 10 * HOUR_MS))
        self.assertEqual(selected.lower_touch_ms, (13 * HOUR_MS, 20 * HOUR_MS))

    def test_trend_and_flat_prices_do_not_form_ranges(self):
        rising = [str(90 + i) for i in range(30)]
        self.assertEqual(detect_ranges("TEST", bars(rising)), [])
        self.assertEqual(detect_ranges("TEST", bars(["100"] * 30)), [])

    def test_confirmed_structure_and_first_knowable_time(self):
        self.assertEqual(detect_ranges("TEST", bars(BASE[:14])), [])
        records = detect_ranges("TEST", bars(BASE[:15]))
        selected = next(r for r in records if r.rh == 100 and r.rl == 95)
        self.assertEqual(selected.eq, Decimal("97.5"))
        self.assertEqual(selected.start_ms, 2 * HOUR_MS)
        self.assertEqual(selected.detected_ms, 15 * HOUR_MS)
        self.assertEqual(selected.upper_touch_ms, (2 * HOUR_MS, 10 * HOUR_MS))
        self.assertEqual(selected.lower_touch_ms, (5 * HOUR_MS, 12 * HOUR_MS))
        self.assertEqual(selected.status, "active")
        self.assertEqual((selected.exchange, selected.market_type, selected.timeframe),
                         ("OKX", "USDT perpetual swap", "1H"))

    def test_wick_outside_keeps_range_but_close_outside_ends_it(self):
        candles = bars(BASE)
        wick = Candle(16 * HOUR_MS, Decimal("98"), Decimal("102"), Decimal("97"), Decimal("99"))
        still_active = next(r for r in detect_ranges("TEST", candles + [wick])
                            if r.rh == 100 and r.rl == 95)
        self.assertIsNone(still_active.ended_ms)
        breakout = Candle(17 * HOUR_MS, Decimal("99"), Decimal("102"), Decimal("98"), Decimal("101"))
        ended = next(r for r in detect_ranges("TEST", candles + [wick, breakout])
                     if r.rh == 100 and r.rl == 95)
        self.assertEqual(ended.ended_ms, 18 * HOUR_MS)

    def test_outside_close_during_formation_rejects_anchor_set(self):
        candles = bars(BASE)
        candles[13] = Candle(13 * HOUR_MS, Decimal("97"), Decimal("101"), Decimal("96"), Decimal("101"))
        records = detect_ranges("TEST", candles)
        self.assertFalse(any(r.rh == 100 and r.rl == 95 for r in records))

    def test_six_complete_candles_required_between_same_side_pivots(self):
        candles = bars(BASE)
        # Move second upper touch from index 10 to index 8: only five candles
        # lie between it and index 2; no upper pair should form.
        candles[8] = Candle(8 * HOUR_MS, Decimal("99"), Decimal("99"), Decimal("99"), Decimal("99"))
        candles[10] = Candle(10 * HOUR_MS, Decimal("97"), Decimal("97"), Decimal("97"), Decimal("97"))
        records = detect_ranges("TEST", candles)
        self.assertFalse(any(r.rh == 100 and r.rl == 95 for r in records))

    def test_equal_high_tolerance_includes_two_percent_but_not_more(self):
        accepted = BASE.copy()
        accepted[10] = "98"
        self.assertTrue(any(r.rh == 100 and r.rl == 95 for r in detect_ranges("TEST", bars(accepted[:15]))))
        rejected = BASE.copy()
        rejected[10] = "97.9"
        self.assertFalse(any(r.rh == 100 and r.rl == 95 for r in detect_ranges("TEST", bars(rejected[:15]))))

    def test_width_at_five_percent_is_inclusive(self):
        accepted = BASE.copy()
        accepted[2] = "99.75"
        self.assertTrue(any(r.rh == Decimal("99.75") and r.rl == 95
                            for r in detect_ranges("TEST", bars(accepted[:15]))))
        rejected = BASE.copy()
        rejected[2] = "99.74"
        self.assertFalse(any(r.rh == Decimal("99.74") and r.rl == 95
                             for r in detect_ranges("TEST", bars(rejected[:15]))))

    def test_open_gap_and_duplicate_candles_are_rejected(self):
        candles = bars(BASE)
        with self.assertRaisesRegex(ValueError, "gap-free"):
            detect_ranges("TEST", candles[:5] + candles[6:])
        with self.assertRaisesRegex(ValueError, "gap-free"):
            detect_ranges("TEST", candles[:5] + candles[4:])
        with self.assertRaisesRegex(ValueError, "completed"):
            detect_ranges("TEST", candles[:5] + [Candle(5 * HOUR_MS, Decimal("1"),
                Decimal("1"), Decimal("1"), Decimal("1"), closed=False)])

    def test_rule_version_changes_identity(self):
        candles = bars(BASE)
        one = detect_ranges("TEST", candles, RangeRules(version="a"))
        two = detect_ranges("TEST", candles, RangeRules(version="b"))
        self.assertNotEqual(one[0].id, two[0].id)
        default_exchange = detect_ranges("TEST", candles)
        other_exchange = detect_ranges("TEST", candles, exchange="Example exchange")
        self.assertNotEqual(default_exchange[0].id, other_exchange[0].id)


if __name__ == "__main__":
    unittest.main()
