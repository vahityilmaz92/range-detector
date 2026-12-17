"""Public-data scanner. Run once for a check or watch continuously."""

from __future__ import annotations

import argparse
import logging
import time

from .engine import HOUR_MS, detect_ranges
from .okx import fetch_history, fetch_latest
from .settings import DB_PATH, Settings, load_settings
from .store import Store

LOG = logging.getLogger("range_detector.scanner")


def scan_symbol(store: Store, symbol: str, settings: Settings) -> tuple[int, int]:
    now_ms = int(time.time() * 1000)
    oldest_needed_ms = now_ms - settings.history_days * 24 * HOUR_MS
    previous = store.latest_open_ms(symbol)
    oldest = store.oldest_open_ms(symbol)
    if oldest is None or oldest > oldest_needed_ms + HOUR_MS:
        new_candles = fetch_history(symbol, oldest_needed_ms)
        store.insert_candles(symbol, new_candles)
        LOG.info("%s: history %d closed candles", symbol, len(new_candles))
    recent = fetch_latest(symbol, 10)
    if previous is not None and recent and recent[0].open_ms > previous + HOUR_MS:
        missing = fetch_history(symbol, previous + HOUR_MS)
        store.insert_candles(symbol, missing)
        LOG.info("%s: repaired gap with %d candles", symbol, len(missing))
    store.insert_candles(symbol, recent)
    candles = store.load_candles(symbol)
    if not candles:
        raise RuntimeError("No completed OKX candles")
    ranges = detect_ranges(symbol, candles, settings.rules)
    store.save_ranges(ranges)
    latest_closed_ms = candles[-1].close_ms
    active = sum(item.ended_ms is None for item in ranges)
    state = "stale" if now_ms - latest_closed_ms > 2 * HOUR_MS else "ok"
    store.set_status(symbol, state, latest_closed_ms, len(candles), active,
                     "Latest completed candle is over 2 hours old" if state == "stale" else None)
    LOG.info("%s: %d candles, %d active ranges, latest close %d, %s",
             symbol, len(candles), active, latest_closed_ms, state)
    return len(candles), active


def scan_all(settings: Settings | None = None) -> None:
    settings = settings or load_settings()
    store = Store(DB_PATH)
    try:
        for symbol in settings.symbols:
            try:
                scan_symbol(store, symbol, settings)
            except Exception as exc:
                latest = store.latest_open_ms(symbol)
                store.set_status(symbol, "error", latest + HOUR_MS if latest else None,
                                 len(store.load_candles(symbol)), 0, str(exc))
                LOG.exception("%s: scan failed", symbol)
    finally:
        store.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Scan OKX 1H ranges")
    parser.add_argument("--once", action="store_true", help="Scan one cycle and exit")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    while True:
        started = time.monotonic()
        scan_all()
        if args.once:
            break
        settings = load_settings()
        time.sleep(max(1, settings.poll_seconds - (time.monotonic() - started)))


if __name__ == "__main__":
    main()
