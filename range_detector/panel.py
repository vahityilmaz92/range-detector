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


def panel_coin_url(symbol: str) -> str:
    """Panel içi coin görünümü bağlantısı."""
    return f"?symbol={quote(symbol, safe='')}&view=coin"


def symbol_from_query(query: Mapping[str, object], symbols: Sequence[str]) -> str | None:
    """?symbol= değeri izlenen sembollerden biriyse döndürür, değilse None."""
    value = query.get("symbol")
    if isinstance(value, (list, tuple)):
        value = value[0] if value else None
    if isinstance(value, str) and value in set(symbols):
        return value
    return None


def openmarket_url(symbol: str, interval: str = "1h") -> str:
    """OpenMarket grafiğini verilen OKX USDT perpetual sembolüyle açan derin bağlantı.

    OpenMarket web uygulaması chartSymbol sorgu parametresini
    {"v":1,"exchange":...,"symbol":...,"interval":...} JSON'u olarak okur.
    """
    if not _SYMBOL_RE.fullmatch(symbol):
        raise ValueError(f"Desteklenmeyen OKX USDT perpetual sembolü: {symbol}")
    intent = {"v": 1, "exchange": OPENMARKET_OKX_SWAP_VENUE, "symbol": symbol, "interval": interval}
    payload = json.dumps(intent, separators=(",", ":"))
    return f"{OPENMARKET_CHART_URL}?chartSymbol={quote(payload, safe='')}"
