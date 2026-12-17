import json
import unittest
from urllib.parse import parse_qs, unquote, urlparse

from range_detector.panel import (
    coin_name,
    group_active_ranges,
    openmarket_url,
    panel_coin_url,
    symbol_from_query,
)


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


class LinkHelperTests(unittest.TestCase):
    def test_coin_name_and_panel_link(self):
        self.assertEqual(coin_name("AVAX-USDT-SWAP"), "AVAX")
        self.assertEqual(panel_coin_url("AVAX-USDT-SWAP"), "?symbol=AVAX-USDT-SWAP&view=coin")

    def test_symbol_from_query_only_tracked(self):
        symbols = ("AVAX-USDT-SWAP", "SOL-USDT-SWAP")
        self.assertEqual(symbol_from_query({"symbol": "SOL-USDT-SWAP"}, symbols), "SOL-USDT-SWAP")
        self.assertEqual(symbol_from_query({"symbol": ["SOL-USDT-SWAP"]}, symbols), "SOL-USDT-SWAP")
        self.assertIsNone(symbol_from_query({"symbol": "BTC-USDT-SWAP"}, symbols))
        self.assertIsNone(symbol_from_query({}, symbols))
        self.assertIsNone(symbol_from_query({"symbol": ""}, symbols))

    def test_openmarket_url_encodes_launch_intent(self):
        url = openmarket_url("AVAX-USDT-SWAP")
        parsed = urlparse(url)
        self.assertEqual((parsed.scheme, parsed.netloc, parsed.path), ("https", "openmarket.xyz", "/chart/"))
        raw = parse_qs(parsed.query)["chartSymbol"][0]
        self.assertEqual(unquote(raw) if "%7B" in raw else raw,
                         json.dumps({"v": 1, "exchange": "OKEX_SWAP", "symbol": "AVAX-USDT-SWAP", "interval": "1h"},
                                    separators=(",", ":")))
        self.assertEqual(json.loads(unquote(raw)),
                         {"v": 1, "exchange": "OKEX_SWAP", "symbol": "AVAX-USDT-SWAP", "interval": "1h"})
        self.assertNotIn("{", url)
        self.assertNotIn('"', url)

    def test_openmarket_url_rejects_foreign_symbol(self):
        with self.assertRaises(ValueError):
            openmarket_url("BTCUSDT")
