import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from range_detector.engine import HOUR_MS, detect_ranges
from range_detector.store import DataRevisionError, Store
from test_engine import BASE, bars


class StoreTests(unittest.TestCase):
    def test_ranges_keep_first_seen_and_append_end_event_once(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "test.sqlite3")
            try:
                candles = bars(BASE)
                self.assertEqual(store.insert_candles("TEST", candles), len(candles))
                self.assertEqual(store.insert_candles("TEST", candles), 0)
                revised = replace(candles[0], high=candles[0].high + 1,
                                  close=candles[0].close + 1)
                with self.assertRaises(DataRevisionError):
                    store.insert_candles("TEST", [revised])
                active = next(r for r in detect_ranges("TEST", candles) if r.rh == 100 and r.rl == 95)
                store.save_ranges([active])
                first_seen = store.connection.execute(
                    "SELECT first_seen_ms FROM ranges WHERE id=?", (active.id,)
                ).fetchone()[0]
                store.save_ranges([active])
                ended = replace(active, ended_ms=18 * HOUR_MS)
                store.save_ranges([ended])
                store.save_ranges([ended])
                events = store.connection.execute(
                    "SELECT event_type FROM range_events WHERE range_id=? ORDER BY id", (active.id,)
                ).fetchall()
                self.assertEqual([row[0] for row in events], ["detected", "ended"])
                self.assertEqual(store.connection.execute(
                    "SELECT first_seen_ms FROM ranges WHERE id=?", (active.id,)
                ).fetchone()[0], first_seen)
                store.add_feedback("missing:TEST", "missed", "RH 100, RL 95")
                self.assertEqual(store.connection.execute(
                    "SELECT label FROM feedback WHERE range_id='missing:TEST'"
                ).fetchone()[0], "missed")
            finally:
                store.close()

    def test_load_feedback_returns_newest_first(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "test.sqlite3")
            try:
                self.assertEqual(store.load_feedback("yok"), [])
                store.add_feedback("r1", "correct", "iyi")
                store.add_feedback("r1", "incorrect", "aslinda degil")
                rows = store.load_feedback("r1")
                self.assertEqual([row["label"] for row in rows], ["incorrect", "correct"])
                self.assertEqual(rows[0]["note"], "aslinda degil")
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()
