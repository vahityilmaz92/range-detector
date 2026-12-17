"""Deterministic 1-hour range detection."""

from .engine import Candle, RangeRecord, RangeRules, detect_ranges

__all__ = ["Candle", "RangeRecord", "RangeRules", "detect_ranges"]
