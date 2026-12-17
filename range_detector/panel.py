"""Panel için saf yardımcılar: coin bazında gruplama, mini grafik, HTML tablo, bağlantılar."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from html import escape
from urllib.parse import quote

OPENMARKET_CHART_URL = "https://openmarket.xyz/chart/"
OPENMARKET_OKX_SWAP_VENUE = "OKEX_SWAP"
_SYMBOL_RE = re.compile(r"^[A-Z0-9]+-USDT-SWAP$")


def coin_name(symbol: str) -> str:
    return symbol.split("-", 1)[0]


def group_active_ranges(active: Iterable[dict]) -> list[dict]:
    """Aktif range satırlarını coin başına tek kayda indirger.

    Kayıt: {"symbol", "count", "latest", "ranges"}; "latest" en yüksek detected_ms'li
    range, "ranges" detected_ms azalan. Kayıtlar en yeni tespit önce (eşitlikte sembol).
    Girdi değiştirilmez.
    """
    groups: dict[str, list[dict]] = {}
    for row in active:
        groups.setdefault(row["symbol"], []).append(row)
    result = []
    for symbol, rows in groups.items():
        ordered = sorted(rows, key=lambda item: item["detected_ms"], reverse=True)
        result.append({"symbol": symbol, "count": len(ordered), "latest": ordered[0], "ranges": ordered})
    result.sort(key=lambda group: (-group["latest"]["detected_ms"], group["symbol"]))
    return result
