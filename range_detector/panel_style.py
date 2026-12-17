"""Panelin görsel dili: palet belirteçleri, tema seçimi ve tek CSS bloğu."""

from __future__ import annotations

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0B1220",
        "surface": "#111A2C",
        "surface2": "#16223A",
        "border": "#1F2E4A",
        "text": "#E2E8F0",
        "muted": "#8CA0BE",
        "accent": "#38BDF8",
        "on_accent": "#04111F",
        "positive": "#34D399",
        "negative": "#F87171",
        "warn": "#F59E0B",
        "eq": "#94A3B8",
        "preview_bg": "#0F172A",
    },
    "light": {
        "bg": "#F5F7FB",
        "surface": "#FFFFFF",
        "surface2": "#EEF2F9",
        "border": "#D8E0EC",
        "text": "#0F172A",
        "muted": "#5B6B84",
        "accent": "#0284C7",
        "on_accent": "#FFFFFF",
        "positive": "#059669",
        "negative": "#DC2626",
        "warn": "#B45309",
        "eq": "#64748B",
        "preview_bg": "#FFFFFF",
    },
}


def theme_tokens(theme: str | None) -> dict[str, str]:
    """Bilinmeyen/boş tema adında koyu belirteçleri döndürür."""
    return THEMES.get(theme or "dark", THEMES["dark"])


def panel_css(theme: str | None = "dark") -> str:
    """`:root` altında --rd-* değişkenleri + tüm .rd-* sınıflarını tek <style> bloğu olarak döndürür."""
    t = theme_tokens(theme)
    return f"""<style>
:root{{--rd-bg:{t['bg']};--rd-surface:{t['surface']};--rd-surface-2:{t['surface2']};--rd-border:{t['border']};
--rd-text:{t['text']};--rd-muted:{t['muted']};--rd-accent:{t['accent']};--rd-on-accent:{t['on_accent']};
--rd-positive:{t['positive']};--rd-negative:{t['negative']};--rd-warn:{t['warn']};--rd-eq:{t['eq']};
--rd-preview-bg:{t['preview_bg']};}}
.rd-hero{{display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;
  padding:16px 20px;border:1px solid var(--rd-border);border-radius:14px;
  background:linear-gradient(135deg,var(--rd-surface) 0%,var(--rd-surface-2) 100%);margin:2px 0 14px}}
.rd-brand{{display:flex;align-items:center;gap:12px;min-width:0}}
.rd-mark{{width:40px;height:40px;border-radius:11px;display:grid;place-items:center;flex:none;
  background:var(--rd-accent);color:var(--rd-on-accent);font-weight:800;font-size:.85rem;letter-spacing:.02em}}
.rd-title{{margin:0;font-size:1.3rem;font-weight:700;line-height:1.2;color:var(--rd-text)}}
.rd-sub{{margin:3px 0 0;font-size:.8rem;color:var(--rd-muted)}}
.rd-chips{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:flex-end}}
.rd-chip{{font-size:.74rem;padding:4px 10px;border-radius:999px;border:1px solid var(--rd-border);
  background:var(--rd-surface-2);color:var(--rd-muted);white-space:nowrap}}
.rd-chip b{{color:var(--rd-text);font-weight:600}}
.rd-chip.ok{{border-color:var(--rd-positive);color:var(--rd-positive)}}
.rd-chip.warn{{border-color:var(--rd-warn);color:var(--rd-warn)}}
.rd-cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:14px}}
.rd-card{{border:1px solid var(--rd-border);border-radius:12px;background:var(--rd-surface);padding:12px 16px}}
.rd-card-label{{font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:var(--rd-muted)}}
.rd-card-value{{font-size:1.55rem;font-weight:700;line-height:1.25;color:var(--rd-text);font-variant-numeric:tabular-nums}}
.rd-card-sub{{font-size:.76rem;color:var(--rd-muted)}}
.rd-card-value.pos{{color:var(--rd-positive)}}
.rd-card-value.neg{{color:var(--rd-negative)}}
.rd-panel{{border:1px solid var(--rd-border);border-radius:14px;background:var(--rd-surface);padding:6px 10px 10px;margin-bottom:12px}}
.rd-range-table{{width:100%;border-collapse:collapse;font-size:.88rem}}
.rd-range-table th{{text-align:left;color:var(--rd-muted);font-weight:600;font-size:.74rem;letter-spacing:.04em;
  text-transform:uppercase;padding:10px 10px;border-bottom:1px solid var(--rd-border);white-space:nowrap}}
.rd-range-table td{{padding:9px 10px;border-bottom:1px solid var(--rd-border);white-space:nowrap;color:var(--rd-text)}}
.rd-range-table tbody tr:last-child td{{border-bottom:none}}
.rd-range-table tbody tr:hover td{{background:var(--rd-surface-2)}}
.rd-range-table td.num{{text-align:right;font-variant-numeric:tabular-nums}}
.rd-range-table th.num{{text-align:right}}
.rd-coin-link{{display:inline-flex;align-items:center;gap:9px;color:var(--rd-text);font-weight:600;text-decoration:none}}
.rd-coin-link:hover{{color:var(--rd-accent)}}
.rd-coin-badge{{width:28px;height:28px;border-radius:8px;display:grid;place-items:center;flex:none;
  background:var(--rd-surface-2);border:1px solid var(--rd-border);color:var(--rd-accent);
  font-size:.64rem;font-weight:700;letter-spacing:.02em}}
.rd-pill{{display:inline-block;font-size:.72rem;font-weight:600;padding:2px 9px;border-radius:999px;
  border:1px solid var(--rd-border);background:var(--rd-surface-2);color:var(--rd-muted)}}
.rd-pill.ok{{color:var(--rd-positive);border-color:var(--rd-positive)}}
.rd-pill.warn{{color:var(--rd-warn);border-color:var(--rd-warn)}}
.rd-preview{{display:none}}
.rd-coin-link:hover .rd-preview{{display:block;position:fixed;top:50%;right:24px;transform:translateY(-50%);z-index:9999;
  background:var(--rd-preview-bg);border:1px solid var(--rd-border);border-radius:12px;padding:8px;
  box-shadow:0 16px 40px rgba(0,0,0,.45)}}
.rd-preview-img{{display:block;border-radius:6px}}
.rd-preview-note{{display:block;font-size:10px;color:var(--rd-muted);padding:2px 2px 0;text-align:right}}
.rd-empty{{border:1px dashed var(--rd-border);border-radius:12px;padding:28px 18px;text-align:center;
  color:var(--rd-muted);background:var(--rd-surface)}}
.rd-empty strong{{display:block;color:var(--rd-text);font-size:.95rem;margin-bottom:4px}}
.rd-evidence{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px;margin:6px 0 14px}}
.rd-ev{{border:1px solid var(--rd-border);border-radius:10px;background:var(--rd-surface);padding:10px 12px}}
.rd-ev-label{{display:flex;gap:8px;align-items:center;font-size:.72rem;letter-spacing:.03em;text-transform:uppercase;color:var(--rd-muted)}}
.rd-rule{{font-size:.66rem;font-weight:700;padding:1px 7px;border-radius:6px;background:var(--rd-surface-2);
  border:1px solid var(--rd-border);color:var(--rd-accent);text-transform:none;letter-spacing:0}}
.rd-ev-value{{font-size:.86rem;color:var(--rd-text);margin-top:5px;white-space:normal;line-height:1.4}}
</style>"""
