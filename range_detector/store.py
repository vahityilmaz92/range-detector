"""SQLite journal for candles, immutable range events, and human feedback."""

from __future__ import annotations

import json
import sqlite3
import time
from decimal import Decimal
from pathlib import Path

from .engine import Candle, RangeRecord


class DataRevisionError(RuntimeError):
    pass


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path, timeout=30)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS candles (
                symbol TEXT NOT NULL, open_ms INTEGER NOT NULL,
                o TEXT NOT NULL, h TEXT NOT NULL, l TEXT NOT NULL, c TEXT NOT NULL,
                volume TEXT NOT NULL, received_ms INTEGER NOT NULL,
                PRIMARY KEY (symbol, open_ms)
            );
            CREATE TABLE IF NOT EXISTS ranges (
                id TEXT PRIMARY KEY, symbol TEXT NOT NULL, rh TEXT NOT NULL,
                rl TEXT NOT NULL, eq TEXT NOT NULL, start_ms INTEGER NOT NULL,
                detected_ms INTEGER NOT NULL, ended_ms INTEGER,
                upper_touch_ms TEXT NOT NULL, lower_touch_ms TEXT NOT NULL,
                rule_version TEXT NOT NULL, first_seen_ms INTEGER NOT NULL,
                last_seen_ms INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS ranges_by_symbol ON ranges(symbol, rule_version, ended_ms);
            CREATE TABLE IF NOT EXISTS range_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, range_id TEXT NOT NULL,
                event_ms INTEGER NOT NULL, event_type TEXT NOT NULL,
                recorded_ms INTEGER NOT NULL, detail TEXT NOT NULL,
                UNIQUE(range_id, event_type, event_ms)
            );
            CREATE TABLE IF NOT EXISTS scan_status (
                symbol TEXT PRIMARY KEY, state TEXT NOT NULL, checked_ms INTEGER NOT NULL,
                latest_closed_ms INTEGER, candle_count INTEGER NOT NULL,
                range_count INTEGER NOT NULL, error TEXT
            );
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT, range_id TEXT NOT NULL,
                label TEXT NOT NULL, note TEXT NOT NULL, created_ms INTEGER NOT NULL
            );
        """)

    def close(self) -> None:
        self.connection.close()

    def insert_candles(self, symbol: str, candles: list[Candle]) -> int:
        now = int(time.time() * 1000)
        inserted = 0
        with self.connection:
            for candle in candles:
                old = self.connection.execute(
                    "SELECT o,h,l,c FROM candles WHERE symbol=? AND open_ms=?",
                    (symbol, candle.open_ms),
                ).fetchone()
                values = tuple(map(str, (candle.open, candle.high, candle.low, candle.close)))
                if old:
                    if tuple(Decimal(old[key]) for key in ("o", "h", "l", "c")) != (
                        candle.open, candle.high, candle.low, candle.close
                    ):
                        raise DataRevisionError(f"OKX revised {symbol} candle {candle.open_ms}")
                    continue
                self.connection.execute(
                    "INSERT INTO candles VALUES (?,?,?,?,?,?,?,?)",
                    (symbol, candle.open_ms, *values, str(candle.volume), now),
                )
                inserted += 1
        return inserted

    def load_candles(self, symbol: str) -> list[Candle]:
        rows = self.connection.execute(
            "SELECT * FROM candles WHERE symbol=? ORDER BY open_ms", (symbol,)
        ).fetchall()
        return [Candle(row["open_ms"], *(Decimal(row[key]) for key in ("o", "h", "l", "c", "volume")))
                for row in rows]

    def latest_open_ms(self, symbol: str) -> int | None:
        row = self.connection.execute("SELECT MAX(open_ms) AS value FROM candles WHERE symbol=?", (symbol,)).fetchone()
        return row["value"]

    def oldest_open_ms(self, symbol: str) -> int | None:
        row = self.connection.execute("SELECT MIN(open_ms) AS value FROM candles WHERE symbol=?", (symbol,)).fetchone()
        return row["value"]

    def save_ranges(self, records: list[RangeRecord]) -> None:
        now = int(time.time() * 1000)
        with self.connection:
            for item in records:
                old = self.connection.execute("SELECT ended_ms FROM ranges WHERE id=?", (item.id,)).fetchone()
                if old is None:
                    self.connection.execute(
                        "INSERT INTO ranges VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (item.id, item.symbol, str(item.rh), str(item.rl), str(item.eq),
                         item.start_ms, item.detected_ms, item.ended_ms,
                         json.dumps(item.upper_touch_ms), json.dumps(item.lower_touch_ms),
                         item.rule_version, now, now),
                    )
                    self._event(item.id, item.detected_ms, "detected", "Four confirmed touches and EQ crossings")
                    if item.ended_ms is not None:
                        self._event(item.id, item.ended_ms, "ended", "1H close outside RH/RL")
                else:
                    if old["ended_ms"] is None and item.ended_ms is not None:
                        self.connection.execute("UPDATE ranges SET ended_ms=?,last_seen_ms=? WHERE id=?",
                                                (item.ended_ms, now, item.id))
                        self._event(item.id, item.ended_ms, "ended", "1H close outside RH/RL")
                    else:
                        self.connection.execute("UPDATE ranges SET last_seen_ms=? WHERE id=?", (now, item.id))

    def _event(self, range_id: str, event_ms: int, event_type: str, detail: str) -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO range_events(range_id,event_ms,event_type,recorded_ms,detail) VALUES (?,?,?,?,?)",
            (range_id, event_ms, event_type, int(time.time() * 1000), detail),
        )

    def set_status(self, symbol: str, state: str, latest_closed_ms: int | None,
                   candle_count: int, range_count: int, error: str | None = None) -> None:
        with self.connection:
            self.connection.execute("""
                INSERT INTO scan_status VALUES (?,?,?,?,?,?,?)
                ON CONFLICT(symbol) DO UPDATE SET state=excluded.state,
                  checked_ms=excluded.checked_ms, latest_closed_ms=excluded.latest_closed_ms,
                  candle_count=excluded.candle_count, range_count=excluded.range_count,
                  error=excluded.error
            """, (symbol, state, int(time.time() * 1000), latest_closed_ms,
                  candle_count, range_count, error))

    def add_feedback(self, range_id: str, label: str, note: str) -> None:
        if label not in {"correct", "incorrect", "uncertain", "missed"}:
            raise ValueError("Unknown feedback label")
        with self.connection:
            self.connection.execute(
                "INSERT INTO feedback(range_id,label,note,created_ms) VALUES (?,?,?,?)",
                (range_id, label, note.strip(), int(time.time() * 1000)),
            )

    def load_feedback(self, range_id: str) -> list[dict]:
        """Bir range için kayıtlı değerlendirmeleri en yeniden eskiye döndürür."""
        rows = self.connection.execute(
            "SELECT label, note, created_ms FROM feedback WHERE range_id=? ORDER BY created_ms DESC, id DESC",
            (range_id,),
        ).fetchall()
        return [dict(row) for row in rows]
