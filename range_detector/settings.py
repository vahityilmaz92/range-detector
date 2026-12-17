"""Validated pilot configuration and automatic rule fingerprinting."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from .engine import RangeRules

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "range.json"
DB_PATH = ROOT / "data" / "range_detector.sqlite3"


@dataclass(frozen=True, slots=True)
class Settings:
    symbols: tuple[str, ...]
    history_days: int
    poll_seconds: int
    rules: RangeRules


def load_settings(path: Path = CONFIG_PATH) -> Settings:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw.get("exchange") != "OKX" or raw.get("timeframe") != "1H":
        raise ValueError("This pilot supports OKX 1H only")
    symbols = tuple(raw["symbols"])
    if not symbols or len(set(symbols)) != len(symbols) or any(not s.endswith("-USDT-SWAP") for s in symbols):
        raise ValueError("Expected unique OKX USDT perpetual symbols")
    rule_data = raw["rules"]
    fingerprint = hashlib.sha256(json.dumps(rule_data, sort_keys=True).encode()).hexdigest()[:8]
    version = f'{raw["rule_version"]}+{fingerprint}'
    rules = RangeRules(
        version=version,
        min_width_pct=Decimal(rule_data["min_width_pct"]),
        equal_tolerance_pct=Decimal(rule_data["equal_tolerance_pct"]),
        min_intervening_candles=int(rule_data["min_intervening_candles"]),
        pivot_side_candles=int(rule_data["pivot_side_candles"]),
    )
    history_days = int(raw["history_days"])
    poll_seconds = int(raw["poll_seconds"])
    if history_days < 1 or poll_seconds < 10:
        raise ValueError("Invalid scan interval/history window")
    return Settings(symbols, history_days, poll_seconds, rules)
