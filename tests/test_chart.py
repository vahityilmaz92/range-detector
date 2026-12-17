import json
import unittest
from decimal import Decimal
from types import SimpleNamespace

from range_detector.chart import build_chart
from range_detector.panel_style import THEMES

HOUR_MS = 3_600_000
BASE = 1_699_999_200_000


def make_candles(n=60):
    out = []
    for i in range(n):
        price = Decimal(100 + (i % 7))
        out.append(SimpleNamespace(open_ms=BASE + i * HOUR_MS, close_ms=BASE + i * HOUR_MS + HOUR_MS - 1,
                                   open=price, high=price + 1, low=price - 1, close=price, volume=Decimal("5")))
    return out


def make_range(rid="r1", start_h=5, rh="106", rl="95", eq="100.5", ended_ms=None):
    return {"id": rid, "symbol": "AVAX-USDT-SWAP", "rh": rh, "rl": rl, "eq": eq,
            "start_ms": BASE + start_h * HOUR_MS, "detected_ms": BASE + 20 * HOUR_MS,
            "ended_ms": ended_ms,
            "upper_touch_ms": json.dumps([BASE + 6 * HOUR_MS, BASE + 14 * HOUR_MS]),
            "lower_touch_ms": json.dumps([BASE + 4 * HOUR_MS, BASE + 16 * HOUR_MS]),
            "rule_version": "1.0+test", "first_seen_ms": BASE + 20 * HOUR_MS}


class BuildChartTests(unittest.TestCase):
    def test_selected_range_gets_band_lines_start_marker_and_touches(self):
        fig = build_chart("AVAX-USDT-SWAP", make_candles(), [], make_range(), "dark")
        self.assertEqual(len(fig.layout.shapes), 5)          # bant + RH/RL/EQ + başlangıç
        self.assertEqual(len(fig.data), 3)                   # mum + üst temas + alt temas
        self.assertEqual(fig.data[0].type, "candlestick")
        self.assertEqual(fig.data[1].mode, "markers")
        self.assertEqual(fig.data[2].mode, "markers")
        self.assertEqual(fig.layout.yaxis.side, "right")
        self.assertEqual(fig.layout.paper_bgcolor, THEMES["dark"]["bg"])
        self.assertEqual(fig.layout.height, 640)
        self.assertTrue(any("RH" in str(item.text) for item in fig.layout.annotations))

    def test_all_active_ranges_get_three_lines_each(self):
        ranges = [make_range("r1"), make_range("r2", start_h=7)]
        fig = build_chart("AVAX-USDT-SWAP", make_candles(), ranges, None, "dark")
        self.assertEqual(len(fig.layout.shapes), 6)
        self.assertEqual(len(fig.data), 1)

    def test_light_theme_and_empty_range_list(self):
        fig = build_chart("AVAX-USDT-SWAP", make_candles(), [], None, "light")
        self.assertEqual(len(fig.layout.shapes), 0)
        self.assertEqual(fig.layout.paper_bgcolor, THEMES["light"]["bg"])


if __name__ == "__main__":
    unittest.main()
