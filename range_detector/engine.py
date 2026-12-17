"""Pure range rules. No exchange, UI, clock, or storage dependencies."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from typing import Sequence

HOUR_MS = 3_600_000


@dataclass(frozen=True, slots=True)
class RangeRules:
    version: str = "1.0"
    min_width_pct: Decimal = Decimal("0.05")
    equal_tolerance_pct: Decimal = Decimal("0.02")
    min_intervening_candles: int = 6
    pivot_side_candles: int = 2

    def __post_init__(self) -> None:
        if (not self.version or self.min_width_pct < 0 or self.equal_tolerance_pct < 0
                or self.min_intervening_candles < 0 or self.pivot_side_candles < 1):
            raise ValueError("Invalid range rules")


@dataclass(frozen=True, slots=True)
class Candle:
    open_ms: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal = Decimal("0")
    closed: bool = True

    @property
    def close_ms(self) -> int:
        return self.open_ms + HOUR_MS


@dataclass(frozen=True, slots=True)
class Pivot:
    index: int
    price: Decimal


@dataclass(frozen=True, slots=True)
class RangeRecord:
    id: str
    exchange: str
    symbol: str
    market_type: str
    timeframe: str
    rh: Decimal
    rl: Decimal
    eq: Decimal
    start_ms: int
    detected_ms: int
    ended_ms: int | None
    upper_touch_ms: tuple[int, int]
    lower_touch_ms: tuple[int, int]
    rule_version: str = "1.0"

    @property
    def status(self) -> str:
        return "ended" if self.ended_ms is not None else "active"

    @property
    def end_reason(self) -> str | None:
        return "1H close outside RH/RL" if self.ended_ms is not None else None


def _validate(candles: Sequence[Candle]) -> None:
    previous = None
    for candle in candles:
        if not candle.closed:
            raise ValueError("Engine accepts completed candles only")
        if previous is not None and candle.open_ms != previous + HOUR_MS:
            raise ValueError("Candles must be unique, ordered, and gap-free at 1H")
        if candle.low <= 0 or not (candle.low <= candle.open <= candle.high):
            raise ValueError("Invalid OHLC candle")
        if not candle.low <= candle.close <= candle.high:
            raise ValueError("Invalid OHLC candle")
        previous = candle.open_ms


def _pivots(candles: Sequence[Candle], side: int) -> tuple[list[Pivot], list[Pivot]]:
    highs: list[Pivot] = []
    lows: list[Pivot] = []
    for i in range(side, len(candles) - side):
        bar = candles[i]
        # Earliest candle wins when a plateau has identical wick tips.
        if (all(bar.high > candles[j].high for j in range(i - side, i))
                and all(bar.high >= candles[j].high for j in range(i + 1, i + side + 1))):
            highs.append(Pivot(i, bar.high))
        if (all(bar.low < candles[j].low for j in range(i - side, i))
                and all(bar.low <= candles[j].low for j in range(i + 1, i + side + 1))):
            lows.append(Pivot(i, bar.low))
    return highs, lows


def _upper_options(candles: Sequence[Candle], highs: list[Pivot], rules: RangeRules) -> dict[int, list[tuple[Pivot, Decimal]]]:
    options: dict[int, list[tuple[Pivot, Decimal]]] = {}
    for first in highs:
        matches = []
        for second in highs:
            if second.index - first.index < rules.min_intervening_candles + 1:
                continue
            difference = first.price - second.price
            if Decimal("0") <= difference <= first.price * rules.equal_tolerance_pct:
                between_low = min(c.low for c in candles[first.index + 1:second.index])
                matches.append((second, between_low))
        options[first.index] = matches
    return options


def _lower_options(candles: Sequence[Candle], lows: list[Pivot], rules: RangeRules) -> dict[int, list[tuple[Pivot, Decimal]]]:
    options: dict[int, list[tuple[Pivot, Decimal]]] = {}
    for first in lows:
        matches = []
        for second in lows:
            if second.index - first.index < rules.min_intervening_candles + 1:
                continue
            difference = second.price - first.price
            if Decimal("0") <= difference <= first.price * rules.equal_tolerance_pct:
                between_high = max(c.high for c in candles[first.index + 1:second.index])
                matches.append((second, between_high))
        options[first.index] = matches
    return options


def _first_outside(candles: Sequence[Candle], start: int, rh: Decimal, rl: Decimal) -> int | None:
    for i in range(start, len(candles)):
        if candles[i].close > rh or candles[i].close < rl:
            return i
    return None


def detect_ranges(symbol: str, candles: Sequence[Candle], rules: RangeRules | None = None,
                  *, exchange: str = "OKX", market_type: str = "USDT perpetual swap",
                  timeframe: str = "1H") -> list[RangeRecord]:
    """Return ranges knowable from these closed candles, including ended history.

    ``detected_ms`` is the close time of the second right-hand confirmation
    candle for the last required swing. It is never moved back to a pivot time.
    """
    if not symbol:
        raise ValueError("Symbol is required")
    if not exchange or not market_type or timeframe != "1H":
        raise ValueError("Expected an exchange, market type, and 1H timeframe")
    rules = rules or RangeRules()
    _validate(candles)
    if len(candles) < 2 * rules.pivot_side_candles + rules.min_intervening_candles + 4:
        return []
    highs, lows = _pivots(candles, rules.pivot_side_candles)
    upper = _upper_options(candles, highs, rules)
    lower = _lower_options(candles, lows, rules)
    candidates: list[RangeRecord] = []

    for first_high in highs:
        for first_low in lows:
            rh, rl = first_high.price, first_low.price
            if rh <= rl or (rh - rl) / rl < rules.min_width_pct:
                continue
            eq = (rh + rl) / 2
            second_high = next((p for p, between_low in upper[first_high.index]
                                if between_low <= eq), None)
            if second_high is None:
                continue
            second_low = next((p for p, between_high in lower[first_low.index]
                               if between_high >= eq), None)
            if second_low is None:
                continue
            start_i = min(first_high.index, first_low.index)
            detect_i = max(second_high.index, second_low.index) + rules.pivot_side_candles
            if detect_i >= len(candles):
                continue
            outside_i = _first_outside(candles, start_i, rh, rl)
            if outside_i is not None and outside_i <= detect_i:
                continue
            ended_ms = candles[outside_i].close_ms if outside_i is not None else None
            identity_parts = [symbol, rules.version,
                              str(candles[first_high.index].open_ms),
                              str(candles[first_low.index].open_ms), str(rh), str(rl)]
            # Preserve pilot IDs already persisted before market metadata was
            # added; non-pilot contexts still receive distinct identifiers.
            if (exchange, market_type, timeframe) != ("OKX", "USDT perpetual swap", "1H"):
                identity_parts[:0] = [exchange, market_type, timeframe]
            identity = "|".join(identity_parts)
            candidates.append(RangeRecord(
                id=sha256(identity.encode()).hexdigest()[:20], exchange=exchange,
                symbol=symbol, market_type=market_type, timeframe=timeframe,
                rh=rh, rl=rl, eq=eq,
                start_ms=candles[start_i].open_ms,
                detected_ms=candles[detect_i].close_ms,
                ended_ms=ended_ms,
                upper_touch_ms=(candles[first_high.index].open_ms, candles[second_high.index].open_ms),
                lower_touch_ms=(candles[first_low.index].open_ms, candles[second_low.index].open_ms),
                rule_version=rules.version,
            ))

    # Repeated touches of the exact same bounds describe one episode. A new
    # episode can start after the earlier one has ended.
    candidates.sort(key=lambda r: (r.detected_ms, r.start_ms, r.id))
    result: list[RangeRecord] = []
    for candidate in candidates:
        if any(existing.rh == candidate.rh and existing.rl == candidate.rl
               and (existing.ended_ms is None or candidate.start_ms < existing.ended_ms)
               for existing in result):
            continue
        result.append(candidate)
    return sorted(result, key=lambda r: (r.detected_ms, r.id))
