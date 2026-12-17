"""GitHub Pages için salt okunur, tek dosyalık range sayfası üretir."""

from __future__ import annotations

import json

from .engine import HOUR_MS, Candle, RangeRecord
from .settings import Settings

CHART_CANDLES = 240

TEMPLATE = """<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Range dedektörü — OKX 1H</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
body{font-family:system-ui,sans-serif;margin:0;padding:16px;background:#0b1120;color:#e2e8f0}
h1{font-size:20px;margin:0 0 4px}
.meta{color:#94a3b8;font-size:13px;margin-bottom:12px}
.warn{background:#7f1d1d;color:#fecaca;padding:8px 12px;border-radius:6px;margin-bottom:12px}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:6px 8px;border-bottom:1px solid #1e293b;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}
tr.row{cursor:pointer}
tr.row:hover,tr.row.sel{background:#1e293b}
#chart{width:100%;height:460px;margin-top:16px}
</style>
</head>
<body>
<h1>Range dedektörü — OKX 1H</h1>
<div class="meta" id="meta"></div>
<div id="warn"></div>
<table>
<thead><tr><th>Piyasa</th><th>RH</th><th>RL</th><th>EQ</th><th>Genişlik</th><th>Başlangıç (TSİ)</th><th>Tespit (TSİ)</th></tr></thead>
<tbody id="rows"></tbody>
</table>
<div id="chart"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const TZ = 'Europe/Istanbul';
const fmt = ms => ms == null ? '—' : new Date(ms).toLocaleString('tr-TR', {timeZone: TZ, day:'2-digit', month:'2-digit', year:'numeric', hour:'2-digit', minute:'2-digit'});
document.getElementById('meta').textContent = 'Son tarama: ' + fmt(D.generated_ms) + ' TSİ · Güncel veri: ' + D.fresh_count + '/' + D.symbol_count + ' · Kural sürümü: ' + D.rule_version;
if (D.fresh_count < D.symbol_count) document.getElementById('warn').innerHTML = '<div class="warn">Bazı piyasaların verisi güncel değil veya hatalı; eski tespitleri yeni gibi değerlendirmeyin.</div>';
const esc = v => String(v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const items = [];
D.symbols.forEach(s => s.active.forEach(r => items.push({s, r})));
items.sort((a, b) => b.r.detected_ms - a.r.detected_ms);
const rows = document.getElementById('rows');
if (!items.length) rows.innerHTML = '<tr><td colspan="7">Şu anda doğrulanmış geçerli range yok.</td></tr>';
items.forEach(it => {
  const tr = document.createElement('tr');
  tr.className = 'row';
  tr.innerHTML = '<td>' + esc(it.s.symbol.replace('-USDT-SWAP', '')) + '</td><td>' + it.r.rh + '</td><td>' + it.r.rl + '</td><td>' + it.r.eq + '</td><td>%' + it.r.width_pct + '</td><td>' + fmt(it.r.start_ms) + '</td><td>' + fmt(it.r.detected_ms) + '</td>';
  tr.onclick = () => draw(it, tr);
  rows.appendChild(tr);
});
function draw(it, tr) {
  document.querySelectorAll('tr.row').forEach(x => x.classList.remove('sel'));
  tr.classList.add('sel');
  const s = it.s, r = it.r, c = s.candles;
  if (!c.length || !window.Plotly) return;
  const x = c.map(k => new Date(k[0]).toISOString());
  const fig = {
    data: [{type: 'candlestick', x, open: c.map(k => k[1]), high: c.map(k => k[2]), low: c.map(k => k[3]), close: c.map(k => k[4]),
      name: s.symbol, increasing: {line: {color: '#22c55e'}}, decreasing: {line: {color: '#ef4444'}}}],
    layout: {paper_bgcolor: '#0b1120', plot_bgcolor: '#0b1120', font: {color: '#e2e8f0'}, margin: {l: 60, r: 80, t: 30, b: 40},
      xaxis: {gridcolor: '#1e293b', rangeslider: {visible: false}}, yaxis: {gridcolor: '#1e293b'},
      shapes: [['RH', r.rh, '#60a5fa'], ['RL', r.rl, '#60a5fa'], ['EQ', r.eq, '#94a3b8']].map(([n, v, col]) => (
        {type: 'line', xref: 'paper', x0: 0, x1: 1, y0: v, y1: v, line: {color: col, dash: n === 'EQ' ? 'dot' : 'solid', width: 1.5}})),
      annotations: [['RH', r.rh], ['RL', r.rl], ['EQ', r.eq]].map(([n, v]) => (
        {xref: 'paper', x: 1, y: v, text: n + ' ' + v, showarrow: false, xanchor: 'left', font: {color: '#cbd5e1'}}))
    }
  };
  Plotly.newPlot('chart', fig.data, fig.layout, {responsive: true});
}
</script>
</body>
</html>
"""


def _range_dict(item: RangeRecord) -> dict:
    return {
        "id": item.id,
        "rh": float(item.rh), "rl": float(item.rl), "eq": float(item.eq),
        "width_pct": round(float((item.rh - item.rl) / item.rl * 100), 2),
        "start_ms": item.start_ms, "detected_ms": item.detected_ms,
        "upper_touch_ms": list(item.upper_touch_ms),
        "lower_touch_ms": list(item.lower_touch_ms),
    }


def build_payload(settings: Settings, candles_by_symbol: dict[str, list[Candle]],
                  ranges_by_symbol: dict[str, list[RangeRecord]], now_ms: int,
                  errors: dict[str, str] | None = None) -> dict:
    errors = errors or {}
    symbols = []
    for symbol in settings.symbols:
        candles = candles_by_symbol.get(symbol, [])
        active = [r for r in ranges_by_symbol.get(symbol, []) if r.ended_ms is None]
        latest_closed_ms = candles[-1].close_ms if candles else None
        if symbol in errors:
            state = "error"
        elif latest_closed_ms is not None and now_ms - latest_closed_ms <= 2 * HOUR_MS:
            state = "ok"
        else:
            state = "stale"
        symbols.append({
            "symbol": symbol,
            "state": state,
            "error": errors.get(symbol),
            "latest_closed_ms": latest_closed_ms,
            "active": [_range_dict(r) for r in active],
            "candles": [[c.open_ms, float(c.open), float(c.high), float(c.low), float(c.close)]
                        for c in candles[-CHART_CANDLES:]] if active else [],
        })
    return {
        "generated_ms": now_ms,
        "rule_version": settings.rules.version,
        "fresh_count": sum(1 for s in symbols if s["state"] == "ok"),
        "symbol_count": len(symbols),
        "symbols": symbols,
    }


def render_html(payload: dict) -> str:
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    return TEMPLATE.replace("__DATA__", data)
