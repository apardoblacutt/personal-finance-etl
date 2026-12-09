"""Formats and visual style: dark violet theme, one violet palette for the whole dashboard."""
from __future__ import annotations

import math

import plotly.graph_objects as go

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
BG, SURFACE, SURFACE2, LINE, GRID = "#0d0f1c", "#151829", "#1c2036", "#2a2f4a", "#232842"
TEXT, TEXT2, TEXT3 = "#eceefe", "#b8bcd6", "#8186a6"
ACCENT, ACCENT2 = "#8b7cf6", "#b3a8ff"
PAL = ["#7c3aed", "#a855f7", "#6366f1", "#c084fc", "#8b5cf6", "#e879f9", "#818cf8", "#d8b4fe"]
COLORWAY = PAL + ["#6d28d9", "#9333ea", "#4f46e5", "#f0abfc", "#a78bfa", "#c026d3", "#5b21b6", "#e9d5ff"]

# One gradient for the whole dashboard (indigo -> violet -> lilac -> fuchsia), from the largest category to the smallest.
VIOLET = ["#4f46e5", "#6d28d9", "#7c3aed", "#9333ea", "#a855f7", "#c084fc", "#d946ef", "#e879f9", "#f5d0fe"]
LINE_ACCENT = "#a78bfa"
CURRENCY = ("#6d28d9", "#e879f9")  # bolivianos / dollars
# Many categories at once (historical analysis): 18 tones of the same violet family, alternating dark/light.
CATEGORICAL = ["#7c3aed", "#f0abfc", "#4f46e5", "#c4b5fd", "#c026d3", "#818cf8", "#5b21b6", "#f472b6", "#a78bfa",
               "#3730a3", "#e879f9", "#6366f1", "#86198f", "#ddd6fe", "#9333ea", "#fbcfe8", "#312e81", "#d8b4fe"]
GOOD, BAD, WARN = "#8b5cf6", "#f472b6", "#f2b84b"   # positive / negative within the violet palette


def _hex(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def gradient(n: int) -> list[str]:
    """n colors of the violet scale, from the largest category to the smallest."""
    pts = [_hex(c) for c in VIOLET]
    if n <= 1:
        return [VIOLET[2]]
    out = []
    for i in range(n):
        x = i / (n - 1) * (len(pts) - 1)
        a, t = int(x), x - int(x)
        b = min(a + 1, len(pts) - 1)
        c = tuple(round(pts[a][k] + (pts[b][k] - pts[a][k]) * t) for k in range(3))
        out.append("#{:02x}{:02x}{:02x}".format(*c))
    return out


def plotly_scale() -> list:
    return [[i / (len(VIOLET) - 1), c] for i, c in enumerate(VIOLET)]


def _nan(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def money(v, currency: str = "Bs", dec: int = 0) -> str:
    if _nan(v):
        return "–"
    sym = "$" if currency == "USD" else "Bs"
    return f"{'-' if v < 0 else ''}{sym} {abs(v):,.{dec}f}"


def num(v, dec: int = 0) -> str:
    return "–" if _nan(v) else f"{v:,.{dec}f}"


def pct(v, dec: int = 1) -> str:
    return "–" if _nan(v) else f"{100 * v:,.{dec}f}%"


def change_txt(v, dec: int = 1) -> str:
    return "–" if _nan(v) else f"{'▲ +' if v > 0 else '▼ ' if v < 0 else ''}{100 * v:,.{dec}f}%"


def month_txt(m: str) -> str:
    return f"{MONTHS[int(m[5:7]) - 1]} {m[:4]}"


def date_txt(d) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def layout(fig: go.Figure, height: int = 360, title: str | None = None, legend: bool = True, y_fmt: str | None = None) -> go.Figure:
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=14, color=TEXT), x=0, xanchor="left"))
    else:
        fig.update_layout(title=dict(text=""))
    fig.update_layout(
        template="plotly_dark", height=height, margin=dict(l=8, r=8, t=40 if title else 12, b=8),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", color=TEXT2, size=12),
        hovermode="x unified", colorway=COLORWAY, showlegend=legend,
        hoverlabel=dict(bgcolor="#1c2036", bordercolor="#3a4166", font=dict(color=TEXT)),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None,
                    font=dict(size=11, color=TEXT2), bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(showgrid=False, title=None, linecolor=LINE, tickfont=dict(color=TEXT3))
    fig.update_yaxes(gridcolor=GRID, title=None, zeroline=False, tickfont=dict(color=TEXT3))
    if y_fmt:
        fig.update_yaxes(tickformat=y_fmt)
    return fig


def rgba(h: str, a: float) -> str:
    r, g, b = _hex(h)
    return f"rgba({r},{g},{b},{a})"
