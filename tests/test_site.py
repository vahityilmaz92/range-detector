import unittest
from decimal import Decimal

from range_detector.engine import Candle, RangeRecord, RangeRules
from range_detector.settings import Settings
from range_detector.site import build_payload, render_html

HOUR = 3_600_000
T0 = 1_800_000_000_000 - (1_800_000_000_000 % HOUR)


def candle(i, price="100"):
    p = Decimal(price)
    return Candle(T0 + i * HOUR, p, p + 1, p - 1, p, Decimal("1"), True)


def rec(rid, rh, rl, ended_ms=None):
    return RangeRecord(
        id=rid, exchange="OKX", symbol="AAA-USDT-SWAP", market_type="USDT perpetual swap",
        timeframe="1H", rh=Decimal(rh), rl=Decimal(rl), eq=(Decimal(rh) + Decimal(rl)) / 2,
        start_ms=T0, detected_ms=T0 + 10 * HOUR, ended_ms=ended_ms,
        upper_touch_ms=(T0 + HOUR, T0 + 4 * HOUR), lower_touch_ms=(T0 + 2 * HOUR, T0 + 5 * HOUR),
        rule_version="1.0+abc",
    )


class SitePayloadTests(unittest.TestCase):
    def settings(self):
        return Settings(("AAA-USDT-SWAP",), 60, 60, RangeRules(version="1.0+abc"))

    def test_keeps_only_active_ranges_and_width(self):
        candles = [candle(i) for i in range(10)]
        ends = candles[-1].close_ms
        payload = build_payload(
            self.settings(), {"AAA-USDT-SWAP": candles},
            {"AAA-USDT-SWAP": [rec("a1", "110", "100"), rec("e1", "120", "100", ended_ms=ends)]},
            ends + HOUR, {},
        )
        active = payload["symbols"][0]["active"]
        self.assertEqual([r["id"] for r in active], ["a1"])
        self.assertEqual(active[0]["width_pct"], 10.0)

    def test_stale_and_error_states(self):
        candles = [candle(i) for i in range(10)]
        ends = candles[-1].close_ms
        fresh = build_payload(self.settings(), {"AAA-USDT-SWAP": candles},
                              {"AAA-USDT-SWAP": []}, ends + HOUR, {})
        self.assertEqual(fresh["symbols"][0]["state"], "ok")
        self.assertEqual(fresh["fresh_count"], 1)
        stale = build_payload(self.settings(), {"AAA-USDT-SWAP": candles},
                              {"AAA-USDT-SWAP": []}, ends + 3 * HOUR, {})
        self.assertEqual(stale["symbols"][0]["state"], "stale")
        err = build_payload(self.settings(), {}, {}, ends, {"AAA-USDT-SWAP": "OKX error"})
        self.assertEqual(err["symbols"][0]["state"], "error")

    def test_render_html_embeds_data_and_escapes_script(self):
        payload = build_payload(
            self.settings(), {"AAA-USDT-SWAP": [candle(i) for i in range(10)]},
            {"AAA-USDT-SWAP": [rec("a1", "110", "100")]},
            T0 + 12 * HOUR, {"AAA-USDT-SWAP": "</script><script>alert(1)</script>"},
        )
        page = render_html(payload)
        self.assertIn('<script id="data" type="application/json">', page)
        self.assertIn("Range dedektörü", page)
        self.assertIn("cdn.plot.ly", page)
        self.assertNotIn("</script><script>alert(1)", page)
        self.assertEqual(page.count("<script"), 3)  # plotly cdn + data + uygulama kodu


if __name__ == "__main__":
    unittest.main()
