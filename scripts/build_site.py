"""OKX 1H verisini çekip geçerli range'lerden statik GitHub Pages sitesi üretir."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from range_detector.engine import HOUR_MS, detect_ranges
from range_detector.okx import OKXError, fetch_history, fetch_latest
from range_detector.settings import load_settings
from range_detector.site import build_payload, render_html


def collect(settings):
    now_ms = int(time.time() * 1000)
    oldest_needed_ms = now_ms - settings.history_days * 24 * HOUR_MS
    candles_by_symbol, ranges_by_symbol, errors = {}, {}, {}
    for symbol in settings.symbols:
        try:
            by_time = {c.open_ms: c for c in fetch_history(symbol, oldest_needed_ms)}
            for candle in fetch_latest(symbol, 10):
                by_time[candle.open_ms] = candle
            candles = [by_time[key] for key in sorted(by_time)]
            candles_by_symbol[symbol] = candles
            ranges_by_symbol[symbol] = detect_ranges(symbol, candles, settings.rules)
        except (OKXError, ValueError) as exc:
            errors[symbol] = str(exc)
    return now_ms, candles_by_symbol, ranges_by_symbol, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static range page")
    parser.add_argument("--out", default="site", help="Output directory")
    args = parser.parse_args()
    settings = load_settings()
    now_ms, candles, ranges, errors = collect(settings)
    if len(errors) == len(settings.symbols):
        print("All symbols failed:", errors, file=sys.stderr)
        return 1
    payload = build_payload(settings, candles, ranges, now_ms, errors)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "data.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    (out / "index.html").write_text(render_html(payload), encoding="utf-8")
    active = sum(len(s["active"]) for s in payload["symbols"])
    print(f"symbols={payload['fresh_count']}/{payload['symbol_count']} active_ranges={active} errors={len(errors)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
