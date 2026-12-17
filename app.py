"""Local review panel for confirmed 1H range detections."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from range_detector.engine import HOUR_MS
from range_detector.panel import (
    HOVER_TABLE_CSS,
    coin_name,
    group_active_ranges,
    hover_table_html,
    openmarket_url,
    panel_coin_url,
    preview_svg,
    symbol_from_query,
)
from range_detector.settings import DB_PATH, ROOT, load_settings
from range_detector.store import Store

ISTANBUL = ZoneInfo("Europe/Istanbul")
EXAMPLES = {
    "AVAX-USDT-SWAP": (ROOT / "HWxnOp6WkAE4D-W.jpg", "1. görsel: kabul edilen OKX AVAX 1H çizimi"),
    "AAVE-USDT-SWAP": (ROOT / "HZlMy5wXoAAXLb6.jpg", "7. görsel: kabul edilen OKX AAVE 1H çizimi"),
}


def dt(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone(ISTANBUL)


def stamp(ms: int | None) -> str:
    return dt(ms).strftime("%d.%m.%Y %H:%M") if ms is not None else "—"


def label_range(row: dict) -> str:
    state = "Geçerli" if row["ended_ms"] is None else "Sona erdi"
    return f'{state} · RH {row["rh"]} / RL {row["rl"]} · {stamp(row["start_ms"])}'


def make_chart(symbol: str, candles: list, ranges: list[dict], selected: dict | None) -> go.Figure:
    series = [c for c in candles if selected is None or c.open_ms >= selected["start_ms"] - 24 * HOUR_MS]
    if not series:
        series = candles[-300:]
    x = [dt(c.open_ms) for c in series]
    fig = go.Figure(data=[go.Candlestick(
        x=x, open=[float(c.open) for c in series], high=[float(c.high) for c in series],
        low=[float(c.low) for c in series], close=[float(c.close) for c in series],
        name=symbol,
    )])
    visible = [row for row in ranges if row["ended_ms"] is None]
    if selected and all(row["id"] != selected["id"] for row in visible):
        visible.append(selected)
    for row in visible:
        primary = selected is not None and row["id"] == selected["id"]
        color = "#2563eb" if primary else "#64748b"
        width = 2.5 if primary else 1.3
        start = dt(row["start_ms"])
        end = dt(row["ended_ms"] if row["ended_ms"] else series[-1].close_ms)
        upper_start = json.loads(row["upper_touch_ms"])[0]
        lower_start = json.loads(row["lower_touch_ms"])[0]
        for value, name, dash, line_start in ((row["rh"], "RH", "solid", upper_start),
                                              (row["rl"], "RL", "solid", lower_start),
                                              (row["eq"], "EQ", "dot", max(upper_start, lower_start))):
            fig.add_shape(type="line", x0=dt(line_start), x1=end, y0=float(value), y1=float(value),
                          line={"color": color, "width": width, "dash": dash})
            if primary:
                fig.add_annotation(x=end, y=float(value), text=f"{name} {value}",
                                   showarrow=False, xanchor="left", font={"color": color})
        if primary:
            fig.add_shape(type="line", x0=start, x1=start,
                          y0=float(row["rl"]), y1=float(row["rh"]),
                          line={"color": color, "width": 1.5, "dash": "dash"})
    fig.update_layout(
        height=600, margin={"l": 20, "r": 100, "t": 20, "b": 30},
        xaxis_title="Zaman (TSİ)", yaxis_title="Fiyat (USDT)",
        xaxis_rangeslider_visible=False, dragmode="pan", showlegend=False,
    )
    return fig


@st.fragment(run_every="30s")
def dashboard() -> None:
    settings = load_settings()
    store = Store(DB_PATH)
    try:
        status = {row["symbol"]: dict(row) for row in store.connection.execute("SELECT * FROM scan_status")}
        now_ms = int(time.time() * 1000)
        all_ranges = [dict(row) for row in store.connection.execute(
            "SELECT * FROM ranges WHERE rule_version=? ORDER BY detected_ms DESC",
            (settings.rules.version,),
        ) if row["symbol"] in settings.symbols]
        active = [row for row in all_ranges if row["ended_ms"] is None]
        fresh = sum(
            1 for symbol in settings.symbols
            if symbol in status and status[symbol]["state"] == "ok"
            and now_ms - status[symbol]["checked_ms"] <= 2 * settings.poll_seconds * 1000
        )
        query_symbol = symbol_from_query(st.query_params, settings.symbols)
        coin_view = query_symbol is not None and st.query_params.get("view") == "coin"
        if query_symbol is not None and st.session_state.get("_query_symbol") != query_symbol:
            st.session_state["chart_symbol"] = query_symbol
            st.session_state["_query_symbol"] = query_symbol

        if coin_view:
            if st.button("← Geçerli range listesi"):
                st.query_params.clear()
                st.rerun()
            st.subheader(f"{coin_name(query_symbol)} · OKX USDT perpetual · 1H")
        else:
            with st.container(horizontal=True):
                st.metric("İzlenen piyasa", len(settings.symbols), border=True)
                st.metric("Güncel veri", f"{fresh}/{len(settings.symbols)}", border=True)
                st.metric("Geçerli range", len(active), border=True)
                st.metric("Kural sürümü", settings.rules.version, border=True)

            if fresh < len(settings.symbols):
                st.warning("Bir veya daha fazla piyasanın verisi güncel değil. Eski tespitleri yeni gibi değerlendirmeyin.")
            for symbol in settings.symbols:
                state = status.get(symbol)
                if state and state["state"] != "ok":
                    st.error(f'{symbol}: {state["state"]} — {state["error"] or "veri gecikmesi"}')

            st.subheader("Geçerli range’ler")
            groups = group_active_ranges(active)
            rows = []
            if groups:
                columns = ["Piyasa", "Range", "RH", "RL", "Başlangıç (TSİ)", "Tespit (TSİ)", "Son veri (TSİ)", "Durum"]
                for group in groups:
                    top = group["latest"]
                    info = status.get(group["symbol"])
                    fresh_state = "Güncel" if info and info["state"] == "ok" \
                        and now_ms - info["checked_ms"] <= 2 * settings.poll_seconds * 1000 else "Veri gecikmiş"
                    rows.append({
                        "label": coin_name(group["symbol"]),
                        "href": panel_coin_url(group["symbol"]),
                        "preview": preview_svg(store.load_candles(group["symbol"]), group["ranges"], group["symbol"]),
                        "cells": [group["count"], f'{float(top["rh"]):g}', f'{float(top["rl"]):g}',
                                  stamp(top["start_ms"]), stamp(top["detected_ms"]),
                                  stamp(info["latest_closed_ms"] if info else None), fresh_state],
                    })
                st.html(HOVER_TABLE_CSS + hover_table_html(columns, rows))
                st.caption("Coin adının üzerine gel: mini grafik belirir; mini grafiğe ya da ada tıkla: "
                           "coin görünümü yeni sekmede açılır.")
            else:
                st.info("Şu anda doğrulanmış geçerli range bulunmadı.")

        ended_rows = [row for row in all_ranges if row["ended_ms"] is not None][:50]
        with st.expander("Sona eren range geçmişi"):
            if ended_rows:
                st.dataframe(pd.DataFrame([{
                    "Piyasa": row["symbol"], "RH": float(row["rh"]), "RL": float(row["rl"]),
                    "İlk tespit (TSİ)": stamp(row["detected_ms"]),
                    "Sona erme (TSİ)": stamp(row["ended_ms"]),
                    "Neden": "Sınır dışı 1H kapanış",
                } for row in ended_rows]), hide_index=True, height=260,
                         alt="Son 50 sona eren range ve ilk sınır dışı kapanış zamanları")
            else:
                st.info("Kayıtlı sona eren range yok.")

        if coin_view:
            symbol = query_symbol
        else:
            symbol = st.selectbox("Grafikte incelenecek piyasa", settings.symbols, key="chart_symbol")
        symbol_ranges = [row for row in all_ranges if row["symbol"] == symbol]
        options = symbol_ranges
        selected_id = st.selectbox(
            "İncelenecek range", [None] + [row["id"] for row in options],
            format_func=lambda value: "Tüm güncel range’ler" if value is None else label_range(
                next(row for row in options if row["id"] == value)),
            key="chart_range",
        )
        selected = next((row for row in options if row["id"] == selected_id), None)
        candles = store.load_candles(symbol)
        if candles:
            first, last = candles[0].open_ms, candles[-1].close_ms
            st.caption(f"OKX 1H veri kapsamı: {stamp(first)} – {stamp(last)} TSİ. Daha eski range’ler taranmamış olabilir.")
            chart_ranges = [row for row in symbol_ranges if row["ended_ms"] is None]
            st.link_button(f"OpenMarket'te gör: {coin_name(symbol)} ↗", openmarket_url(symbol))
            st.plotly_chart(make_chart(symbol, candles, chart_ranges, selected), width="stretch",
                            alt=f"{symbol} mumları ve doğrulanmış range sınırları")
        else:
            st.info("Bu piyasa için mum verisi henüz alınmadı.")

        if selected:
            st.subheader("Tespit kanıtı")
            upper = json.loads(selected["upper_touch_ms"])
            lower = json.loads(selected["lower_touch_ms"])
            by_time = {c.open_ms: i for i, c in enumerate(candles)}
            upper_indices = (by_time[upper[0]], by_time[upper[1]])
            lower_indices = (by_time[lower[0]], by_time[lower[1]])
            upper_gap = upper_indices[1] - upper_indices[0] - 1
            lower_gap = lower_indices[1] - lower_indices[0] - 1
            upper_second = candles[upper_indices[1]].high
            lower_second = candles[lower_indices[1]].low
            upper_difference = (float(selected["rh"]) - float(upper_second)) / float(selected["rh"]) * 100
            lower_difference = (float(lower_second) - float(selected["rl"])) / float(selected["rl"]) * 100
            between_upper_min = min(c.low for c in candles[upper_indices[0] + 1:upper_indices[1]])
            between_lower_max = max(c.high for c in candles[lower_indices[0] + 1:lower_indices[1]])
            width = (float(selected["rh"]) - float(selected["rl"])) / float(selected["rl"]) * 100
            st.table({
                "Üst temaslar (TSİ)": f"{stamp(upper[0])}, {stamp(upper[1])}",
                "Üst bant · RNG-002": f"{upper_gap} ara mum; ikinci tepe {upper_second}; fark %{upper_difference:.2f}",
                "Alt temaslar (TSİ)": f"{stamp(lower[0])}, {stamp(lower[1])}",
                "Alt bant · RNG-003": f"{lower_gap} ara mum; ikinci dip {lower_second}; fark %{lower_difference:.2f}",
                "RH / RL / EQ": f'{selected["rh"]} / {selected["rl"]} / {selected["eq"]}',
                "Genişlik · RNG-005": f"%{width:.2f} (en az %5)",
                "EQ · RNG-006": f"Üst temaslar arası en düşük fitil {between_upper_min}; alt temaslar arası en yüksek fitil {between_lower_max}",
                "Oluşum · RNG-007": "Sınır dışında 1H kapanış yok",
                "İlk bilinebildiği an": stamp(selected["detected_ms"]),
                "Tarayıcının ilk kaydı": stamp(selected["first_seen_ms"]),
                "Sona erme": stamp(selected["ended_ms"]) if selected["ended_ms"] else "Geçerli",
                "Kural sürümü": selected["rule_version"],
            }, alt="Seçili range’in kurucu temasları, sınırları ve tespit zamanları")
            if selected["ended_ms"]:
                st.caption("Sona erme nedeni: RH üstünde veya RL altında ilk 1H mum kapanışı.")
            with st.form("feedback_form"):
                feedback = st.selectbox("Bu tespiti nasıl değerlendiriyorsun?",
                                        ("Doğru", "Yanlış", "Emin değilim"))
                note = st.text_input("Notun", placeholder="İstersen kısa bir gerekçe yaz")
                submitted = st.form_submit_button("Değerlendirmeyi kaydet")
            if submitted:
                label = {"Doğru": "correct", "Yanlış": "incorrect", "Emin değilim": "uncertain"}[feedback]
                store.add_feedback(selected["id"], label, note)
                st.success("Değerlendirme kaydedildi.")

        if symbol in EXAMPLES:
            image_path, caption = EXAMPLES[symbol]
            with st.expander("Kullanıcının referans çizimi"):
                st.image(str(image_path), caption=caption,
                         alt=f"{symbol} için kullanıcının kabul ettiği geçmiş 1H range çizimi")

        with st.expander("Kaçırılan range bildir"):
            with st.form("missed_range_form"):
                missed_note = st.text_area(
                    "Kaçırılan range’in tarihini, RH/RL seviyelerini ve neden geçerli olduğunu yaz",
                    placeholder="Örn. 15.12.2026 14:00 TSİ; RH …; RL …; grafik dosyası …",
                )
                missed_submit = st.form_submit_button("Kaçırılan range’i kaydet")
            if missed_submit:
                if missed_note.strip():
                    store.add_feedback(f"missing:{symbol}", "missed", missed_note)
                    st.success("Kaçırılan range inceleme listesine kaydedildi.")
                else:
                    st.error("İnceleyebilmemiz için en azından tarih ve sınırları yaz.")

        with st.expander("Son tarama durumları"):
            status_rows = [{"Piyasa": item, "Durum": status.get(item, {}).get("state", "Bekliyor"),
                            "Son kontrol (TSİ)": stamp(status[item]["checked_ms"]) if item in status else "—",
                            "Son kapanış (TSİ)": stamp(status[item]["latest_closed_ms"]) if item in status else "—",
                            "Mum sayısı": status.get(item, {}).get("candle_count", 0)}
                           for item in settings.symbols]
            st.dataframe(pd.DataFrame(status_rows), hide_index=True,
                         alt="İzlenen OKX piyasaları için son tarama ve veri kapanış zamanları")
    finally:
        store.close()


st.set_page_config(page_title="Range dedektörü | OKX 1H", page_icon=":material/candlestick_chart:", layout="wide")
st.title("Range dedektörü")
st.caption("OKX · USDT sürekli vadeli · 1 saatlik kapanmış mumlar · Yerel pilot")
dashboard()
