"""Panel için saf yardımcılar: gruplama, biçimlendirme, filtre, HTML bileşenleri, bağlantılar."""

from __future__ import annotations

import base64
import csv
import io
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
from decimal import Decimal
from html import escape
from urllib.parse import quote
from zoneinfo import ZoneInfo

from range_detector.panel_style import theme_tokens

OPENMARKET_CHART_URL = "https://openmarket.xyz/chart/"
OPENMARKET_OKX_SWAP_VENUE = "OKEX_SWAP"
_SYMBOL_RE = re.compile(r"^[A-Z0-9]+-USDT-SWAP$")
ISTANBUL = ZoneInfo("Europe/Istanbul")
HOUR_MS = 3_600_000
FEEDBACK_LABELS = {"correct": "Doğru", "incorrect": "Yanlış", "uncertain": "Emin değilim", "missed": "Kaçırılan"}

CSV_COLUMNS = ["Sembol", "Range sayısı", "RH", "RL", "Genişlik %", "Başlangıç (TSİ)", "Tespit (TSİ)", "Durum"]


def coin_name(symbol: str) -> str:
    return symbol.split("-", 1)[0]


def dt(ms: int) -> datetime:
    """UTC milisaniyeyi İstanbul saatine çevirir."""
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone(ISTANBUL)


def ts(ms: int | None) -> str:
    """Milisaniyeyi TSİ 'gg.aa.yyyy ss:dd' metnine çevirir; None → '—'."""
    return dt(ms).strftime("%d.%m.%Y %H:%M") if ms is not None else "—"


def fmt_price(value) -> str:
    """Fiyatı en fazla 6 anlamlı haneli, gereksiz sıfırsız düz metne çevirir (5.60320 → 5.6032)."""
    d = Decimal(str(value))
    if d == 0:
        return "0"
    rounded = d.quantize(Decimal(1).scaleb(d.adjusted() - 5))
    return format(rounded.normalize(), "f")


def relative_time(now_ms: int, then_ms: int | None) -> str:
    """'3 sa önce' biçiminde kısa yaş metni."""
    if then_ms is None:
        return "—"
    seconds = max(0, (int(now_ms) - int(then_ms)) // 1000)
    if seconds < 60:
        return "az önce"
    if seconds < 3600:
        return f"{seconds // 60} dk önce"
    if seconds < 86400:
        return f"{seconds // 3600} sa önce"
    return f"{seconds // 86400} gün önce"


def feedback_label(code: str) -> str:
    """Geri bildirim kodunu Türkçe etikete çevirir."""
    return FEEDBACK_LABELS.get(code, code)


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


_PV_W, _PV_H = 420.0, 240.0
_PV_L, _PV_T, _PV_R, _PV_B = 46.0, 28.0, 40.0, 22.0


def range_width_pct(row: Mapping[str, object]) -> float:
    """(RH − RL) / RL × 100; RL sıfırsa 0."""
    rl = float(row["rl"])
    return (float(row["rh"]) - rl) / rl * 100 if rl else 0.0


def filter_sort_groups(groups: Sequence[dict], *, query: str = "", only: str | None = None,
                       sort: str = "detected", fresh_symbols: Sequence[str] | set[str] = ()) -> list[dict]:
    """Grupları ada göre süzer, duruma göre daraltır ve istenen anahtarla sıralar.

    sort: "detected" (varsayılan) | "width" | "start" | "symbol"; only: None | "fresh" | "stale".
    Girdi listesi değiştirilmez.
    """
    needle = query.strip().lower()
    fresh = set(fresh_symbols)
    result = [group for group in groups
              if not needle or needle in group["symbol"].lower() or needle in coin_name(group["symbol"]).lower()]
    if only == "fresh":
        result = [group for group in result if group["symbol"] in fresh]
    elif only == "stale":
        result = [group for group in result if group["symbol"] not in fresh]
    if sort == "width":
        result.sort(key=lambda group: (-range_width_pct(group["latest"]), group["symbol"]))
    elif sort == "start":
        result.sort(key=lambda group: (-int(group["latest"]["start_ms"]), group["symbol"]))
    elif sort == "symbol":
        result.sort(key=lambda group: coin_name(group["symbol"]))
    else:
        result.sort(key=lambda group: (-int(group["latest"]["detected_ms"]), group["symbol"]))
    return result


def active_ranges_csv(groups: Sequence[dict], *, now_ms: int, fresh_symbols: Sequence[str] | set[str] = ()) -> str:
    """Geçerli range gruplarını noktalı virgülle ayrılmış CSV metnine çevirir (UTF-8, BOM'suz)."""
    fresh = set(fresh_symbols)
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(CSV_COLUMNS)
    for group in groups:
        top = group["latest"]
        writer.writerow([
            group["symbol"], group["count"], fmt_price(top["rh"]), fmt_price(top["rl"]),
            f"{range_width_pct(top):.2f}", ts(top["start_ms"]), ts(top["detected_ms"]),
            "Güncel" if group["symbol"] in fresh else "Veri gecikmiş",
        ])
    return buffer.getvalue()


def price_summary(candles) -> dict[str, float | None]:
    """Son kapanış, son 24 mumun yüzde değişimi ve 24 saatlik yüksek/düşük."""
    if not candles:
        return {"last": None, "change_24h_pct": None, "high_24h": None, "low_24h": None}
    window = list(candles[-24:])
    last = float(candles[-1].close)
    base = float(candles[-25].close) if len(candles) > 24 else float(window[0].open)
    change = (last - base) / base * 100 if base else None
    return {"last": last, "change_24h_pct": change,
            "high_24h": max(float(c.high) for c in window),
            "low_24h": min(float(c.low) for c in window)}


def range_position(last: float, rh, rl) -> dict[str, float]:
    """Fiyatın bant içi konumu (%0 RL, %100 RH) ve iki sınıra yüzde uzaklığı."""
    rh_f, rl_f = float(rh), float(rl)
    width = rh_f - rl_f
    return {
        "pos_pct": (last - rl_f) / width * 100 if width else 0.0,
        "to_rh_pct": (rh_f - last) / last * 100 if last else 0.0,
        "to_rl_pct": (last - rl_f) / last * 100 if last else 0.0,
    }


def range_option_label(row: Mapping[str, object]) -> str:
    """Range seçici etiketi: 'RH 5.6 · RL 5.1 · 12.12'."""
    return f'RH {fmt_price(row["rh"])} · RL {fmt_price(row["rl"])} · {dt(int(row["start_ms"])).strftime("%d.%m")}'


def preview_svg(candles, ranges: Sequence[dict], symbol: str, theme: str | None = "dark") -> str:
    """Küçük, bağımlılıksız SVG: kapanış çizgisi + etkin range bandı, RH/RL/EQ çizgileri."""
    t = theme_tokens(theme)
    title = escape(symbol or "")
    if not candles:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_PV_W:.0f} {_PV_H:.0f}" '
                f'width="{_PV_W:.0f}" height="{_PV_H:.0f}"><text x="12" y="20" fill="{t["muted"]}" '
                f'font-size="12">{title} · veri yok</text></svg>')

    starts = [int(r["start_ms"]) for r in ranges if r.get("start_ms") is not None]
    window_start = (min(starts) - 24 * HOUR_MS) if starts else candles[-min(len(candles), 168)].open_ms
    series = [c for c in candles if c.open_ms >= window_start] or candles[-1:]
    highs = [float(c.high) for c in series] + [float(r["rh"]) for r in ranges]
    lows = [float(c.low) for c in series] + [float(r["rl"]) for r in ranges]
    lo, hi = min(lows), max(highs)
    if hi <= lo:
        hi = lo + 1.0
    pad = (hi - lo) * 0.06
    lo, hi = lo - pad, hi + pad

    def px(i: int) -> float:
        n = max(len(series) - 1, 1)
        return _PV_L + (i / n) * (_PV_W - _PV_L - _PV_R)

    def py(value: float) -> float:
        return _PV_T + (hi - value) / (hi - lo) * (_PV_H - _PV_T - _PV_B)

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_PV_W:.0f} {_PV_H:.0f}" '
             f'width="{_PV_W:.0f}" height="{_PV_H:.0f}">',
             f'<text x="10" y="17" fill="{t["text"]}" font-size="12" font-weight="600">{title} · 1H</text>']

    end_x = px(len(series) - 1)
    for r in ranges:
        rh, rl, eq = float(r["rh"]), float(r["rl"]), float(r["eq"])
        idx = next((i for i, c in enumerate(series) if c.open_ms >= int(r["start_ms"])), 0) \
            if r.get("start_ms") is not None else 0
        x0 = px(idx)
        parts.append(f'<rect x="{x0:.1f}" y="{py(rh):.1f}" width="{max(end_x - x0, 1):.1f}" '
                     f'height="{max(py(rl) - py(rh), 1):.1f}" fill="{t["accent"]}" fill-opacity="0.12"/>')
        for value, name, color, dash in ((rh, "RH", t["warn"], ""), (rl, "RL", t["warn"], ""),
                                         (eq, "EQ", t["eq"], ' stroke-dasharray="3 3"')):
            y = py(value)
            parts.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="{end_x:.1f}" y2="{y:.1f}" '
                         f'stroke="{color}" stroke-width="1"{dash}/>')
            parts.append(f'<text x="{end_x + 2:.1f}" y="{y + 3:.1f}" fill="{color}" '
                         f'font-size="10">{name}</text>')

    points = " ".join(f"{px(i):.1f},{py(float(c.close)):.1f}" for i, c in enumerate(series))
    parts.append(f'<polyline fill="none" stroke="{t["accent"]}" stroke-width="1.4" points="{points}"/>')
    parts.append(f'<text x="10" y="{_PV_H - 6:.0f}" fill="{t["muted"]}" font-size="10">'
                 f'{fmt_price(lo)} – {fmt_price(hi)} ölçek · mini önizleme</text>')
    parts.append("</svg>")
    return "".join(parts)


def evidence_items(selected: Mapping[str, object], candles: Sequence) -> list[dict[str, str]]:
    """Seçili range'in kural kanıtlarını {'rule','label','value'} kayıtları olarak döndürür."""
    upper = [int(value) for value in json.loads(str(selected["upper_touch_ms"]))]
    lower = [int(value) for value in json.loads(str(selected["lower_touch_ms"]))]
    by_time = {c.open_ms: index for index, c in enumerate(candles)}
    up_first, up_second = by_time[upper[0]], by_time[upper[1]]
    lo_first, lo_second = by_time[lower[0]], by_time[lower[1]]
    rh, rl = float(selected["rh"]), float(selected["rl"])
    rh_second = float(candles[up_second].high)
    rl_second = float(candles[lo_second].low)
    upper_diff = (rh - rh_second) / rh * 100
    lower_diff = (rl_second - rl) / rl * 100
    between_upper_min = min(float(c.low) for c in candles[up_first + 1:up_second])
    between_lower_max = max(float(c.high) for c in candles[lo_first + 1:lo_second])
    ended = selected["ended_ms"]
    return [
        {"rule": "RNG-002", "label": "Üst temaslar", "value": f"{ts(int(upper[0]))} · {ts(int(upper[1]))}"},
        {"rule": "RNG-002", "label": "Üst bant",
         "value": f"{up_second - up_first - 1} ara mum · ikinci tepe {fmt_price(rh_second)} · fark %{upper_diff:.2f}"},
        {"rule": "RNG-003", "label": "Alt temaslar", "value": f"{ts(int(lower[0]))} · {ts(int(lower[1]))}"},
        {"rule": "RNG-003", "label": "Alt bant",
         "value": f"{lo_second - lo_first - 1} ara mum · ikinci dip {fmt_price(rl_second)} · fark %{lower_diff:.2f}"},
        {"rule": "RNG-004", "label": "Range başlangıcı", "value": ts(int(selected["start_ms"]))},
        {"rule": "RNG-005", "label": "Genişlik", "value": f"%{(rh - rl) / rl * 100:.2f} (en az %5)"},
        {"rule": "RNG-006", "label": "EQ geçişi",
         "value": f"Üst temaslar arası en düşük fitil {fmt_price(between_upper_min)} · "
                  f"alt temaslar arası en yüksek fitil {fmt_price(between_lower_max)}"},
        {"rule": "RNG-007", "label": "Oluşum", "value": "Sınır dışında 1H kapanış yok"},
        {"rule": "RNG-008", "label": "Sona erme", "value": ts(int(ended)) if ended is not None else "Geçerli"},
        {"rule": "—", "label": "İlk bilinebildiği an", "value": ts(int(selected["detected_ms"]))},
        {"rule": "—", "label": "Tarayıcının ilk kaydı", "value": ts(int(selected["first_seen_ms"]))},
        {"rule": "—", "label": "Kural sürümü", "value": str(selected["rule_version"])},
    ]


def hero_html(title: str, subtitle: str, chips: Sequence[tuple[str, str]]) -> str:
    """Üst başlık şeridi. chips: (güvenilir HTML içerik, ton); ton 'ok' | 'warn' | ''."""
    chips_html = "".join(
        f'<span class="rd-chip{" " + tone if tone else ""}">{content}</span>' for content, tone in chips
    )
    return (f'<div class="rd-hero"><div class="rd-brand"><div class="rd-mark">RD</div>'
            f'<div><div class="rd-title">{escape(title)}</div>'
            f'<div class="rd-sub">{escape(subtitle)}</div></div></div>'
            f'<div class="rd-chips">{chips_html}</div></div>')


def stat_cards_html(cards: Sequence[Mapping[str, str]]) -> str:
    """KPI kart ızgarası. Kart: {'label', 'value', 'sub'?, 'tone'? ('pos'|'neg')}."""
    items = []
    for card in cards:
        tone = str(card.get("tone", "") or "")
        classes = f"rd-card-value {tone}".strip()
        sub = f'<div class="rd-card-sub">{escape(card["sub"])}</div>' if card.get("sub") else ""
        items.append(f'<div class="rd-card"><div class="rd-card-label">{escape(card["label"])}</div>'
                     f'<div class="{classes}">{escape(card["value"])}</div>{sub}</div>')
    return f'<div class="rd-cards">{"".join(items)}</div>'


def empty_state_html(title: str, hint: str) -> str:
    """Veri ya da filtre sonucu boşken gösterilen kutu."""
    return f'<div class="rd-empty"><strong>{escape(title)}</strong>{escape(hint)}</div>'


def evidence_html(items: Sequence[Mapping[str, str]]) -> str:
    """Kanıt kartları; 'rule' alanı '—' değilse kural çipi olarak gösterilir."""
    cells = []
    for item in items:
        rule = str(item.get("rule") or "—")
        rule_html = f'<span class="rd-rule">{escape(rule)}</span>' if rule != "—" else ""
        cells.append(f'<div class="rd-ev"><div class="rd-ev-label">{rule_html}{escape(item["label"])}</div>'
                     f'<div class="rd-ev-value">{escape(item["value"])}</div></div>')
    return f'<div class="rd-evidence">{"".join(cells)}</div>'


def range_table_html(columns: Sequence[str], rows: Sequence[dict]) -> str:
    """Coin başına tek satırlık HTML tablo; coin adı üzerine gelince mini grafik gösterir.

    rows: {"label", "badge", "href", "preview" (SVG metni), "cells" (metin hücreleri),
    "tone" ('ok' | 'warn'; varsa son hücre hap olarak çizilir)}.
    Önizleme <a> etiketinin İÇİNDEDİR: pencereye tıklamak da bağlantıyı açar (yeni sekme).
    SVG, base64 data-URI <img> olarak gömülür: Streamlit'in st.html sanitizer'ı inline
    <svg> etiketini sildiği için ham SVG kullanılamaz.
    """
    head = "".join(
        f'<th class="num">{escape(str(col))}</th>' if 0 < index < len(columns) - 1
        else f"<th>{escape(str(col))}</th>"
        for index, col in enumerate(columns)
    )
    body = []
    for row in rows:
        encoded = base64.b64encode(str(row["preview"]).encode("utf-8")).decode("ascii")
        preview = (f'<img class="rd-preview-img" alt="" width="420" height="240" '
                   f'src="data:image/svg+xml;base64,{encoded}">')
        cells = []
        for index, cell in enumerate(row["cells"]):
            text = escape(str(cell))
            if index == len(row["cells"]) - 1 and row.get("tone"):
                cells.append(f'<td><span class="rd-pill {row["tone"]}">{text}</span></td>')
            elif index:
                cells.append(f'<td class="num">{text}</td>')
            else:
                cells.append(f"<td>{text}</td>")
        label = str(row["label"])
        badge = escape(str(row.get("badge") or label[:2]))
        body.append(
            '<tr><td class="rd-coin">'
            f'<a class="rd-coin-link" href="{escape(row["href"], quote=True)}" target="_blank" rel="noopener">'
            f'<span class="rd-coin-badge">{badge}</span>{escape(label)}'
            f'<span class="rd-preview">{preview}<span class="rd-preview-note">açmak için tıkla · yeni sekme</span></span>'
            f'</a></td>{"".join(cells)}</tr>'
        )
    return (f'<div class="rd-panel"><table class="rd-range-table"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')
