"""UI components: styles, header, KPI cards, section titles (same design as the private version)."""
from __future__ import annotations

import html

import streamlit as st

from dashboard.theme import ACCENT, BG, LINE, SURFACE, SURFACE2, TEXT, TEXT2, TEXT3  # noqa: F401

CSS = f"""
<style>
html, body, [class*="css"] {{ font-family: Inter, "Segoe UI", system-ui, -apple-system, sans-serif; }}
.stApp {{ background: {BG}; }}
.block-container {{ padding-top: 3.2rem; padding-bottom: 3rem; max-width: 1380px; }}
header[data-testid="stHeader"] {{ background: rgba(13,15,28,.92); border-bottom: 1px solid {LINE}; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border-color: {LINE} !important; border-radius: 12px; }}
div[data-testid="stExpander"] details {{ background: {SURFACE}; border-color: {LINE}; border-radius: 12px; }}
.w-top {{ display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap; margin: 0 0 6px; }}
.w-brand {{ display:flex; align-items:center; gap:12px; }}
.w-mark {{ width:42px; height:42px; border-radius:11px; display:grid; place-items:center; font-weight:750; font-size:18px;
    color:#ffffff; background:linear-gradient(135deg,#7c3aed 0%,#d946ef 100%); }}
.w-brand h1 {{ font-size:19px; font-weight:650; margin:0; color:{TEXT}; letter-spacing:-.01em; padding:0; }}
.w-brand p {{ color:{TEXT3}; font-size:12.5px; margin:0; }}
.w-badge {{ display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border:1px solid {LINE};
    border-radius:999px; background:{SURFACE}; color:{TEXT2}; font-size:12.5px; }}
.w-badge i {{ width:7px; height:7px; border-radius:50%; background:#0ca30c; display:inline-block; }}
.w-badge.warn i {{ background:#fab219; }}
.w-sec {{ font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:{TEXT3}; margin:26px 2px 10px;
    display:flex; gap:10px; align-items:center; }}
.w-sec::after {{ content:""; flex:1; height:1px; background:{LINE}; }}
.w-story {{ color:{TEXT2}; font-size:15.5px; line-height:1.65; margin:-2px 2px 12px; }}
.w-story b {{ color:{TEXT}; }}
.w-kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin:4px 0 14px; }}
.w-kpi {{ background:{SURFACE}; border:1px solid {LINE}; border-radius:12px; padding:13px 15px; min-width:0; }}
.w-kpi.oro {{ border-color:#4c3f8f; background:linear-gradient(180deg,#221c47 0%,{SURFACE} 85%); }}
.w-kpis.vert {{ grid-template-columns:1fr; gap:10px; margin:0; }}
.w-kpis.vert .w-kpi {{ padding:10px 15px; display:grid; grid-template-columns:1fr auto; column-gap:12px; align-items:center; }}
.w-kpis.vert .w-kpis.mini {{ grid-template-columns:repeat(6,minmax(0,1fr)); gap:8px; margin:2px 0 14px; }}
@media (max-width: 900px) {{ .w-kpis.mini {{ grid-template-columns:repeat(3,minmax(0,1fr)); }} }}
.w-kpis.mini .w-kpi {{ padding:8px 11px; border-radius:10px; }}
.w-kpis.mini .w-kpi .k {{ font-size:10.5px; letter-spacing:.05em; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.w-kpis.mini .w-kpi .v {{ font-size:18px; margin-top:1px; }}
.w-kpis.mini .w-kpi .s {{ font-size:11.5px; line-height:1.35; }}
.w-kpi .k {{ grid-column:1; }}
.w-kpis.vert .w-kpi .s {{ grid-column:1; grid-row:2; margin-top:1px; }}
.w-kpis.vert .w-kpi .v {{ grid-column:2; grid-row:1 / span 2; font-size:21px; margin:0; }}
.w-kpi .k {{ font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:{TEXT3}; }}
.w-kpi .v {{ font-size:22px; font-weight:650; letter-spacing:-.02em; margin-top:3px; color:{TEXT};
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-variant-numeric:tabular-nums; }}
.w-kpi .s {{ font-size:12.5px; color:{TEXT3}; margin-top:2px; line-height:1.35; }}
.w-kpi .up {{ color:#34c3a0; }} .w-kpi .down {{ color:#e8657f; }}
.w-card-t {{ font-size:15.5px; font-weight:620; color:{TEXT}; margin:0; }}
.w-card-s {{ color:{TEXT3}; font-size:14px; margin:2px 0 6px; }}
.w-lista {{ list-style:none; margin:6px 0 0; padding:0; display:flex; flex-direction:column; gap:6px; }}
.w-lista li {{ display:flex; justify-content:space-between; gap:12px; font-size:14px; color:{TEXT2};
    border-bottom:1px dashed {LINE}; padding:4px 0; }}
.w-lista li b {{ color:{TEXT}; font-variant-numeric:tabular-nums; font-weight:600; }}
.w-lista li.ok {{ color:{TEXT3}; text-decoration:line-through; }}
.w-lista li.ok b {{ color:{TEXT3}; }}
.w-tag {{ font-size:11px; padding:2px 8px; border-radius:999px; border:1px solid #16482f; background:#10281c; color:#8fdcb4; margin-left:6px; }}
.w-tag.warn {{ border-color:#4c3f8f; background:#1f1a3d; color:#d8d0ff; }}
.w-banner {{ background:#1a1836; border:1px solid #3d3678; color:#d8d0ff; border-radius:12px; padding:10px 14px;
    margin:6px 0 14px; font-size:13px; }}
div[data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {LINE}; margin-bottom: 6px; }}
button[data-baseweb="tab"] {{ padding: 8px 16px; }}
button[data-baseweb="tab"] p {{ font-size: 15px; font-weight: 600; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: {ACCENT}; }}
div[data-baseweb="tab-highlight"] {{ background-color: {ACCENT}; }}
.w-h1 {{ font-size:27px; font-weight:720; color:{TEXT}; letter-spacing:-.02em; margin:18px 2px 2px; }}
.w-h1-s {{ color:{TEXT3}; font-size:13.5px; letter-spacing:.04em; text-transform:uppercase; margin:0 2px 8px; }}
.w-h {{ font-size:21px; font-weight:680; color:{TEXT}; letter-spacing:-.015em; margin:30px 2px 4px; }}
.w-h-s {{ color:{TEXT2}; font-size:15.5px; line-height:1.65; margin:0 2px 14px; }}
.w-h-s b {{ color:{TEXT}; }}
.w-barra {{ height:8px; border-radius:99px; background:{LINE}; overflow:hidden; margin:6px 4px 2px; }}
.w-barra i {{ display:block; height:100%; border-radius:99px; }}
.w-barra-t {{ display:flex; justify-content:space-between; font-size:14px; color:{TEXT3}; margin:12px 4px 0; }}
.w-relato {{ color:{TEXT2}; font-size:15.5px; line-height:1.65; margin:2px 4px 6px; }}
.w-relato b {{ color:{TEXT}; font-weight:620; }}
.w-relato ul {{ margin:8px 0 0; padding-left:0; list-style:none; display:flex; flex-direction:column; gap:8px; }}
.w-relato li {{ padding-left:14px; border-left:3px solid var(--c, {ACCENT}); line-height:1.55; }}
.w-relato li small {{ display:block; color:{TEXT3}; font-size:13px; }}
div[data-testid="stCaptionContainer"] p {{ font-size:13.5px; }}
.w-ayuda {{ color:{TEXT3}; font-size:12.5px; line-height:1.5; margin:-4px 2px 10px; }}
div[data-testid="stExpander"] summary p {{ font-weight:600; }}
.w-foot {{ border-top:1px solid {LINE}; margin-top:28px; padding-top:12px; color:{TEXT3}; font-size:12px;
    display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; }}
</style>
"""


def styles():
    st.markdown(CSS, unsafe_allow_html=True)


def esc(t) -> str:
    return html.escape(str(t))


def header(owner: str, status_txt: str, warn: bool = False):
    ini = "".join(p[0] for p in owner.split()[:2]).upper() or "PF"
    st.markdown(f"""<div class="w-top"><div class="w-brand"><div class="w-mark">{esc(ini)}</div>
        <div><h1>Personal finances</h1><p>{esc(owner)} · Banco Andino + Andes Credit Union (fictional)</p></div></div>
        <span class="w-badge{' warn' if warn else ''}"><i></i>{esc(status_txt)}</span></div>""", unsafe_allow_html=True)


def main_title(text: str, date_txt: str | None = None):
    st.markdown(f'<div class="w-h1">{esc(text)}</div>' + (f'<div class="w-h1-s">{esc(date_txt)}</div>' if date_txt else ""),
                unsafe_allow_html=True)


def title(text: str, sub: str | None = None):
    """Large title outside the charts, with an optional subtitle (accepts <b>)."""
    st.markdown(f'<div class="w-h">{esc(text)}</div>' + (f'<div class="w-h-s">{sub}</div>' if sub else ""), unsafe_allow_html=True)


def story(html_txt: str):
    """Explanatory text next to a chart (accepts <b>, <ul><li>)."""
    st.markdown(f'<div class="w-relato">{html_txt}</div>', unsafe_allow_html=True)


def bar(text: str, value_txt: str, fraction: float, color: str):
    """Horizontal progress bar with a label on the left and the value on the right."""
    w = max(0.0, min(fraction, 1.0)) * 100
    st.markdown(f'<div class="w-barra-t"><span>{text}</span><b style="color:{color}">{esc(value_txt)}</b></div>'
                f'<div class="w-barra"><i style="width:{w:.1f}%;background:{color}"></i></div>', unsafe_allow_html=True)


def card_title(title_: str, sub: str | None = None):
    st.markdown(f'<p class="w-card-t">{esc(title_)}</p>' + (f'<p class="w-card-s">{sub}</p>' if sub else ""), unsafe_allow_html=True)


def kpis(items: list[tuple], gold: tuple[int, ...] = (), vertical: bool = False, mini: bool = False, cols: int | None = None):
    """items: (label, value, subtitle, class 'up'/'down')."""
    cells = []
    for i, it in enumerate(items):
        lab, val, sub = it[0], it[1], it[2] if len(it) > 2 else ""
        cls = it[3] if len(it) > 3 and it[3] else ""
        cells.append(f'<div class="w-kpi{" oro" if i in gold else ""}"><div class="k">{esc(lab)}</div>'
                     f'<div class="v" title="{esc(val)}">{esc(val)}</div><div class="s {cls}" title="{esc(sub)}">{esc(sub)}</div></div>')
    classes = "w-kpis" + (" vert" if vertical else "") + (" mini" if mini else "")
    style = f' style="grid-template-columns:repeat({cols},minmax(0,1fr))"' if cols else ""
    st.markdown(f'<div class="{classes}"{style}>{"".join(cells)}</div>', unsafe_allow_html=True)


def items_list(rows: list[tuple[str, str, bool]]):
    """(text, amount, done)"""
    li = "".join(f'<li class="{"ok" if ok else ""}"><span>{esc(t)}</span><b>{esc(v)}</b></li>' for t, v, ok in rows)
    st.markdown(f'<ul class="w-lista">{li}</ul>', unsafe_allow_html=True)


def note(text: str):
    st.markdown(f'<div class="w-banner">{text}</div>', unsafe_allow_html=True)


def footer(updated: str):
    st.markdown(f"""<div class="w-foot"><span>Sources: synthetic statements of Banco Andino and Andes Credit Union (fictional) ·
        official exchange rate of the Central Bank of Bolivia at each month-end</span>
        <span>Database refreshed: {esc(updated.replace('T', ' ')[:16])} ·
        <a style="color:#b3a8ff" href="https://github.com/apardoblacutt/personal-finance-etl">code on GitHub</a></span></div>""",
                unsafe_allow_html=True)


def cls(v, better_if_up: bool = True) -> str:
    if v is None or v != v or v == 0:
        return ""
    return "up" if (v > 0) == better_if_up else "down"
