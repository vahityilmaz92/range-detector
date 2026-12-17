import base64
import json
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from urllib.parse import parse_qs, unquote, urlparse

from range_detector.panel import (
    active_ranges_csv,
    coin_name,
    empty_state_html,
    evidence_html,
    evidence_items,
    feedback_label,
    filter_sort_groups,
    fmt_price,
    group_active_ranges,
    hero_html,
    openmarket_url,
    panel_coin_url,
    preview_svg,
    price_summary,
    range_option_label,
    range_position,
    range_table_html,
    range_width_pct,
    relative_time,
    stat_cards_html,
    symbol_from_query,
    ts,
)

HOUR_MS = 3_600_000
BASE = 1_699_999_200_000          # 2023-11-14 22:00 UTC → TSİ 15.11.2023 01:00
T0 = 1_700_000_000_000


def r(symbol, rid, detected):
    return {"id": rid, "symbol": symbol, "detected_ms": detected, "rh": "100", "rl": "95",
            "eq": "97.5", "start_ms": detected - 10 * HOUR_MS, "ended_ms": None}


def group(symbol, detected, start, rh, rl):
    latest = {"symbol": symbol, "detected_ms": detected, "start_ms": start, "rh": rh, "rl": rl}
    return {"symbol": symbol, "count": 1, "latest": latest, "ranges": [latest]}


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
        self.assertEqual(json.loads(unquote(raw)),
                         {"v": 1, "exchange": "OKEX_SWAP", "symbol": "AVAX-USDT-SWAP", "interval": "1h"})
        self.assertNotIn("{", url)
        self.assertNotIn('"', url)

    def test_openmarket_url_rejects_foreign_symbol(self):
        with self.assertRaises(ValueError):
            openmarket_url("BTCUSDT")


class FormattingTests(unittest.TestCase):
    def test_ts_and_dt_use_istanbul_time(self):
        ms = int(datetime(2026, 12, 17, 21, 30, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertEqual(ts(ms), "18.12.2026 00:30")
        self.assertEqual(ts(None), "—")

    def test_fmt_price_trims_to_six_significant_digits(self):
        self.assertEqual(fmt_price("5.60320"), "5.6032")
        self.assertEqual(fmt_price(Decimal("100")), "100")
        self.assertEqual(fmt_price("0"), "0")
        self.assertEqual(fmt_price("0.000123456789"), "0.000123457")
        self.assertEqual(fmt_price("1234567"), "1234570")
        self.assertEqual(fmt_price(Decimal("95.50")), "95.5")

    def test_relative_time_labels(self):
        now = 1_000_000_000
        self.assertEqual(relative_time(now, now), "az önce")
        self.assertEqual(relative_time(now, now - 59_000), "az önce")
        self.assertEqual(relative_time(now, now - 60_000), "1 dk önce")
        self.assertEqual(relative_time(now, now - 3_600_000), "1 sa önce")
        self.assertEqual(relative_time(now, now - 2 * 86_400_000), "2 gün önce")
        self.assertEqual(relative_time(now, None), "—")
        self.assertEqual(relative_time(now, now + 5_000), "az önce")

    def test_width_and_feedback_label(self):
        self.assertAlmostEqual(range_width_pct({"rh": "105", "rl": "100"}), 5.0)
        self.assertEqual(range_width_pct({"rh": "105", "rl": "0"}), 0.0)
        self.assertEqual(feedback_label("correct"), "Doğru")
        self.assertEqual(feedback_label("missed"), "Kaçırılan")
        self.assertEqual(feedback_label("bilinmeyen"), "bilinmeyen")


class FilterSortTests(unittest.TestCase):
    def raw(self):
        return [group("AVAX-USDT-SWAP", 300, 100, "110", "100"),   # genişlik %10
                group("SOL-USDT-SWAP", 200, 300, "105", "100"),    # genişlik %5
                group("ADA-USDT-SWAP", 100, 200, "120", "100")]    # genişlik %20

    def test_query_matches_coin_or_full_symbol_case_insensitively(self):
        self.assertEqual([g["symbol"] for g in filter_sort_groups(self.raw(), query="sol")], ["SOL-USDT-SWAP"])
        self.assertEqual([g["symbol"] for g in filter_sort_groups(self.raw(), query="avax-usdt")], ["AVAX-USDT-SWAP"])
        self.assertEqual(filter_sort_groups(self.raw(), query="yok"), [])

    def test_only_fresh_and_stale(self):
        fresh = {"ADA-USDT-SWAP"}
        self.assertEqual([g["symbol"] for g in filter_sort_groups(self.raw(), only="fresh", fresh_symbols=fresh)],
                         ["ADA-USDT-SWAP"])
        self.assertEqual([g["symbol"] for g in filter_sort_groups(self.raw(), only="stale", fresh_symbols=fresh)],
                         ["AVAX-USDT-SWAP", "SOL-USDT-SWAP"])

    def test_sort_width_start_and_symbol(self):
        raw = self.raw()
        self.assertEqual([g["symbol"] for g in filter_sort_groups(raw, sort="width")],
                         ["ADA-USDT-SWAP", "AVAX-USDT-SWAP", "SOL-USDT-SWAP"])
        self.assertEqual([g["symbol"] for g in filter_sort_groups(raw, sort="start")],
                         ["SOL-USDT-SWAP", "ADA-USDT-SWAP", "AVAX-USDT-SWAP"])
        self.assertEqual([g["symbol"] for g in filter_sort_groups(raw, sort="symbol")],
                         ["ADA-USDT-SWAP", "AVAX-USDT-SWAP", "SOL-USDT-SWAP"])

    def test_default_order_is_newest_detection_first(self):
        symbols = [g["symbol"] for g in filter_sort_groups(self.raw())]
        self.assertEqual(symbols, ["AVAX-USDT-SWAP", "SOL-USDT-SWAP", "ADA-USDT-SWAP"])

    def test_input_list_is_not_mutated(self):
        raw = self.raw()
        filter_sort_groups(raw, sort="width")
        self.assertEqual([g["symbol"] for g in raw], ["AVAX-USDT-SWAP", "SOL-USDT-SWAP", "ADA-USDT-SWAP"])


class CsvTests(unittest.TestCase):
    def test_header_and_row_values(self):
        groups = group_active_ranges([r("AVAX-USDT-SWAP", "a1", BASE + 10 * HOUR_MS),
                                      r("SOL-USDT-SWAP", "s1", BASE + 5 * HOUR_MS)])
        text = active_ranges_csv(groups, now_ms=BASE + 20 * HOUR_MS, fresh_symbols={"AVAX-USDT-SWAP"})
        lines = text.splitlines()
        self.assertEqual(lines[0], "Sembol;Range sayısı;RH;RL;Genişlik %;Başlangıç (TSİ);Tespit (TSİ);Durum")
        avax = lines[1].split(";")
        self.assertEqual(avax[0], "AVAX-USDT-SWAP")
        self.assertEqual(avax[1], "1")
        self.assertEqual(avax[4], "5.26")
        self.assertEqual(avax[-1], "Güncel")
        self.assertEqual(lines[2].split(";")[-1], "Veri gecikmiş")

    def test_only_header_when_groups_empty(self):
        self.assertEqual(active_ranges_csv([], now_ms=BASE), "Sembol;Range sayısı;RH;RL;Genişlik %;"
                                                              "Başlangıç (TSİ);Tespit (TSİ);Durum\r\n")


class PriceTests(unittest.TestCase):
    def candles(self, count=30):
        out = []
        for i in range(count):
            price = Decimal(100 + i)
            out.append(SimpleNamespace(open_ms=BASE + i * HOUR_MS, close_ms=BASE + i * HOUR_MS + HOUR_MS - 1,
                                       open=price, high=price + 1, low=price - 1, close=price))
        return out

    def test_price_summary_uses_last_24_candles(self):
        summary = price_summary(self.candles())
        self.assertEqual(summary["last"], 129.0)
        self.assertAlmostEqual(summary["change_24h_pct"], (129 - 105) / 105 * 100)
        self.assertEqual(summary["high_24h"], 130.0)
        self.assertEqual(summary["low_24h"], 105.0)

    def test_price_summary_handles_short_and_empty_history(self):
        self.assertEqual(price_summary([]), {"last": None, "change_24h_pct": None,
                                             "high_24h": None, "low_24h": None})
        summary = price_summary(self.candles(10))
        self.assertAlmostEqual(summary["change_24h_pct"], 9.0)
        self.assertEqual((summary["high_24h"], summary["low_24h"]), (110.0, 99.0))

    def test_range_position(self):
        position = range_position(101.0, "105", "100")
        self.assertAlmostEqual(position["pos_pct"], 20.0)
        self.assertAlmostEqual(position["to_rh_pct"], 4 / 101 * 100)
        self.assertAlmostEqual(position["to_rl_pct"], 1 / 101 * 100)
        self.assertEqual(range_position(101.0, "100", "100")["pos_pct"], 0.0)


class RangeOptionLabelTests(unittest.TestCase):
    def test_label_uses_short_price_and_day(self):
        row = {"rh": "5.60", "rl": "5.10", "start_ms": BASE + 10 * HOUR_MS}
        self.assertEqual(range_option_label(row), "RH 5.6 · RL 5.1 · 15.11")


class PreviewSvgTests(unittest.TestCase):
    def candles(self):
        out = []
        for i in range(30):
            price = Decimal("100") + Decimal(i % 5)
            out.append(SimpleNamespace(open_ms=T0 + i * HOUR_MS, close_ms=T0 + i * HOUR_MS + HOUR_MS - 1,
                                       high=price + 1, low=price - 1, open=price, close=price))
        return out

    def ranges(self):
        return [{"start_ms": T0, "rh": Decimal("106"), "rl": Decimal("98"),
                 "eq": Decimal("102"), "ended_ms": None}]

    def test_svg_has_close_line_and_range_levels(self):
        svg = preview_svg(self.candles(), self.ranges(), "AVAX")
        self.assertTrue(svg.startswith("<svg") and svg.rstrip().endswith("</svg>"))
        self.assertIn("<polyline", svg)
        self.assertEqual(svg.count("<line"), 3)
        self.assertIn("RH", svg)
        self.assertIn("RL", svg)
        self.assertIn("EQ", svg)
        self.assertIn("AVAX", svg)

    def test_no_candles_returns_placeholder(self):
        svg = preview_svg([], self.ranges(), "AVAX")
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("veri yok", svg)

    def test_single_candle_does_not_divide_by_zero(self):
        svg = preview_svg(self.candles()[:1], self.ranges(), "AVAX")
        self.assertIn("<svg", svg)

    def test_svg_escapes_symbol_text(self):
        svg = preview_svg(self.candles(), self.ranges(), "<AVAX&Co>")
        self.assertNotIn("<AVAX&Co>", svg)
        self.assertIn("&lt;AVAX&amp;Co&gt;", svg)

    def test_light_theme_uses_light_palette(self):
        svg = preview_svg(self.candles(), self.ranges(), "AVAX", theme="light")
        self.assertIn("#0284C7", svg)
        self.assertNotIn("#38BDF8", svg)


class EvidenceTests(unittest.TestCase):
    def test_items_cover_rules_and_values(self):
        candles = []
        for i in range(20):
            price = Decimal("100")
            candles.append(SimpleNamespace(open_ms=BASE + i * HOUR_MS, close_ms=BASE + i * HOUR_MS + HOUR_MS - 1,
                                           open=price, high=price + 1, low=price - 1, close=price))
        candles[2].high = Decimal("106")
        candles[9].high = Decimal("105")
        candles[1].low = Decimal("95")
        candles[10].low = Decimal("95.5")
        selected = {
            "id": "r1", "symbol": "AVAX-USDT-SWAP", "rh": "106", "rl": "95", "eq": "100.5",
            "start_ms": BASE + HOUR_MS, "detected_ms": BASE + 12 * HOUR_MS,
            "first_seen_ms": BASE + 12 * HOUR_MS + 1000, "ended_ms": None, "rule_version": "1.0+test",
            "upper_touch_ms": json.dumps([BASE + 2 * HOUR_MS, BASE + 9 * HOUR_MS]),
            "lower_touch_ms": json.dumps([BASE + HOUR_MS, BASE + 10 * HOUR_MS]),
        }
        items = evidence_items(selected, candles)
        self.assertEqual([item["rule"] for item in items],
                         ["RNG-002", "RNG-002", "RNG-003", "RNG-003", "RNG-004", "RNG-005",
                          "RNG-006", "RNG-007", "RNG-008", "—", "—", "—"])
        by_label = {item["label"]: item["value"] for item in items}
        self.assertEqual(by_label["Üst temaslar"], "15.11.2023 03:00 · 15.11.2023 10:00")
        self.assertEqual(by_label["Üst bant"], "6 ara mum · ikinci tepe 105 · fark %0.94")
        self.assertEqual(by_label["Alt bant"], "8 ara mum · ikinci dip 95.5 · fark %0.53")
        self.assertEqual(by_label["Genişlik"], "%11.58 (en az %5)")
        self.assertEqual(by_label["EQ geçişi"],
                         "Üst temaslar arası en düşük fitil 99 · alt temaslar arası en yüksek fitil 106")
        self.assertEqual(by_label["Sona erme"], "Geçerli")
        self.assertEqual(by_label["Kural sürümü"], "1.0+test")


class HtmlComponentTests(unittest.TestCase):
    def test_hero_escapes_text_and_keeps_trusted_chips(self):
        html = hero_html("Başlık <x>", "Alt & açıklama",
                         [("<b>Veri güncel</b> · 3/3", "ok"), ("Kural <b>1.0</b>", "")])
        self.assertIn("Başlık &lt;x&gt;", html)
        self.assertIn("Alt &amp; açıklama", html)
        self.assertIn('<span class="rd-chip ok"><b>Veri güncel</b> · 3/3</span>', html)
        self.assertIn('<span class="rd-chip">Kural <b>1.0</b></span>', html)
        self.assertEqual(html.count('class="rd-hero"'), 1)

    def test_stat_cards_render_tone_and_sub(self):
        html = stat_cards_html([
            {"label": "Güncel veri", "value": "40/40", "sub": "tüm piyasalar güncel"},
            {"label": "24 saat değişim", "value": "+2.50%", "sub": "24s aralık 1 – 2", "tone": "pos"},
        ])
        self.assertEqual(html.count('class="rd-card"'), 2)
        self.assertIn('<div class="rd-card-value pos">+2.50%</div>', html)
        self.assertIn('<div class="rd-card-sub">tüm piyasalar güncel</div>', html)
        self.assertNotIn('class="rd-card-value "', html)

    def test_empty_state_escapes(self):
        html = empty_state_html("Yok <b>", "Filtreyi & ara")
        self.assertIn("Yok &lt;b&gt;", html)
        self.assertIn("Filtreyi &amp; ara", html)

    def test_evidence_html_marks_rules_and_escapes_values(self):
        html = evidence_html([
            {"rule": "RNG-005", "label": "Genişlik", "value": "%11.58 <en az %5>"},
            {"rule": "—", "label": "Sona erme", "value": "Geçerli"},
        ])
        self.assertEqual(html.count('class="rd-ev"'), 2)
        self.assertIn('<span class="rd-rule">RNG-005</span>', html)
        self.assertIn("%11.58 &lt;en az %5&gt;", html)
        self.assertEqual(html.count("rd-rule"), 1)


class RangeTableTests(unittest.TestCase):
    def rows(self):
        return [
            {"label": "AVAX", "badge": "AV", "href": "?symbol=AVAX-USDT-SWAP&view=coin",
             "preview": '<svg xmlns="http://www.w3.org/2000/svg"></svg>',
             "cells": ["1", "5.6", "5.1", "9.80", "10.12.2026 00:00", "3 sa önce", "Güncel"],
             "tone": "ok"},
            {"label": "<b>X&Y</b>", "badge": "&X", "href": "?symbol=X-USDT-SWAP&view=coin",
             "preview": "<svg></svg>",
             "cells": ["2", "1", "1", "0.00", "-", "-", "Veri gecikmiş"], "tone": "warn"},
        ]

    def test_table_has_one_row_per_coin_hover_anchor_and_pills(self):
        html = range_table_html(["Piyasa", "Range", "RH", "RL", "Genişlik %", "Başlangıç (TSİ)",
                                 "Tespit", "Durum"], self.rows())
        self.assertEqual(html.count("<tr>"), 3)
        self.assertEqual(html.count('target="_blank"'), 2)
        self.assertEqual(html.count('class="rd-preview"'), 2)
        self.assertEqual(html.count('class="rd-pill ok"'), 1)
        self.assertEqual(html.count('class="rd-pill warn"'), 1)
        self.assertIn('<span class="rd-coin-badge">AV</span>', html)
        first_href = html.index("?symbol=AVAX-USDT-SWAP&amp;view=coin")
        preview = html.index('class="rd-preview"')
        anchor_end = html.index("</a>")
        self.assertLess(first_href, preview)
        self.assertLess(preview, anchor_end)
        self.assertIn("Durum", html)
        self.assertIn('<th>Piyasa</th>', html)
        self.assertIn('<th class="num">RH</th>', html)

    def test_cells_label_and_badge_are_escaped(self):
        html = range_table_html(["Piyasa", "Durum"], self.rows())
        self.assertIn("&lt;b&gt;X&amp;Y&lt;/b&gt;", html)
        self.assertNotIn("<b>X&Y</b>", html)
        self.assertIn('<span class="rd-coin-badge">&amp;X</span>', html)

    def test_preview_svg_embedded_as_base64_image(self):
        html = range_table_html(["Piyasa"], self.rows())
        marker = "data:image/svg+xml;base64,"
        self.assertEqual(html.count(marker), 2)
        start = html.index(marker) + len(marker)
        end = html.index('"', start)
        self.assertEqual(base64.b64decode(html[start:end]).decode("utf-8"),
                         '<svg xmlns="http://www.w3.org/2000/svg"></svg>')
        self.assertNotIn("<svg", html)


if __name__ == "__main__":
    unittest.main()
