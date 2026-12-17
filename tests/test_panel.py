import unittest

from range_detector.panel import group_active_ranges


def r(symbol, rid, detected):
    return {"id": rid, "symbol": symbol, "detected_ms": detected, "rh": "100", "rl": "95"}


class GroupActiveRangesTests(unittest.TestCase):
    def test_same_coin_listed_once_with_newest_first(self):
        active = [r("BAT-USDT-SWAP", "b1", 100), r("BAT-USDT-SWAP", "b2", 300), r("AVAX-USDT-SWAP", "a1", 200)]
        groups = group_active_ranges(active)
        self.assertEqual([g["symbol"] for g in groups], ["BAT-USDT-SWAP", "AVAX-USDT-SWAP"])
        self.assertEqual(groups[0]["count"], 2)
        self.assertEqual(groups[0]["latest"]["id"], "b2")
        self.assertEqual([row["id"] for row in groups[0]["ranges"]], ["b2", "b1"])

    def test_tie_sorted_by_symbol(self):
        groups = group_active_ranges([r("SOL-USDT-SWAP", "s", 100), r("ADA-USDT-SWAP", "a", 100)])
        self.assertEqual([g["symbol"] for g in groups], ["ADA-USDT-SWAP", "SOL-USDT-SWAP"])

    def test_empty_and_input_untouched(self):
        active = [r("BAT-USDT-SWAP", "b1", 100), r("BAT-USDT-SWAP", "b2", 300)]
        before = [row["id"] for row in active]
        self.assertEqual(group_active_ranges([]), [])
        group_active_ranges(active)
        self.assertEqual([row["id"] for row in active], before)
