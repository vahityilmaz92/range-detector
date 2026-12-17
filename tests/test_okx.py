import unittest

from range_detector.okx import OKXError, _parse


def row(open_ms: str, confirm: str) -> list[str]:
    return [open_ms, "10", "11", "9", "10.5", "100", "0", "0", confirm]


class OKXAdapterTests(unittest.TestCase):
    def test_open_candle_is_not_sent_to_engine(self):
        candles = _parse([row("3600000", "0"), row("0", "1")])
        self.assertEqual([c.open_ms for c in candles], [0])
        self.assertTrue(candles[0].closed)

    def test_unknown_confirmation_and_nonhourly_time_are_rejected(self):
        with self.assertRaises(OKXError):
            _parse([row("0", "unknown")])
        with self.assertRaises(OKXError):
            _parse([row("1000", "1")])


if __name__ == "__main__":
    unittest.main()
