"""Read-only OKX public OHLCV adapter."""

from __future__ import annotations

import json
import time
from decimal import Decimal
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .engine import Candle, HOUR_MS

BASE_URL = "https://www.okx.com"


class OKXError(RuntimeError):
    pass


def _get(path: str, params: dict[str, str | int]) -> list[list[str]]:
    url = BASE_URL + path + "?" + urlencode(params)
    request = Request(url, headers={"User-Agent": "RangeDetector/1.0", "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=15) as response:
                payload = json.load(response)
            if payload.get("code") != "0" or not isinstance(payload.get("data"), list):
                raise OKXError(f'OKX response: {payload.get("code")} {payload.get("msg")}')
            return payload["data"]
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OKXError) as exc:
            if attempt == 2:
                raise OKXError(str(exc)) from exc
            time.sleep(1.5 * (attempt + 1))
    raise AssertionError("unreachable")


def _parse(rows: list[list[str]]) -> list[Candle]:
    parsed: dict[int, Candle] = {}
    for row in rows:
        if len(row) < 9:
            raise OKXError("Incomplete OKX candle row")
        open_ms = int(row[0])
        if open_ms % HOUR_MS:
            raise OKXError("Unexpected non-hourly candle")
        if row[8] not in ("0", "1"):
            raise OKXError("Unknown candle confirmation flag")
        if row[8] == "0":
            continue
        parsed[open_ms] = Candle(
            open_ms, Decimal(row[1]), Decimal(row[2]), Decimal(row[3]),
            Decimal(row[4]), Decimal(row[5]), closed=True,
        )
    return sorted(parsed.values(), key=lambda candle: candle.open_ms)


def fetch_latest(symbol: str, limit: int = 10) -> list[Candle]:
    return _parse(_get("/api/v5/market/candles", {"instId": symbol, "bar": "1H", "limit": limit}))


def fetch_history(symbol: str, oldest_needed_ms: int) -> list[Candle]:
    """Page backwards to a desired open time using OKX's public endpoints."""
    found: dict[int, Candle] = {}
    cursor: int | None = None
    while True:
        params: dict[str, str | int] = {"instId": symbol, "bar": "1H", "limit": 300}
        if cursor is not None:
            params["after"] = cursor
        rows = _get("/api/v5/market/candles" if cursor is None else "/api/v5/market/history-candles", params)
        candles = _parse(rows)
        if not candles:
            break
        for candle in candles:
            if candle.open_ms >= oldest_needed_ms:
                found[candle.open_ms] = candle
        oldest = candles[0].open_ms
        if oldest <= oldest_needed_ms or cursor == oldest:
            break
        cursor = oldest
        time.sleep(0.15)  # below the history endpoint's public IP limit
    return sorted(found.values(), key=lambda candle: candle.open_ms)
