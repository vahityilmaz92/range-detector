"""Local review panel for confirmed 1H range detections."""

from __future__ import annotations

import time
from html import escape

import pandas as pd
import streamlit as st

from range_detector.chart import build_chart
from range_detector.panel import (
    active_ranges_csv,
    coin_name,
    dt,
    empty_state_html,
    evidence_html,
    evidence_items,
    feedback_label,
    filter_sort_groups,
    fmt_price,
    group_active_ranges,
    hero_html,
    openmarket_url,
    panel_coin_url,
    price_summary,
    preview_svg,
    range_option_label,
    range_position,
    range_table_html,
    range_width_pct,
    relative_time,
    stat_cards_html,
    symbol_from_query,
    ts,
)
from range_detector.panel_style import panel_css
from range_detector.settings import DB_PATH, ROOT, load_settings
from range_detector.store import Store

EXAMPLES = {
    "AVAX-USDT-SWAP": (ROOT / "HWxnOp6WkAE4D-W.jpg", "1. görsel: kabul edilen OKX AVAX 1H çizimi"),
    "AAVE-USDT-SWAP": (ROOT / "HZlMy5wXoAAXLb6.jpg", "7. görsel: kabul edilen OKX AAVE 1H çizimi"),
}
SORT_OPTIONS = {"Tespit zamanı": "detected", "Bant genişliği": "width",
                "Başlangıç": "start", "Piyasa (A–Z)": "symbol"}
ONLY_OPTIONS = {"Tümü": None, "Güncel": "fresh", "Gecikmiş": "stale"}


def render_missed_form(store: Store, symbol: str) -> None:
    with st.expander("Kaçırılan range bildir"):
        with st.form("missed_range_form"):
            missed_note = st.text_area(
                f"{coin_name(symbol)} için kaçırılan range’i bildir",
                placeholder="Örn. 15.12.2026 14:00 TSİ; RH …; RL …; neden geçerli olduğu …",
            )
            missed_submit = st.form_submit_button("Kaçırılan range’i kaydet")
        if missed_submit:
            if missed_note.strip():
                store.add_feedback(f"missing:{symbol}", "missed", missed_note)
                st.success("Kaçırılan range inceleme listesine kaydedildi.")
            else:
                st.error("İnceleyebilmemiz için en azından tarih ve sınırları yaz.")


def render_chart_section(store: Store, symbol: str, all_ranges: list[dict], theme: str) -> None:
    symbol_ranges = [row for row in all_ranges if row["symbol"] == symbol]
    active_ranges = [row for row in symbol_ranges if row["ended_ms"] is None]
    options = ["all"] + [row["id"] for row in active_ranges]
    labels = {"all": "Tüm geçerli range’ler"}
    labels.update({row["id"]: range_option_label(row) for row in active_ranges})
    selected_id = st.segmented_control(
        "İncelenecek range", options, default="all", format_func=lambda value: labels[value],
        key=f"chart_range_{symbol}", label_visibility="collapsed",
    )
    selected = next((row for row in active_ranges if row["id"] == selected_id), None)
    candles = store.load_candles(symbol)
    if not candles:
        st.info("Bu piyasa için mum verisi henüz alınmadı.")
        return
    st.caption(f"OKX 1H veri kapsamı: {ts(candles[0].open_ms)} – {ts(candles[-1].close_ms)} TSİ. "
               "Daha eski range’ler taranmamış olabilir.")
    if selected is not None:
        position = range_position(float(candles[-1].close), selected["rh"], selected["rl"])
        st.caption(f'Fiyat bant içinde %{position["pos_pct"]:.0f} konumda · '
                   f'RH’a %{position["to_rh_pct"]:.2f} · RL’e %{position["to_rl_pct"]:.2f} uzaklıkta · '
                   f'seçili bant %{range_width_pct(selected):.2f}')
    st.plotly_chart(build_chart(symbol, candles, active_ranges, selected, theme),
                    theme=None, width="stretch", config={"displaylogo": False},
                    alt=f"{symbol} mumları ve doğrulanmış range sınırları")
    if selected is None:
        return
    st.subheader("Tespit kanıtı")
    st.html(evidence_html(evidence_items(selected, candles)))
    if selected["ended_ms"]:
        st.caption("Sona erme nedeni: RH üstünde veya RL altında ilk 1H mum kapanışı (RNG-008).")
    history = store.load_feedback(selected["id"])
    if history:
        st.caption(f"Bu tespit için kayıtlı {len(history)} değerlendirme:")
        for item in history:
            note = f' · {item["note"]}' if item["note"] else ""
            st.markdown(f'- **{feedback_label(item["label"])}** · {ts(item["created_ms"])}{note}')
    with st.form("feedback_form", clear_on_submit=True):
        feedback = st.selectbox("Bu tespiti nasıl değerlendiriyorsun?",
                                ("Doğru", "Yanlış", "Emin değilim"))
        note = st.text_input("Notun", placeholder="İstersen kısa bir gerekçe yaz")
        submitted = st.form_submit_button("Değerlendirmeyi kaydet", icon=":material/check:")
    if submitted:
        label = {"Doğru": "correct", "Yanlış": "incorrect", "Emin değilim": "uncertain"}[feedback]
        store.add_feedback(selected["id"], label, note)
        st.success("Değerlendirme kaydedildi.")


def render_reference_expander(symbol: str) -> None:
    if symbol not in EXAMPLES:
        return
    image_path, caption = EXAMPLES[symbol]
    with st.expander("Kullanıcının referans çizimi"):
        st.image(str(image_path), caption=caption,
                 alt=f"{symbol} için kullanıcının kabul ettiği geçmiş 1H range çizimi")


def render_list_view(store: Store, settings, all_ranges: list[dict], active: list[dict],
                     status: dict, fresh_symbols: set[str], now_ms: int, theme: str) -> None:
    total = len(settings.symbols)
    fresh = len(fresh_symbols)
    all_fresh = fresh == total
    st.html(hero_html(
        "Range dedektörü",
        "OKX · USDT sürekli vadeli · 1 saatlik kapanmış mumlar · yerel inceleme paneli",
        [
            (f'<b>{"Veri güncel" if all_fresh else "Veri gecikmiş"}</b> · {fresh}/{total}',
             "ok" if all_fresh else "warn"),
            (f'Son tarama <b>{dt(now_ms).strftime("%H:%M:%S")}</b> · 30 sn’de bir yenilenir', ""),
            (f'Kural sürümü <b>{escape(str(settings.rules.version))}</b>', ""),
        ],
    ))
    groups_all = group_active_ranges(active)
    cards = [
        {"label": "İzlenen piyasa", "value": str(total), "sub": "OKX USDT sürekli vadeli · 1H"},
        {"label": "Güncel veri", "value": f"{fresh}/{total}",
         "sub": "tüm piyasalar güncel" if all_fresh else "gecikmiş piyasa var"},
        {"label": "Geçerli range", "value": str(len(active)),
         "sub": f"{len(groups_all)} coin" if active else "doğrulanmış range yok"},
    ]
    if groups_all:
        widest = max(groups_all, key=lambda group: range_width_pct(group["latest"]))
        cards.append({
            "label": "En geniş bant",
            "value": f'%{range_width_pct(widest["latest"]):.1f}',
            "sub": f'{coin_name(widest["symbol"])} · RH {fmt_price(widest["latest"]["rh"])} / '
                   f'RL {fmt_price(widest["latest"]["rl"])}',
        })
    st.html(stat_cards_html(cards))
    if not all_fresh:
        st.warning("Bir veya daha fazla piyasanın verisi güncel değil. Eski tespitleri yeni gibi değerlendirmeyin.")
    for symbol in settings.symbols:
        state = status.get(symbol)
        if state and state["state"] != "ok":
            st.error(f'{symbol}: {state["state"]} — {state["error"] or "veri gecikmesi"}')

    list_tab, chart_tab, history_tab = st.tabs(["Geçerli range’ler", "Grafik ve kanıt", "Geçmiş ve tarama"])
    with list_tab:
        if not groups_all:
            st.html(empty_state_html("Şu anda doğrulanmış geçerli range yok.",
                                     "Tarayıcı yeni 1H kapanışını işlediğinde liste burada güncellenir."))
        else:
            bar = st.columns([2.2, 1.4, 1.7, 1.1], vertical_alignment="bottom")
            with bar[0]:
                query = st.text_input("Coin ara", placeholder="Coin ara: AVAX…",
                                      label_visibility="collapsed", key="table_query")
            with bar[1]:
                sort_label = st.selectbox("Sırala", list(SORT_OPTIONS),
                                          label_visibility="collapsed", key="table_sort")
            with bar[2]:
                only_label = st.segmented_control("Durum", list(ONLY_OPTIONS), default="Tümü",
                                                  label_visibility="collapsed", key="table_only") or "Tümü"
            filtered = filter_sort_groups(groups_all, query=query, only=ONLY_OPTIONS[only_label],
                                          sort=SORT_OPTIONS[sort_label], fresh_symbols=fresh_symbols)
            with bar[3]:
                st.download_button(
                    "CSV indir",
                    data=active_ranges_csv(filtered, now_ms=now_ms,
                                           fresh_symbols=fresh_symbols).encode("utf-8"),
                    file_name=f'gecerli-range-{dt(now_ms).strftime("%Y%m%d-%H%M")}.csv',
                    mime="text/csv", key="csv_download", icon=":material/download:", width="stretch",
                )
            if not filtered:
                st.html(empty_state_html("Eşleşen range yok.",
                                         "Arama metnini veya durum filtresini değiştirin."))
            else:
                columns = ["Piyasa", "Range", "RH", "RL", "Genişlik %", "Başlangıç (TSİ)", "Tespit", "Durum"]
                rows = []
                for group in filtered:
                    top = group["latest"]
                    is_fresh = group["symbol"] in fresh_symbols
                    rows.append({
                        "label": coin_name(group["symbol"]),
                        "badge": coin_name(group["symbol"])[:2],
                        "href": panel_coin_url(group["symbol"]),
                        "preview": preview_svg(store.load_candles(group["symbol"]), group["ranges"],
                                               group["symbol"], theme=theme),
                        "cells": [str(group["count"]), fmt_price(top["rh"]), fmt_price(top["rl"]),
                                  f"{range_width_pct(top):.2f}", ts(top["start_ms"]),
                                  relative_time(now_ms, top["detected_ms"]),
                                  "Güncel" if is_fresh else "Veri gecikmiş"],
                        "tone": "ok" if is_fresh else "warn",
                    })
                st.html(range_table_html(columns, rows))
                st.caption(f"{len(filtered)} coin gösteriliyor · toplam {len(groups_all)} coin · "
                           "coin adının üzerine gelince mini grafik belirir; tıklayınca coin görünümü "
                           "yeni sekmede açılır.")
    with chart_tab:
        symbol = st.selectbox("Grafikte incelenecek piyasa", settings.symbols, key="chart_symbol")
        st.link_button(f"OpenMarket’te aç: {coin_name(symbol)} ↗", openmarket_url(symbol),
                       icon=":material/open_in_new:")
        render_chart_section(store, symbol, all_ranges, theme)
        render_reference_expander(symbol)
        render_missed_form(store, symbol)
    with history_tab:
        ended_rows = [row for row in all_ranges if row["ended_ms"] is not None][:50]
        st.subheader("Sona eren range’ler")
        if ended_rows:
            st.dataframe(pd.DataFrame([{
                "Piyasa": row["symbol"], "RH": float(row["rh"]), "RL": float(row["rl"]),
                "Genişlik %": round((float(row["rh"]) - float(row["rl"])) / float(row["rl"]) * 100, 2),
                "İlk tespit (TSİ)": ts(row["detected_ms"]),
                "Sona erme (TSİ)": ts(row["ended_ms"]),
                "Neden": "Sınır dışı 1H kapanış (RNG-008)",
            } for row in ended_rows]), hide_index=True, height=300, width="stretch",
                alt="Son 50 sona eren range ve ilk sınır dışı kapanış zamanları")
        else:
            st.info("Kayıtlı sona eren range yok.")
        with st.expander("Son tarama durumları"):
            status_rows = [{
                "Piyasa": item, "Durum": status.get(item, {}).get("state", "Bekliyor"),
                "Son kontrol (TSİ)": ts(status[item]["checked_ms"]) if item in status else "—",
                "Son kapanış (TSİ)": ts(status[item]["latest_closed_ms"]) if item in status else "—",
                "Mum sayısı": status.get(item, {}).get("candle_count", 0),
            } for item in settings.symbols]
            st.dataframe(pd.DataFrame(status_rows), hide_index=True, width="stretch",
                         alt="İzlenen OKX piyasaları için son tarama ve veri kapanış zamanları")


def render_coin_view(store: Store, settings, all_ranges: list[dict], symbol: str,
                     fresh_symbols: set[str], theme: str) -> None:
    if st.button("← Tüm piyasalar", icon=":material/arrow_back:", key="back_to_list"):
        st.query_params.clear()
        st.rerun()
    candles = store.load_candles(symbol)
    summary = price_summary(candles)
    active_ranges = [row for row in all_ranges if row["symbol"] == symbol and row["ended_ms"] is None]
    is_fresh = symbol in fresh_symbols
    st.html(hero_html(
        f"{coin_name(symbol)} · 1H",
        "OKX · USDT sürekli vadeli perpetual · kapanmış 1 saatlik mumlar",
        [
            (f'<b>{"Veri güncel" if is_fresh else "Veri gecikmiş"}</b>', "ok" if is_fresh else "warn"),
            (f'<b>{len(active_ranges)}</b> geçerli range', "" if active_ranges else "warn"),
            (f'Kural sürümü <b>{escape(str(settings.rules.version))}</b>', ""),
        ],
    ))
    cards = []
    if summary["last"] is not None:
        cards.append({"label": "Son kapanış", "value": fmt_price(summary["last"]),
                      "sub": f'{ts(candles[-1].open_ms)} TSİ mumu · USDT'})
        change = summary["change_24h_pct"]
        if change is not None:
            cards.append({"label": "24 saat değişim", "value": f"{change:+.2f}%",
                          "sub": f'24s aralık {fmt_price(summary["low_24h"])} – {fmt_price(summary["high_24h"])}',
                          "tone": "pos" if change >= 0 else "neg"})
        cards.append({"label": "Veri kapsamı", "value": f"{len(candles)} mum",
                      "sub": f'{dt(candles[0].open_ms).strftime("%d.%m.%Y")} – '
                             f'{dt(candles[-1].open_ms).strftime("%d.%m.%Y")}'})
    if cards:
        st.html(stat_cards_html(cards))
    st.link_button(f"OpenMarket’te aç: {coin_name(symbol)} ↗", openmarket_url(symbol),
                   icon=":material/open_in_new:")
    render_chart_section(store, symbol, all_ranges, theme)
    render_reference_expander(symbol)
    render_missed_form(store, symbol)


@st.fragment(run_every="30s")
def dashboard() -> None:
    # İlk yüklemede istemci teması raporlanmadan st.context.theme.type "light" dönüyor;
    # Streamlit teması config.toml'da koyu olduğundan ilk çizim koyu alınır, sonra istemcinin
    # bildirdiği tema izlenir.
    if st.session_state.get("_theme_ready"):
        theme = st.context.theme.type or "dark"
    else:
        theme = "dark"
        st.session_state["_theme_ready"] = True
    st.html(panel_css(theme))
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
        fresh_symbols = {
            symbol for symbol in settings.symbols
            if symbol in status and status[symbol]["state"] == "ok"
            and now_ms - status[symbol]["checked_ms"] <= 2 * settings.poll_seconds * 1000
        }
        query_symbol = symbol_from_query(st.query_params, settings.symbols)
        coin_view = query_symbol is not None and st.query_params.get("view") == "coin"
        if query_symbol is not None and st.session_state.get("_query_symbol") != query_symbol:
            st.session_state["chart_symbol"] = query_symbol
            st.session_state["_query_symbol"] = query_symbol

        if coin_view:
            render_coin_view(store, settings, all_ranges, query_symbol, fresh_symbols, theme)
        else:
            render_list_view(store, settings, all_ranges, active, status, fresh_symbols, now_ms, theme)
    finally:
        store.close()


st.set_page_config(page_title="Range dedektörü | OKX 1H", page_icon=":material/candlestick_chart:", layout="wide")
dashboard()
