"""Plotly mum grafiği: seçili range bandı, RH/RL/EQ çizgileri ve temas işaretleri."""

from __future__ import annotations

import json
from collections.abc import Sequence

import plotly.graph_objects as go

from range_detector.engine import HOUR_MS
from range_detector.panel import dt, fmt_price
from range_detector.panel_style import theme_tokens


def build_chart(symbol: str, candles: Sequence, ranges: Sequence[dict], selected: dict | None,
                theme: str | None = "dark") -> go.Figure:
    """Seçili range'i öne çıkaran mum grafiği; renkler panel belirteçlerinden gelir."""
    t = theme_tokens(theme)
    series = [c for c in candles if selected is None or c.open_ms >= selected["start_ms"] - 24 * HOUR_MS]
    if not series:
        series = list(candles[-300:])
    fig = go.Figure(data=[go.Candlestick(
        x=[dt(c.open_ms) for c in series],
        open=[float(c.open) for c in series], high=[float(c.high) for c in series],
        low=[float(c.low) for c in series], close=[float(c.close) for c in series], name=symbol,
        increasing_line_color=t["positive"], increasing_fillcolor=t["positive"],
        decreasing_line_color=t["negative"], decreasing_fillcolor=t["negative"],
    )])
    visible = [row for row in ranges if row["ended_ms"] is None]
    if selected and all(row["id"] != selected["id"] for row in visible):
        visible.append(selected)
    for row in visible:
        primary = selected is not None and row["id"] == selected["id"]
        start = dt(int(row["start_ms"]))
        end = dt(int(row["ended_ms"]) if row["ended_ms"] else series[-1].close_ms)
        upper_start = int(json.loads(str(row["upper_touch_ms"]))[0])
        lower_start = int(json.loads(str(row["lower_touch_ms"]))[0])
        line_color = t["accent"] if primary else t["muted"]
        width = 2.2 if primary else 1.0
        if primary:
            fig.add_shape(type="rect", xref="x", yref="y", x0=start, x1=end,
                          y0=float(row["rl"]), y1=float(row["rh"]),
                          fillcolor=t["accent"], opacity=0.08, line_width=0, layer="below")
        for value, name, color, dash, line_start in (
            (row["rh"], "RH", t["warn"], "solid", upper_start),
            (row["rl"], "RL", t["warn"], "solid", lower_start),
            (row["eq"], "EQ", t["eq"], "dot", max(upper_start, lower_start)),
        ):
            fig.add_shape(type="line", xref="x", yref="y", x0=dt(line_start), x1=end,
                          y0=float(value), y1=float(value),
                          line={"color": color, "width": width, "dash": dash})
            if primary:
                fig.add_annotation(x=end, y=float(value), text=f"{name} {fmt_price(value)}",
                                   showarrow=False, xanchor="left", font={"color": color, "size": 11}, bgcolor=t["bg"], borderpad=2)
        if primary:
            fig.add_shape(type="line", xref="x", yref="y", x0=start, x1=start,
                          y0=float(row["rl"]), y1=float(row["rh"]),
                          line={"color": t["accent"], "width": 1.2, "dash": "dash"})
            by_time = {c.open_ms: c for c in series}
            for key, kind, marker, color in (("upper_touch_ms", "high", "triangle-down", t["warn"]),
                                              ("lower_touch_ms", "low", "triangle-up", t["warn"])):
                points = [by_time[int(mark)] for mark in json.loads(str(row[key])) if int(mark) in by_time]
                if points:
                    fig.add_trace(go.Scatter(
                        x=[dt(c.open_ms) for c in points],
                        y=[float(getattr(c, kind)) for c in points],
                        mode="markers",
                        marker={"symbol": marker, "size": 11, "color": color,
                                "line": {"color": t["bg"], "width": 1}},
                        hovertemplate="%{x}<extra></extra>", showlegend=False))
    fig.update_layout(
        height=640, margin={"l": 8, "r": 88, "t": 20, "b": 50},
        paper_bgcolor=t["bg"], plot_bgcolor=t["bg"],
        font={"color": t["text"], "size": 12},
        xaxis={"gridcolor": t["border"], "linecolor": t["border"], "zeroline": False,
               "rangeslider": {"visible": False}, "showspikes": False},
        yaxis={"gridcolor": t["border"], "linecolor": t["border"], "side": "right",
               "tickformat": ",.6~f", "fixedrange": False},
        dragmode="pan", showlegend=False, hovermode="x",
        hoverlabel={"bgcolor": t["surface2"], "bordercolor": t["border"], "font": {"color": t["text"]}},
    )
    return fig
