"""Personal finance dashboard (Streamlit) — public demo with synthetic data, same design as the author's private version.

Tabs: 1) today's balances (current month, month-end close) · 2) monthly analysis · 3) historical analysis ·
4) projections.  Run: streamlit run streamlit_app.py
"""
from __future__ import annotations

import calendar
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import data as D
from dashboard.theme import (
    ACCENT,
    BAD,
    CATEGORICAL,
    CURRENCY,
    GOOD,
    LINE_ACCENT,
    TEXT2,
    TEXT3,
    WARN,
    change_txt,
    date_txt,
    gradient,
    layout,
    money,
    month_txt,
    num,
    pct,
    plotly_scale,
    rgba,
)
from dashboard.ui import bar, card_title, cls, footer, header, items_list, kpis, main_title, note, story, styles, title

st.set_page_config(page_title="Personal finances · demo", page_icon="💰", layout="wide")
styles()
CFG = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False, "showAxisDragHandles": False}
CFG_BIG = {"displayModeBar": True, "displaylogo": False, "scrollZoom": True, "responsive": True,
           "modeBarButtonsToRemove": ["lasso2d", "select2d", "toImage"]}
_N_CHART = [0]


def _plot(fig: go.Figure, cfg: dict, key: str | None = None) -> None:
    st.plotly_chart(fig, width="stretch", config=cfg, key=key)


@st.dialog("Chart, full size", width="large")
def _enlarge(fig: go.Figure) -> None:
    f = go.Figure(fig)
    f.update_layout(dragmode="zoom", height=max(int((fig.layout.height or 320) * 1.5), 480))
    f.update_xaxes(fixedrange=False)
    f.update_yaxes(fixedrange=False)
    st.caption("Drag to zoom into a period · double-tap to see it whole again · tap the legend to show or hide series.")
    _plot(f, CFG_BIG, key="chart_enlarged")


def chart(fig: go.Figure) -> None:
    """Fixed chart (no zoom or drag, so the page scrolls on a phone) with a button to open it full size,
    where zoom and the legend work."""
    _N_CHART[0] += 1
    fixed = go.Figure(fig)
    fixed.update_layout(dragmode=False)
    fixed.update_xaxes(fixedrange=True)
    fixed.update_yaxes(fixedrange=True)
    _plot(fixed, CFG)
    _, right = st.columns([5, 1])
    if right.button("⤢ View larger", key=f"enlarge_{_N_CHART[0]}", type="tertiary"):
        _enlarge(fig)


T = D.data()
mov, usd, monthly, fxs, meta = T["mov"], T["usd"], T["monthly"], T["fx"], T["meta"]
fx_month = dict(zip(fxs.month, fxs.fx, strict=True))
d_min, d_max = mov.date.min().date(), mov.date.max().date()
months = sorted(mov.month.unique())
cur_month = d_max.strftime("%Y-%m")
all_cats = mov[mov.type == "Expense"].groupby("category").amount_bs.sum().sort_values().index.tolist()


def cat_palette() -> dict:
    """One violet gradient: the category with the most spending gets the darkest tone."""
    order = list(reversed(all_cats))
    return dict(zip(order, gradient(len(order)), strict=True))


cat_color = cat_palette()

# ---------------------------------------------------------------- header
c1, c2, c3 = st.columns([4.2, 1.1, 1.2], vertical_alignment="center")
with c1:
    header("Demo profile", f"Data as of {date_txt(d_max)}")
currency = c2.segmented_control("Currency", ["Bs", "USD"], default="Bs", key="currency", label_visibility="collapsed") or "Bs"
with c3.popover("Database", width="stretch"):
    st.caption(f"Refreshed: **{meta.get('refreshed_at', '')[:16].replace('T', ' ')}**  \n"
               f"Banco Andino: {date_txt(d_min)} → {date_txt(d_max)} · {meta.get('transactions')} transactions  \n"
               f"{meta.get('files')} files read · {meta.get('duplicates_dropped')} duplicates dropped · "
               f"{pct(meta.get('share_auto_classified'), 1)} classified automatically · {meta.get('to_review')} to review")
    if st.button("Reload", width="stretch"):
        st.cache_data.clear()
        st.rerun()
    st.caption("All data is synthetic: Banco Andino and Andes Credit Union are fictional institutions.")

COL = "amount_usd" if currency == "USD" else "amount_bs"
M = lambda v, dec=0: money(v, currency, dec)  # noqa: E731


def balances_at(d: date) -> dict:
    """Banco Andino (Bs) and Andes Credit Union (USD) balances at the end of day d."""
    b = mov[mov.date.dt.date <= d]
    if len(b):
        sb = float(b.balance_bs.iloc[-1])
    else:  # before the first transaction: opening balance of the first statement
        p0 = mov.iloc[0]
        sb = float(p0.balance_bs - p0.amount_bs)
    u = usd[usd.date.dt.date <= d]
    su = float(u.balance_usd.iloc[-1]) if len(u) else 0.0
    k = d.strftime("%Y-%m")
    t = fx_month.get(k) or (list(fx_month.values())[0] if k < min(fx_month) else list(fx_month.values())[-1])
    return dict(bob_bs=sb, usd_usd=su, fx=t, total_bs=sb + su * t, total_usd=sb / t + su)


def in_currency(s: dict) -> tuple[float, float, float]:
    """(bolivianos account, dollar account, total) in the chosen currency."""
    if currency == "USD":
        return s["bob_bs"] / s["fx"], s["usd_usd"], s["total_usd"]
    return s["bob_bs"], s["usd_usd"] * s["fx"], s["total_bs"]


def currency_donut(s: dict, height: int = 300) -> go.Figure:
    b, u, t = in_currency(s)
    c_bs, c_usd = CURRENCY
    fig = go.Figure(go.Pie(labels=["Bolivianos · Banco Andino", "Dollars · Andes CU"], values=[b, u], hole=.62, sort=False,
                           marker=dict(colors=[c_bs, c_usd], line=dict(color="#151829", width=2)),
                           textinfo="percent", hovertemplate="%{label}<br>%{value:,.0f} · %{percent}<extra></extra>"))
    fig.add_annotation(text=f"<b>{M(t)}</b><br><span style='font-size:11px;color:{TEXT3}'>net worth</span>",
                       showarrow=False, font=dict(size=15, color=TEXT2))
    layout(fig, height=height)
    fig.update_layout(hovermode="closest", legend=dict(y=-0.08, yanchor="top", orientation="h"))
    return fig


def short(c: str) -> str:
    """Shorter category names for legends and axes."""
    return (c.replace("Restaurants and nights out", "Restaurants").replace("Health and personal care", "Health and care")
            .replace("Phone and internet", "Phone"))


def wrap(t: str, width: int = 12) -> str:
    out, line = [], ""
    for w in t.split():
        if line and len(line) + 1 + len(w) > width:
            out.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return "<br>".join(out + [line])


def spending_donut(series: pd.Series, total: float, height: int = 300, legend: bool = True, colors: dict | None = None) -> go.Figure:
    colors = colors or cat_color
    tot = series.sum() or 1
    names = [f"{short(c)} · {pct(v / tot, 0)}" for c, v in series.items()] if legend else list(series.index)
    fig = go.Figure(go.Pie(labels=names, values=series.values, hole=.55, sort=False,
                           marker=dict(colors=[colors.get(c, ACCENT) for c in series.index], line=dict(color="#151829", width=2)),
                           textinfo="percent", textposition="inside", insidetextorientation="horizontal",
                           hovertemplate="%{label}<br>%{value:,.0f}<extra></extra>"))
    fig.add_annotation(text=f"<b>{M(total)}</b><br><span style='font-size:11px;color:{TEXT3}'>net spending</span>",
                       showarrow=False, font=dict(size=15, color=TEXT2))
    if legend:  # category names under the donut
        height += 22 * ((len(series) + 1) // 2)
    layout(fig, height=height, legend=legend)
    fig.update_layout(hovermode="closest")
    if legend:
        fig.update_layout(legend=dict(orientation="h", y=-0.04, yanchor="top", x=0.5, xanchor="center",
                                      font=dict(size=10.5, color=TEXT2), itemwidth=30, traceorder="normal"), margin=dict(t=10, b=10))
    return fig


def spending_bars(series: pd.Series, total: float, height: int = 300, colors: dict | None = None, vertical: bool = False) -> go.Figure:
    colors = colors or cat_color
    if vertical:
        fig = go.Figure(go.Bar(x=[wrap(short(c)) for c in series.index], y=series.values,
                               marker_color=[colors.get(c, ACCENT) for c in series.index],
                               text=[f"{M(v)}<br>{pct(v / total, 0)}" for v in series.values], textposition="outside",
                               cliponaxis=False, customdata=list(series.index), hovertemplate="%{customdata}: %{y:,.0f}<extra></extra>"))
        layout(fig, height=height, legend=False)
        fig.update_yaxes(showticklabels=False, gridcolor="rgba(0,0,0,0)", range=[0, series.max() * 1.35 if len(series) else 1])
        fig.update_xaxes(tickfont=dict(size=10.5), tickangle=0)
        fig.update_layout(hovermode="closest", bargap=.28, margin=dict(t=24, b=10, l=4, r=4))
        return fig
    fig = go.Figure(go.Bar(x=series.values, y=[short(c) for c in series.index], orientation="h",
                           marker_color=[colors.get(c, ACCENT) for c in series.index],
                           text=[f"{M(v)} · {pct(v / total, 0)}" for v in series.values], textposition="outside",
                           cliponaxis=False, hovertemplate="%{y}: %{x:,.0f}<extra></extra>"))
    layout(fig, height=height, legend=False)
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", tickfont=dict(size=11))
    fig.update_xaxes(showticklabels=False, range=[0, series.max() * 1.5 if len(series) else 1])
    fig.update_layout(hovermode="closest")
    return fig


def category_picker(key: str) -> list[str]:
    """Collapsible list with one checkbox per category (largest spending first)."""
    order = list(reversed(all_cats))
    for c in order:
        st.session_state.setdefault(f"{key}_{c}", c not in extra_cats)
    n_sel = sum(bool(st.session_state[f"{key}_{c}"]) for c in order)
    with st.expander(f"Spending categories · {n_sel} of {len(order)} ticked"):
        b1, b2, _ = st.columns([1, 1, 3])
        if b1.button("Tick all", key=f"{key}_all"):
            for c in order:
                st.session_state[f"{key}_{c}"] = True
            st.rerun()
        if b2.button("Untick all", key=f"{key}_none"):
            for c in order:
                st.session_state[f"{key}_{c}"] = False
            st.rerun()
        cols = st.columns(3)
        for i, c in enumerate(order):
            cols[i % 3].checkbox(c, key=f"{key}_{c}")
        st.caption("'Large purchases' starts unticked so it doesn't hide day-to-day spending.")
    return [c for c in order if st.session_state[f"{key}_{c}"]]


def spending_by_cat(df: pd.DataFrame, col: str) -> pd.Series:
    s = -df[df.type == "Expense"].groupby("category")[col].sum()
    return s[s > 0].sort_values(ascending=False)


# ================================================================ PROJECTION (inputs)
P = meta.get("projection") or {}
n_avg = int(P.get("months_for_average", 6))
complete_months = monthly[monthly.complete == 1].month.tolist()
base_m = complete_months[-n_avg:] or complete_months
extra_cats = set(P.get("extraordinary_categories", ["Large purchases"]))
rec = T["recurring"]
fixed_cats = set(rec.category)
g_all = mov[mov.type == "Expense"]
var = g_all[~g_all.category.isin(extra_cats) & ~g_all.category.isin(fixed_cats)]
var_cat_avg = (-var[var.month.isin(base_m)].groupby("category").amount_bs.sum() / max(len(base_m), 1)).clip(lower=0)
BUD = T["budget"]


def budget_for(m: str) -> dict:
    """Day-to-day budget of a month: the general one, with that month's own changes."""
    base = {r.category: float(r.amount) for r in BUD[BUD.month.fillna("") == ""].itertuples()}
    base.update({r.category: float(r.amount) for r in BUD[BUD.month == m].itertuples()})
    return base


bud_gen = budget_for("")
no_budget_avg = var_cat_avg.drop([c for c in bud_gen if c in var_cat_avg.index])
variable_avg = float(sum(bud_gen.values()) + no_budget_avg.sum()) if bud_gen else float(var_cat_avg.sum())
sal = mov[mov.category == "Salary"].groupby("month").amount_bs.sum()
sal_b = sal[sal.index.isin(base_m) & (sal > 0)]
# typical salary: median of the base months (a year-end bonus month does not lift it)
salary_avg = float(sal_b.median() if len(sal_b) else (sal.median() if len(sal) else 0))


def active(r, m: str) -> bool:
    return not ((pd.notna(r.since) and str(r.since)[:7] > m) or (pd.notna(r.until) and str(r.until)[:7] < m))


def fixed_for(m: str) -> float:
    return float(sum(float(r.amount) for _, r in rec.iterrows() if active(r, m)))


def expected(m: str, kind: str) -> list[tuple[str, float, float]]:
    """Expected income/expenses of the month (amount 'salary' = typical salary)."""
    e = T["expected"]
    e = e[(e.type == kind) & (e.month == m) & (e.received.fillna(0).astype(int) == 0)]
    v = lambda x: salary_avg if str(x).strip().lower() == "salary" else float(x or 0)  # noqa: E731
    return [(r["name"], v(r.amount), v(r.amount_max if pd.notna(r.amount_max) else r.amount)) for _, r in e.iterrows()]


def next_month(m: str) -> str:
    y, mm = int(m[:4]), int(m[5:])
    return f"{y + (mm == 12)}-{mm % 12 + 1:02d}"


# ---------- close of the current month
now = balances_at(d_max)
FX_TXT = f"{num(now['fx'], 2)} Bs per USD (BCB official rate, latest)"
paid_this = mov[(mov.month == cur_month) & (mov.amount_bs < 0)]
pending, paid = [], []
for _, r in rec.iterrows():
    if not active(r, cur_month):
        continue
    x = paid_this[paid_this.category == r.category]
    if pd.notna(r["sub"]) and r["sub"]:
        x = x[x.subcategory.str.lower().str.contains(str(r["sub"]).lower(), regex=False)]
    (paid if len(x) else pending).append((r["name"], -x.amount_bs.sum() if len(x) else float(r.amount)))
for _, r in T["pending"][T["pending"].month == cur_month].iterrows():
    pending.append((r["name"], float(r.amount)))
pending_total = sum(v for _, v in pending)
owed = T["receivables"][~T["receivables"].collected.astype(bool)] if len(T["receivables"]) else T["receivables"]
owed_total = float(owed.amount.sum()) if len(owed) else 0.0
days_in_month = calendar.monthrange(d_max.year, d_max.month)[1]
frac_left = (days_in_month - d_max.day) / days_in_month
no_rest = set(P.get("no_spend_rest_of_month", []))
bud_cur = budget_for(cur_month)
spent_cur = -mov[(mov.month == cur_month) & (mov.type == "Expense")].groupby("category").amount_bs.sum()
bud_table = pd.DataFrame([dict(cat=c, bud=b, spent=max(float(spent_cur.get(c, 0.0)), 0.0)) for c, b in bud_cur.items()])
if len(bud_table):
    bud_table["left"] = bud_table.bud - bud_table.spent
    bud_table = bud_table.sort_values("bud", ascending=False)
bud_left = float(bud_table.left.clip(lower=0).sum()) if len(bud_table) else 0.0
others_left = var_cat_avg.drop([c for c in list(bud_cur) + list(no_rest) if c in var_cat_avg.index]) * frac_left
var_left = bud_left + float(others_left.sum())
salary_in = mov[(mov.category == "Salary") & (mov.month == cur_month)].amount_bs.sum() > 0
salary_due = 0.0 if salary_in else salary_avg
inc_exp_cur = expected(cur_month, "income")
exp_exp_cur = expected(cur_month, "expense")
close_min = (now["total_bs"] + salary_due + sum(x[1] for x in inc_exp_cur) - pending_total - var_left
             - sum(x[2] for x in exp_exp_cur) + owed_total)
close_max = close_min + sum(x[2] - x[1] for x in exp_exp_cur)
conv = (lambda v: v / now["fx"]) if currency == "USD" else (lambda v: v)  # noqa: E731

TAB_NOW, TAB_MONTH, TAB_HIST, TAB_PROJ = st.tabs(["Today's balances", "Monthly analysis", "Historical analysis", "Projections"])

with TAB_NOW:
    cat_color = cat_palette()
    mdf = mov[mov.month == cur_month]
    g_month = spending_by_cat(mdf, COL)
    main_title("Consolidated accounts as of today", f"{month_txt(cur_month)} · as of {date_txt(d_max)}")
    st.markdown('<div class="w-story">Snapshot of the financial position to date: <b>available balance and its currency mix</b>, '
                '<b>how this month\'s spending is distributed</b> and the <b>month-end projection</b>. Values update with every '
                'bank statement that is added.</div>', unsafe_allow_html=True)

    # ================================================================ 1. WHICH CURRENCY IS THE MONEY IN?
    title("Available balance by currency")
    b_m, u_m, t_m = in_currency(now)
    start = date(d_max.year, d_max.month, 1)
    s0 = balances_at(start - timedelta(days=1))
    tot0 = s0["bob_bs"] + s0["usd_usd"] * now["fx"]  # same exchange rate, to compare only what came in and went out
    dif0 = now["total_bs"] - tot0
    H1 = 360
    m1, m2 = st.columns(2)
    with m1, st.container(border=True, height=H1):
        kpis([("Total balance", M(t_m), "bolivianos + dollars"),
              ("In bolivianos", money(now["bob_bs"], "Bs"), f"{pct(b_m / t_m)} · Banco Andino"),
              ("In dollars", money(now["usd_usd"], "USD", 2), f"{pct(u_m / t_m)} · Andes Credit Union")], gold=(0,), mini=True, cols=3)
        story(f"Since the start of {month_txt(cur_month)}, the total balance <b>{'grew' if dif0 >= 0 else 'fell'} by "
              f"{M(conv(abs(dif0)))}</b> (it was {M(conv(tot0))} on the 1st).")
        items_list([("Bolivianos · Banco Andino", f"{money(now['bob_bs'], 'Bs')}  ≈ {money(now['bob_bs'] / now['fx'], 'USD')}", False),
                    ("Dollars · Andes Credit Union", f"{money(now['usd_usd'], 'USD', 2)}  ≈ {money(now['usd_usd'] * now['fx'], 'Bs')}", False),
                    ("Exchange rate applied", FX_TXT, False)])
    with m2, st.container(border=True, height=H1):
        chart(currency_donut(now, height=H1 - 40))

    # ================================================================ 2. WHERE DID THE MONEY GO THIS MONTH?
    title("This month's spending")
    if len(g_month):
        col_g = dict(zip(g_month.index, gradient(len(g_month)), strict=True))
        tot_g = g_month.sum()
        top, top_v = g_month.index[0], g_month.iloc[0]
        donut_h = 300
        H2 = donut_h + 22 * ((len(g_month) + 1) // 2) + 40
        tot_b, tot_s = (bud_table.bud.sum(), bud_table.spent.sum()) if len(bud_table) else (0, 0)
        g1, g2 = st.columns(2)
        with g1, st.container(border=True, height=H2):
            chart(spending_donut(g_month, tot_g, height=donut_h, colors=col_g))
        with g2, st.container(border=True, height=H2):
            gt = mdf[(mdf.type == "Expense") & (mdf.category == top)]
            st_ = -gt.groupby(gt.subcategory.replace("", "(no sub-category)"))[COL].sum()
            st_ = st_[st_ > 0].sort_values(ascending=False)
            kpis([("Spending this month", M(tot_g), "net of refunds")] +
                 ([(f"Top sub-category · {top}", M(st_.iloc[0]),
                    f"{st_.index[0]} · {pct(st_.iloc[0] / top_v, 0)} of the category, {pct(st_.iloc[0] / tot_g, 0)} of the month")]
                  if len(st_) else []), gold=(1,), mini=True, cols=2)
            story(f"As of <b>{date_txt(d_max)}</b>, spending this month adds up to <b>{M(tot_g)}</b>, net of refunds. "
                  f"The largest category is <b>{top}</b>, with {M(top_v)} (<b>{pct(top_v / tot_g, 0)}</b> of the total).")
            if tot_b:
                u_ = tot_s / tot_b
                bar("Day-to-day budget used", f"{M(conv(tot_s))} of {M(conv(tot_b))} · {pct(u_, 0)}", u_,
                    BAD if u_ > 1 else (WARN if u_ >= .8 else LINE_ACCENT))
            dl = days_in_month - d_max.day
            bar("Month elapsed", f"day {d_max.day} of {days_in_month} · {dl} left", d_max.day / days_in_month, TEXT3)

        gm = mdf[mdf.type == "Expense"].copy()
        gm["g"] = -gm[COL]
        gm["subcategory"] = gm.subcategory.replace("", "(no sub-category)")
        det = (gm.groupby(["category", "subcategory"]).agg(payments=("g", lambda x: int((x > 0).sum())), amount=("g", "sum"))
               .reset_index())
        det = det[(det.amount > 0.5) & det.category.isin(g_month.index)]
        det["order"] = det.category.map({c: i for i, c in enumerate(g_month.index)})
        det = det.sort_values(["order", "amount"], ascending=[True, False])
        det["pct"] = det.amount / tot_g * 100
        bar_h = max(260, 46 * len(g_month) + 40)
        d1, d2 = st.columns(2)
        with d1, st.container(border=True, height=bar_h + 80):
            card_title("Detail by sub-category", "Net spending of each category, split by sub-category")
            st.dataframe(det[["category", "subcategory", "payments", "amount", "pct"]], hide_index=True, width="stretch",
                         height=min(bar_h, 38 + 35 * len(det)),
                         column_config={"category": st.column_config.TextColumn("Category", width=130),
                                        "subcategory": st.column_config.TextColumn("Sub-category", width=185),
                                        "payments": st.column_config.NumberColumn("Payments", width=65),
                                        "amount": st.column_config.NumberColumn(currency, format="%.0f", width=60),
                                        "pct": st.column_config.ProgressColumn("% of month", format="%.0f%%", min_value=0, max_value=100,
                                                                               width=110)})
        with d2, st.container(border=True, height=bar_h + 80):
            card_title("Spending by category", "Net of refunds, largest first")
            chart(spending_bars(g_month, tot_g, height=bar_h - 20, colors=col_g))
    else:
        note("No spending recorded this month yet.")

    # ================================================================ 3. FIXED PAYMENTS AND BUDGET
    title("Fixed payments and this month's budget")
    l1, l2 = st.columns([1, 2.1])
    with l1:
        with st.container(border=True):
            card_title(f"Fixed payments still due · {M(conv(pending_total + sum(x[1] for x in exp_exp_cur)))}",
                       "Recurring payments of the month not yet debited")
            rows = [(n, M(conv(v)), False) for n, v in sorted(pending, key=lambda x: -x[1])]
            rows += [(n, f"{M(conv(mn))}–{M(conv(mx))}" if mx != mn else M(conv(mn)), False) for n, mn, mx in exp_exp_cur]
            items_list(rows or [("Nothing pending", "", False)])
        with st.container(border=True):
            card_title(f"Fixed payments made · {M(conv(sum(v for _, v in paid)))}", "Recurring payments already debited this month")
            items_list([(n, M(conv(v)), True) for n, v in paid] or [("None yet", "", False)])
            if inc_exp_cur:
                card_title("Income expected this month")
                items_list([(n, M(conv(v)), False) for n, v, _ in inc_exp_cur])
    with l2:
        tb_, ts_ = (bud_table.bud.sum(), bud_table.spent.sum()) if len(bud_table) else (0, 0)
        kpis([("Fixed payments due", M(conv(pending_total)), f"{len(pending)} payment{'s' if len(pending) != 1 else ''} to make",
               "down" if pending else ""),
              ("Day-to-day spending left", M(conv(var_left)), "budget left + others", "down" if var_left else ""),
              ("Total monthly budget", M(conv(tb_)), "planned variable spending"),
              ("Budget used", M(conv(ts_)), f"{pct(ts_ / tb_, 0)} of the budget so far" if tb_ else "no budget",
               "down" if tb_ and ts_ > tb_ else "")], gold=(3,), mini=True, cols=4)
    with l2, st.container(border=True):
        tb_, ts_ = (bud_table.bud.sum(), bud_table.spent.sum()) if len(bud_table) else (0, 0)
        card_title(f"Day-to-day budget · used {M(conv(ts_))} of {M(conv(tb_))}",
                   f"Planned amount per category, spending to date and what is left ({days_in_month - d_max.day} days to go)")
        if len(bud_table):
            vt = pd.DataFrame({
                "Category": list(bud_table.cat),
                "Budget": [conv(v) for v in bud_table.bud], "Spent": [conv(v) for v in bud_table.spent],
                "Left / over": [conv(v) for v in bud_table.left],
                "Used": [min(s / b, 1.5) * 100 if b > 0 else (100.0 if s > 0 else 0.0)
                         for b, s in zip(bud_table.bud, bud_table.spent, strict=True)],
                "Status": ["🔴 Over budget" if q < -0.5 else ("🟡 Close to the limit" if b > 0 and s / b >= .8 else "🟢 Within budget")
                           for b, s, q in zip(bud_table.bud, bud_table.spent, bud_table.left, strict=True)]})
            st.dataframe(vt, hide_index=True, width="stretch", height=38 + 35 * len(vt),
                         column_config={"Budget": st.column_config.NumberColumn(format="%.0f"),
                                        "Spent": st.column_config.NumberColumn(format="%.0f"),
                                        "Left / over": st.column_config.NumberColumn(format="%.0f"),
                                        "Used": st.column_config.ProgressColumn("% used", format="%.0f%%", min_value=0, max_value=100)})
            over = bud_table[bud_table.left < -0.5]
            if len(over):
                st.caption("Over budget in: " + ", ".join(f"{r.cat} ({M(conv(-r.left))} over)" for r in over.itertuples()))
        extra = [(c, M(conv(v)), False) for c, v in others_left.sort_values(ascending=False).items() if v >= 1]
        st.caption(("No budget assigned (estimated with the historical average): " + ", ".join(f"{c} {v}" for c, v, _ in extra) + " · "
                    if extra else "") + "The budget is set in config/budget.toml → [budget].")

    # ================================================================ 4. MONTH-END CLOSE
    title(f"Projected close of {month_txt(cur_month)}")
    kpis([("Salary still to come", M(conv(salary_due)), "usual amount" if salary_due else "already paid", "up" if salary_due else ""),
          ("Money owed to me", M(conv(owed_total)), ", ".join(owed["name"]) if len(owed) else "none", "up" if owed_total else ""),
          ("Projected month-end balance",
           M(conv(close_min)) if abs(close_max - close_min) < 1 else f"{M(conv(close_min))} – {M(conv(close_max))}",
           f"vs. balance today: {M(conv(close_min - now['total_bs']))}", cls(close_min - now["total_bs"]))], gold=(2,))


with TAB_MONTH:
    cat_color = cat_palette()
    main_title("Monthly analysis")
    st.markdown('<div class="w-story">Pick a month to see the <b>month-end balance</b>, <b>income and spending</b> and the '
                '<b>spending mix</b>. At the end you can drill into any category.</div>', unsafe_allow_html=True)
    km1, km2 = st.columns([1, 3.4], vertical_alignment="center")
    chosen = km1.selectbox("Month", [month_txt(m) for m in reversed(months)], key="month_pick", label_visibility="collapsed")
    with km2:
        sel = category_picker("cm")
    _m = months[[month_txt(x) for x in months].index(chosen)]
    ini = max(date(int(_m[:4]), int(_m[5:]), 1), d_min)
    fin = min(date(int(_m[:4]) + (_m[5:] == "12"), int(_m[5:]) % 12 + 1, 1) - timedelta(days=1), d_max)
    rng = mov[(mov.date.dt.date >= ini) & (mov.date.dt.date <= fin)].copy()
    gas = rng[(rng.type == "Expense") & rng.category.isin(sel)].copy()
    gas["g"] = -gas[COL]

    # ================================================================ 1. MONTH-END BALANCE
    s_fin, s_ini = balances_at(fin), balances_at(ini - timedelta(days=1))
    fx_txt = (f"Current month: latest official rate of the Central Bank of Bolivia, {num(s_fin['fx'], 2)} Bs per dollar"
              if _m == cur_month and d_max.day < days_in_month
              else f"Central Bank of Bolivia official rate at the end of {month_txt(_m)}: {num(s_fin['fx'], 2)} Bs per dollar")
    _, _, t_fin = in_currency(s_fin)
    _, _, t_ini = in_currency(s_ini)
    var_p = (t_fin / t_ini - 1) if t_ini else None
    inc = rng[rng.type == "Income"][COL].sum()
    g_tot_all = -rng[rng.type == "Expense"][COL].sum()
    days = (fin - ini).days + 1
    if not gas.empty:
        by_cat = gas.groupby("category").g.sum().sort_values(ascending=False)
        by_cat = by_cat[by_cat > 0]
        g_sel = by_cat.sum()
        col_m = dict(zip(by_cat.index, gradient(len(by_cat)), strict=True))
    HM = 490
    PIE_M = HM - 70 - 22 * (max(1, (len(by_cat) + 1) // 2) if not gas.empty else 1)

    title(f"Balance as of {date_txt(fin)}", f'<span style="font-size:13.5px;color:{TEXT3}">{fx_txt}</span>')
    p1, p2 = st.columns([2, 1])
    with p1, st.container(border=True, height=HM):
        kpis([("In bolivianos · Andino", money(s_fin["bob_bs"], "Bs"), f"≈ {money(s_fin['bob_bs'] / s_fin['fx'], 'USD')}"),
              ("In dollars · Andes CU", money(s_fin["usd_usd"], "USD", 2), f"≈ {money(s_fin['usd_usd'] * s_fin['fx'], 'Bs')}"),
              ("Total balance (Bs)", money(s_fin["total_bs"], "Bs"),
               f"{change_txt(var_p)} since the start of the month" if var_p is not None else "both accounts", cls(var_p)),
              ("Total balance (USD)", money(s_fin["total_usd"], "USD"), "both accounts")], gold=(2,), mini=True, cols=4)
        to_cur = (lambda v: v / s_fin["fx"]) if currency == "USD" else (lambda v: v)  # noqa: E731
        tot_ini_m = s_ini["bob_bs"] + s_ini["usd_usd"] * s_fin["fx"]
        dif_m = s_fin["total_bs"] - tot_ini_m
        story(f"Since the start of {month_txt(_m)}, the total balance <b>{'grew' if dif_m >= 0 else 'fell'} by "
              f"{M(to_cur(abs(dif_m)))}</b>: it was {M(to_cur(tot_ini_m))} on the 1st and "
              f"{'is' if fin == d_max else 'was'} {M(to_cur(s_fin['total_bs']))} on {date_txt(fin)}.")
        days_m = pd.date_range(ini - timedelta(days=1), fin).date
        ys = []
        for d_ in days_m:
            s_ = balances_at(d_)
            ys.append(to_cur(s_["bob_bs"] + s_["usd_usd"] * s_fin["fx"]))
        fig = go.Figure(go.Scatter(x=list(days_m), y=ys, mode="lines", line=dict(color=LINE_ACCENT, width=2.5, shape="hv"),
                                   fill="tozeroy", fillcolor=rgba(LINE_ACCENT, .12), hovertemplate="%{x|%b %d}: %{y:,.0f}<extra></extra>"))
        layout(fig, height=HM - 215, legend=False)
        fig.update_layout(margin=dict(t=28, b=4, l=4, r=4), hovermode="closest",
                          title=dict(text="Total balance, day by day", font=dict(size=13, color=TEXT3), x=0.01, y=0.97))
        fig.update_xaxes(tickformat="%b %d", nticks=8)
        fig.update_yaxes(range=[min(ys) * .9, max(ys) * 1.04], nticks=4)
        chart(fig)
    with p2, st.container(border=True, height=HM):
        chart(currency_donut(s_fin, height=PIE_M + 40))

    # ================================================================ 2. INCOME AND SPENDING
    title("Income and spending", f"From {date_txt(ini)} to {date_txt(fin)}: income, spending and how it is distributed.")
    month_cards = [("Income", M(inc), f"{len(rng[rng.type == 'Income'])} credits"),
                   ("Spending", M(g_tot_all), "net of refunds"),
                   ("Surplus", M(inc - g_tot_all), "income minus spending", cls(inc - g_tot_all)),
                   ("Savings rate", pct((inc - g_tot_all) / inc) if inc else "–", "surplus over income", cls(inc - g_tot_all)),
                   ("Average daily spending", M(gas.g.sum() / days), f"over {days} days")]
    if gas.empty:
        kpis(month_cards, gold=(2,))
        note("No spending for this month and the selected categories.")
    else:
        g1, g2, g3 = st.columns(3)
        with g1, st.container(border=True, height=HM):
            chart(spending_donut(by_cat, g_sel, height=PIE_M, colors=col_m))
        with g2, st.container(border=True, height=HM):
            card_title("Spending by category", "Net amount and share of the total")
            chart(spending_bars(by_cat, g_sel, height=HM - 130, colors=col_m, vertical=True))
        with g3, st.container(border=True, height=HM):
            kpis(month_cards, gold=(2,), vertical=True)
            top_c, top_cv = by_cat.index[0], by_cat.iloc[0]
            sc = gas[gas.category == top_c].groupby(gas.subcategory.replace("", "(no sub-category)")).g.sum()
            sc = sc[sc > 0].sort_values(ascending=False)
            story(f"Largest spending: <b>{top_c}</b> ({M(top_cv)}, {pct(top_cv / g_sel, 0)} of spending)"
                  + (f", mostly <b>{sc.index[0]}</b> ({M(sc.iloc[0])}, {pct(sc.iloc[0] / top_cv, 0)} of the category)." if len(sc) else "."))
    if not gas.empty:
        title("Category detail")
        with st.container(border=True):
            h1, h2 = st.columns([2.2, 1.3], vertical_alignment="center")
            h1.markdown('<p class="w-card-s">Pick a category to see its sub-categories and every transaction</p>', unsafe_allow_html=True)
            cat_det = h2.selectbox("Category", list(by_cat.index), key="cat_detail", label_visibility="collapsed")
            dc = gas[gas.category == cat_det].copy()
            dc["subcategory"] = dc.subcategory.replace("", "(no sub-category)")
            tot_c = dc.g.sum()
            sub = dc.groupby("subcategory").agg(tx=("g", "size"), amount=("g", "sum")).sort_values("amount", ascending=False).reset_index()
            sub["pct"] = sub.amount / tot_c if tot_c else 0.0
            kpis([("Net spending of the category", M(tot_c), f"{pct(tot_c / g_sel)} of the month's spending"),
                  ("Sub-categories", str(len(sub)), ", ".join(sub.subcategory.head(2)) + ("…" if len(sub) > 2 else "")),
                  ("Transactions", str(len(dc)), f"{int((dc.g < 0).sum())} refunds" if (dc.g < 0).any() else "no refunds"),
                  ("Average per purchase", M(dc[dc.g > 0].g.mean()) if (dc.g > 0).any() else "–", f"{date_txt(ini)} – {date_txt(fin)}")])
            s1, s2 = st.columns([1, 1.7])
            with s1:
                card_title("Sub-categories")
                pos = sub[sub.amount > 0]
                if len(pos) > 1:
                    fig = go.Figure(go.Pie(labels=pos.subcategory, values=pos.amount, hole=.55, sort=False, textinfo="percent",
                                           marker=dict(colors=gradient(len(pos)), line=dict(color="#151829", width=2)),
                                           hovertemplate="%{label}<br>%{value:,.0f} · %{percent}<extra></extra>"))
                    layout(fig, height=230, legend=False)
                    fig.update_layout(hovermode="closest")
                    chart(fig)
                st.dataframe(sub.assign(pct=sub.pct * 100).rename(columns={"subcategory": "Sub-category", "tx": "Transactions",
                                                                           "amount": f"Amount ({currency})", "pct": "% of category"}),
                             hide_index=True, width="stretch",
                             column_config={f"Amount ({currency})": st.column_config.NumberColumn(format="%.2f"),
                                            "% of category": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100)})
            with s2:
                card_title("Transactions in the category", "Positive = spending · negative = refund")
                det = dc.assign(dest=dc.counterparty.where(dc.counterparty != "", dc.description),
                                p=(dc.g / tot_c * 100) if tot_c else 0.0).sort_values("date", ascending=False)
                st.dataframe(det[["date", "dest", "g", "subcategory", "p"]], hide_index=True, width="stretch", height=360,
                             column_config={"date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                                            "dest": "Counterparty / detail",
                                            "g": st.column_config.NumberColumn(f"Amount ({currency})", format="%.2f"),
                                            "subcategory": "Sub-category",
                                            "p": st.column_config.NumberColumn("% of category", format="%.1f%%")})

with TAB_HIST:
    # many categories at once: clearly different tones instead of a gradient
    cat_color = {c: CATEGORICAL[i % len(CATEGORICAL)] for i, c in enumerate(reversed(all_cats))}
    PRESETS = ["All", "Last 3 months", "Last 6 months", "Custom"]

    def _preset_range(op: str) -> tuple[date, date]:
        if op.startswith("Last"):
            n = int(op.split()[1])
            y, mm_ = d_max.year, d_max.month - n + 1
            while mm_ < 1:
                y, mm_ = y - 1, mm_ + 12
            return max(date(y, mm_, 1), d_min), d_max
        return d_min, d_max

    def _on_preset():
        if st.session_state.preset != "Custom":
            st.session_state.period = _preset_range(st.session_state.preset)

    if "period" not in st.session_state:
        st.session_state.preset = "All"
        st.session_state.period = (d_min, d_max)

    main_title("Historical analysis", f"{date_txt(st.session_state.period[0])} – {date_txt(st.session_state.period[1])}")
    st.markdown('<div class="w-story">How <b>spending</b>, <b>income</b> and <b>balances</b> evolve over time. Pick a preset period or '
                'drag the timeline; categories are filtered in the drop-down.</div>', unsafe_allow_html=True)
    kh1, kh2 = st.columns([1, 3.4], vertical_alignment="center")
    kh1.selectbox("Period", PRESETS, key="preset", on_change=_on_preset, label_visibility="collapsed")
    kh2.slider("Timeline", min_value=d_min, max_value=d_max, key="period", format="MMM DD, YYYY",
               on_change=lambda: st.session_state.update(preset="Custom"), label_visibility="collapsed")
    sel = category_picker("ch")
    ini, fin = st.session_state.period
    rng = mov[(mov.date.dt.date >= ini) & (mov.date.dt.date <= fin)].copy()
    gas = rng[(rng.type == "Expense") & rng.category.isin(sel)].copy()
    gas["g"] = -gas[COL]
    inc = rng[rng.type == "Income"][COL].sum()
    g_tot_all = -rng[rng.type == "Expense"][COL].sum()
    months_r = pd.period_range(ini, fin, freq="M").strftime("%Y-%m").tolist()
    in_progress = d_max < (date(d_max.year + (d_max.month == 12), d_max.month % 12 + 1, 1) - timedelta(days=1))
    partial = in_progress and cur_month in months_r
    full = [m for m in months_r if not (partial and m == cur_month)] or months_r
    lab_m = lambda m: month_txt(m) + ("*" if partial and m == cur_month else "")  # noqa: E731
    HH = 300

    if gas.empty:
        note("No spending for this period and the selected categories.")
    else:
        by_cat = gas.groupby("category").g.sum().sort_values(ascending=False)
        by_cat = by_cat[by_cat > 0]
        pm = (gas.pivot_table(index="month", columns="category", values="g", aggfunc="sum", fill_value=0)
              .reindex(months_r, fill_value=0).clip(lower=0))
        tot_m = pm.sum(axis=1)
        avg_m = tot_m[full].mean()
        m_hi, m_lo = tot_m[full].idxmax(), tot_m[full].idxmin()
        xs_all = [lab_m(m) for m in months_r]

        # ================================================================ 1. MONTHLY SPENDING
        title("Monthly spending", "Net spending of each month, not cumulative. * current month (partial).")
        e1, e2 = st.columns([2.3, 1])
        with e1:
            with st.container(border=True):
                card_title("Total spending per month", f"The dotted line marks the monthly average ({M(avg_m)})")
                fig = go.Figure(go.Scatter(x=xs_all, y=tot_m.values, mode="lines+markers+text", line=dict(color=LINE_ACCENT, width=3),
                                           marker=dict(size=7), fill="tozeroy", fillcolor=rgba(LINE_ACCENT, .12),
                                           text=[M(v) for v in tot_m.values], textposition="top center", textfont=dict(size=10.5),
                                           cliponaxis=False, hovertemplate="%{x}: %{y:,.0f}<extra></extra>"))
                fig.add_hline(y=avg_m, line_dash="dot", line_color=TEXT2, line_width=1)
                layout(fig, height=HH, legend=False)
                fig.update_yaxes(range=[0, tot_m.max() * 1.2 if tot_m.max() else 1])
                chart(fig)
            with st.container(border=True):
                card_title("Monthly spending by category", "The 7 categories with the most spending in the period")
                fig = go.Figure()
                for c in by_cat.index[:7]:
                    fig.add_scatter(x=xs_all, y=pm[c].values, name=short(c), mode="lines+markers",
                                    line=dict(color=cat_color[c], width=2), marker=dict(size=5),
                                    hovertemplate=f"{c} · %{{x}}: %{{y:,.0f}}<extra></extra>")
                layout(fig, height=HH)
                fig.update_layout(legend=dict(font=dict(size=10.5)))
                chart(fig)
        with e2:
            kpis([("Income in the period", M(inc), f"{len(rng[rng.type == 'Income'])} credits"),
                  ("Spending in the period", M(g_tot_all), "net of refunds"),
                  ("Surplus in the period", M(inc - g_tot_all), "income minus spending", cls(inc - g_tot_all)),
                  ("Savings rate", pct((inc - g_tot_all) / inc) if inc else "–", "surplus over income", cls(inc - g_tot_all)),
                  ("Average monthly spending", M(avg_m), f"{len(full)} full month{'s' if len(full) != 1 else ''}"),
                  ("Highest-spending month", M(tot_m[m_hi]), month_txt(m_hi), "down"),
                  ("Lowest-spending month", M(tot_m[m_lo]), month_txt(m_lo), "up")], gold=(2,), vertical=True)

        # ================================================================ 2. SPENDING MIX
        title("Spending mix by category")
        c1, c2 = st.columns([2.3, 1])
        with c1, st.container(border=True):
            h1, h2 = st.columns([3, 1.4], vertical_alignment="center")
            h1.markdown('<p class="w-card-t">Spending by category, month by month</p><p class="w-card-s">Area: amount per category · '
                        'Area %: share of the total · Heat map: lighter tones, more spending</p>', unsafe_allow_html=True)
            mode = h2.segmented_control("View", ["Area", "Area %", "Heat map"], default="Area", key="mix_mode",
                                        label_visibility="collapsed") or "Area"
            pa = pm.loc[full] if len(full) > 1 else pm  # the partial current month would make the area drop to almost zero
            order = [c for c in by_cat.index if c in pa and pa[c].sum() > 0]
            xs = [month_txt(m) for m in pa.index]
            if mode == "Heat map":
                z = pa[order].T
                fig = go.Figure(go.Heatmap(z=z.values, x=xs, y=[short(c) for c in order],
                                           colorscale=[[0, "#151829"]] + [[.15 + .85 * p, c] for p, c in plotly_scale()][1:],
                                           text=[[M(v) if v else "" for v in row] for row in z.values], texttemplate="%{text}",
                                           textfont=dict(size=10), hovertemplate="%{y} · %{x}: %{z:,.0f}<extra></extra>",
                                           colorbar=dict(thickness=10, tickfont=dict(color=TEXT3))))
                layout(fig, height=max(420, 30 * len(order) + 80), legend=False)
                fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
                fig.update_layout(hovermode="closest")
            else:
                fig = go.Figure()
                for c in reversed(order):
                    fig.add_scatter(x=xs, y=pa[c], name=short(c), mode="lines", stackgroup="g",
                                    line=dict(width=.6, color=cat_color[c]), fillcolor=rgba(cat_color[c], .75),
                                    groupnorm="percent" if mode == "Area %" else None,
                                    hovertemplate=f"{c}: %{{y:,.0f}}{'%' if mode == 'Area %' else ''}<extra></extra>")
                layout(fig, height=460)
                fig.update_layout(legend=dict(font=dict(size=10.5), traceorder="reversed"))
                if mode == "Area %":
                    fig.update_yaxes(ticksuffix="%", range=[0, 100])
            chart(fig)
            if partial and len(full) > 1:
                st.caption(f"Without {month_txt(cur_month)}: the month is still in progress.")
        with c2:
            avg_cat = pa[order].mean().sort_values(ascending=False)
            top3 = avg_cat.head(3)
            avg_tot = avg_cat.sum() or 1
            story(f"Largest spending in the period, <b>as a monthly average</b> ({month_txt(pa.index[0])} – {month_txt(pa.index[-1])}):")
            kpis([(f"#{k + 1} · {short(c)}", M(v), f"per month · {pct(v / avg_tot, 0)} of monthly spending")
                  for k, (c, v) in enumerate(top3.items())], gold=(0,), vertical=True)
            if len(top3):
                story(f"Over the period, <b>{top3.index[0]}</b> was the largest category, averaging <b>{M(top3.iloc[0])}</b> a month"
                      + (f"; followed by <b>{short(top3.index[1])}</b>" if len(top3) > 1 else "")
                      + (f" and <b>{short(top3.index[2])}</b>." if len(top3) > 2 else "."))

    # ================================================================ 3. MONTHLY SURPLUS OR DEFICIT
    mm = monthly[(monthly.month >= ini.strftime("%Y-%m")) & (monthly.month <= fin.strftime("%Y-%m"))].copy()
    k = 1 / mm.fx if currency == "USD" else 1
    mm["inc"], mm["spend"], mm["bob"] = mm.income_bs * k, mm.spending_bs * k, mm.bob_bs * k
    mm["net"] = mm.inc - mm.spend
    mm["pct"] = (mm.net / mm.inc).where(mm.inc > 0)
    mm["worth"] = mm.net_worth_usd if currency == "USD" else mm.net_worth_bs
    mm["usd_acc"] = mm.usd_usd if currency == "USD" else mm.usd_bs
    lab = [month_txt(m) + ("*" if not c else "") for m, c in zip(mm.month, mm.complete, strict=True)]
    many_years = mm.month.str[:4].nunique() > 1
    lab_c = [month_txt(m)[:3] + (f"-{m[2:4]}" if many_years else "") + ("*" if not c else "")
             for m, c in zip(mm.month, mm.complete, strict=True)]
    mc = mm[mm.complete == 1] if (mm.complete == 1).any() else mm
    title("Monthly surplus or deficit", "Income minus spending each month (includes large purchases). * current month.")
    x1, x2 = st.columns([2.3, 1])
    with x1, st.container(border=True):
        a1, a2 = st.columns(2)
        with a1:
            card_title("Surplus / deficit", "Violet: surplus · pink: deficit")
            fig = go.Figure(go.Bar(x=lab_c, y=mm.net, marker_color=[GOOD if v >= 0 else BAD for v in mm.net],
                                   text=[num(v / 1000, 1) + "k" if abs(v) >= 1000 else num(v) for v in mm.net], textposition="outside",
                                   cliponaxis=False, textfont=dict(size=10.5), hovertemplate="%{x}: %{y:,.0f}<extra></extra>"))
            layout(fig, height=340, legend=False)
            fig.add_hline(y=0, line_color=TEXT3, line_width=1)
            chart(fig)
        with a2:
            card_title("Savings rate", "Surplus as % of the month's income")
            fig = go.Figure(go.Bar(x=lab_c, y=mm.pct * 100, marker_color=[LINE_ACCENT if (v or 0) >= 0 else BAD for v in mm.pct],
                                   text=[pct(v, 0) if pd.notna(v) else "no income" for v in mm.pct], textposition="outside",
                                   cliponaxis=False, textfont=dict(size=10.5), hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
            if mc.inc.sum() > 0:
                p_ = mc.net.sum() / mc.inc.sum() * 100
                fig.add_hline(y=p_, line_dash="dot", line_color=TEXT2, annotation_text=f"average {p_:.0f}%",
                              annotation_font_color=TEXT2, annotation_position="top left")
            layout(fig, height=340, legend=False)
            fig.update_yaxes(ticksuffix="%")
            fig.add_hline(y=0, line_color=TEXT3, line_width=1)
            chart(fig)
    with x2:
        if len(mc):
            hi, lo = mc.loc[mc.net.idxmax()], mc.loc[mc.net.idxmin()]
            cp_ = mc[mc.pct.notna()]
            its = [("Largest surplus", M(hi.net), month_txt(hi.month), "up"),
                   ("Largest deficit" if lo.net < 0 else "Smallest surplus", M(lo.net), month_txt(lo.month), "down" if lo.net < 0 else "")]
            if len(cp_):
                ph, pl = cp_.loc[cp_.pct.idxmax()], cp_.loc[cp_.pct.idxmin()]
                its += [("Best savings rate", pct(ph.pct, 0), month_txt(ph.month), "up"),
                        ("Lowest savings rate", pct(pl.pct, 0), month_txt(pl.month), "down" if pl.pct < 0 else "")]
            if mc.inc.sum() > 0:
                its.append(("Average savings rate", pct(mc.net.sum() / mc.inc.sum(), 0), "full months of the period"))
            kpis(its, gold=(len(its) - 1,), vertical=True)

    # ================================================================ 4. INCOME VS SPENDING
    title("Income vs. spending")
    i1, i2 = st.columns([2.3, 1])
    with i1, st.container(border=True):
        card_title("Income, spending and balance per month",
                   "Violet: income · pink: spending · light line: bolivianos account at month-end · dotted: total balance")
        fig = go.Figure()
        fig.add_bar(x=lab, y=mm.inc, name="Income", marker_color=GOOD)
        fig.add_bar(x=lab, y=mm.spend, name="Spending", marker_color=BAD)
        fig.add_scatter(x=lab, y=mm.bob, name="Bolivianos account at month-end", mode="lines+markers", line=dict(color="#f5d0fe", width=2.5))
        fig.add_scatter(x=lab, y=mm.worth, name="Total balance", mode="lines", line=dict(color=TEXT2, width=1.5, dash="dot"))
        layout(fig, height=400)
        fig.update_layout(barmode="group")
        chart(fig)
    with i2, st.container(border=True):
        ti, tg = mm.inc.sum(), mm.spend.sum()
        dif_ig = ti - tg
        story(f"Between <b>{month_txt(mm.month.iloc[0])}</b> and <b>{month_txt(mm.month.iloc[-1])}</b>, <b>{M(ti)}</b> came in and "
              f"<b>{M(tg)}</b> was spent. "
              + (f"Income exceeded spending by <b>{M(dif_ig)}</b>, <b>{pct(dif_ig / ti, 0)}</b> of income." if dif_ig >= 0 and ti else
                 f"Spending exceeded income by <b>{M(-dif_ig)}</b>" + (f" ({pct(-dif_ig / ti, 0)} of income)." if ti else ".")))
        defi = mm[mm.net < 0]
        if len(defi):
            story("Months in which spending exceeded income:")
            items_list([(month_txt(r.month) + ("*" if not r.complete else ""), f"deficit of {M(-r.net)}", False) for r in defi.itertuples()])
        else:
            story("Income covered spending in every month of the period.")

    # ================================================================ 5. MONTH-END BALANCE
    title("Balance at each month-end", "Bolivianos (Banco Andino) and dollars (Andes CU) at each month-end exchange rate. * current month.")
    v1, v2 = st.columns([1, 2.3])
    with v1:
        hi_p, lo_p = mm.loc[mm.worth.idxmax()], mm.loc[mm.worth.idxmin()]
        last, first = mm.iloc[-1], mm.iloc[0]
        var_w = last.worth - first.worth
        kpis([("Highest balance", M(hi_p.worth), month_txt(hi_p.month), "up"),
              ("Lowest balance", M(lo_p.worth), month_txt(lo_p.month), "down"),
              ("Latest balance", M(last.worth), month_txt(last.month) + ("*" if not last.complete else "")),
              ("Change over the period", M(var_w), f"{change_txt(var_w / first.worth) if first.worth else '–'} since {month_txt(first.month)}",
               cls(var_w))], gold=(3,), vertical=True)
    with v2, st.container(border=True):
        card_title("Total balance at each month-end", "Bolivianos (Banco Andino) + dollars (Andes Credit Union)")
        fig = go.Figure()
        fig.add_bar(x=lab, y=mm.bob, name="Bolivianos · Banco Andino", marker_color=CURRENCY[0])
        fig.add_bar(x=lab, y=mm.usd_acc, name="Dollars · Andes CU", marker_color=CURRENCY[1],
                    text=[M(v) for v in mm.worth], textposition="outside", cliponaxis=False, textfont=dict(size=10))
        layout(fig, height=380)
        fig.update_layout(barmode="stack")
        chart(fig)

    # ================================================================ 6. TRANSACTIONS
    title("Transactions in the period", "Every credit and debit of the period with its category. Search by name or download the "
          "table as CSV (opens in Excel).")
    with st.container(border=True):
        b1, b2 = st.columns([2, 1])
        q = b1.text_input("Search", placeholder="counterparty, description, category…", label_visibility="collapsed")
        kinds = b2.multiselect("Type", ["Expense", "Income", "Non-operating", "Excluded"], default=["Expense", "Income"],
                               label_visibility="collapsed")
        t = rng[rng.type.isin(kinds)].copy()
        if q:
            txt = (t.counterparty + " " + t.category + " " + t.subcategory + " " + t.description.fillna("")).str.lower()
            t = t[txt.str.contains(q.lower(), regex=False)]
        view = t[["date", "description", "counterparty", COL, "balance_bs", "type", "category", "subcategory", "classified_by", "note"]]
        st.dataframe(view.sort_values("date", ascending=False), hide_index=True, width="stretch", height=420,
                     column_config={"date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
                                    COL: st.column_config.NumberColumn(f"Amount ({currency})", format="%.2f"),
                                    "balance_bs": st.column_config.NumberColumn("Balance Andino (Bs)", format="%.2f"),
                                    "description": "Bank description", "counterparty": "Counterparty", "type": "Type",
                                    "category": "Category", "subcategory": "Sub-category", "classified_by": "Classified by",
                                    "note": "Note"})
        st.download_button("Download CSV", view.to_csv(index=False).encode("utf-8-sig"), "transactions.csv", "text/csv")
        if len(usd):
            with st.expander("Andes Credit Union transactions (USD)"):
                st.dataframe(usd.sort_values("date", ascending=False), hide_index=True, width="stretch",
                             column_config={"date": st.column_config.DateColumn("Date", format="MMM DD, YYYY")})


with TAB_PROJ:
    # ================================================================ PROJECTIONS
    fixed_next = fixed_for(next_month(cur_month))
    typical_savings = salary_avg - fixed_next - variable_avg
    main_title("Projections", f"{month_txt(cur_month)} – Dec {d_max.year}")
    st.markdown(f'<div class="w-story">Estimate of the <b>future total balance</b> assuming the typical salary ({month_txt(base_m[0])} to '
                f'{month_txt(base_m[-1])}) and spending in line with the <b>monthly budget</b>. It leaves out extraordinary spending '
                f'(e.g. large purchases) but includes income and expenses already expected, such as the year-end bonus and '
                f'Christmas gifts.</div>', unsafe_allow_html=True)

    rows_p, bal_mn, bal_mx = [], close_min, close_max
    rows_p.append(dict(Month=month_txt(cur_month) + " (in progress)", Income=salary_due + sum(x[1] for x in inc_exp_cur) + owed_total,
                       Spending=pending_total + var_left + sum(x[1] for x in exp_exp_cur),
                       Detail=("salary still to come + " if salary_due else "") + ("money owed to me; " if owed_total else "") +
                       "fixed payments due + day-to-day budget left", mn=bal_mn, mx=bal_mx))
    m = next_month(cur_month)
    while m <= f"{d_max.year}-12":
        ie, ge = expected(m, "income"), expected(m, "expense")
        inc_m = salary_avg + sum(x[1] for x in ie)
        gmn = fixed_for(m) + variable_avg + sum(x[1] for x in ge)
        gmx = fixed_for(m) + variable_avg + sum(x[2] for x in ge)
        bal_mx, bal_mn = bal_mx + inc_m - gmn, bal_mn + inc_m - gmx
        det = ["salary"] + [f"{n.lower()} {M(conv(v))}" for n, v, _ in ie if v] + \
              [f"{n.lower()} {M(conv(a))}–{M(conv(b))}" if b != a else f"{n.lower()} {M(conv(a))}" for n, a, b in ge]
        rows_p.append(dict(Month=month_txt(m), Income=inc_m, Spending=(gmn + gmx) / 2,
                           Detail=" + ".join(det[:1]) + (" · " + ", ".join(det[1:]) if det[1:] else ""), mn=bal_mn, mx=bal_mx))
        m = next_month(m)
    year_end_mn, year_end_mx = rows_p[-1]["mn"], rows_p[-1]["mx"]

    title("Projected balance")
    c1, c2, c3 = st.columns([1, 2.6, 1])
    with c1:
        kpis([("Typical monthly income", M(conv(salary_avg)), f"typical salary of {len(sal_b)} months"),
              ("Fixed monthly payments", M(conv(fixed_next)), "rent, gym, subscriptions, phone…"),
              ("Variable monthly spending", M(conv(variable_avg)), "budget + average without budget"),
              ("Estimated monthly savings", M(conv(typical_savings)),
               (pct(typical_savings / salary_avg) + " of salary") if salary_avg else "", cls(typical_savings))], gold=(3,), cols=1)
    with c2, st.container(border=True):
        card_title("Total balance: actual and projected", "Solid line: actual balance at each month-end · shaded area: projected range")
        real = monthly[monthly.complete == 1]
        yr = real.net_worth_usd if currency == "USD" else real.net_worth_bs
        xp = [month_txt(complete_months[-1])] + [f["Month"].replace(" (in progress)", "") for f in rows_p]
        ypn = [float(yr.iloc[-1])] + [conv(f["mn"]) for f in rows_p]
        ypx = [float(yr.iloc[-1])] + [conv(f["mx"]) for f in rows_p]
        fig = go.Figure()
        fig.add_scatter(x=[month_txt(x) for x in real.month], y=yr, name="Actual", mode="lines+markers", line=dict(color=LINE_ACCENT, width=3))
        fig.add_scatter(x=xp, y=ypx, name="Projection (high)", mode="lines", line=dict(color=TEXT2, width=1, dash="dot"))
        fig.add_scatter(x=xp, y=ypn, name="Projection (low)", mode="lines+markers+text", line=dict(color=TEXT2, width=1.5, dash="dash"),
                        fill="tonexty", fillcolor=rgba(LINE_ACCENT, .18), text=[""] + [M(v) for v in ypn[1:]],
                        textposition="top left", textfont=dict(size=10.5, color=TEXT2), cliponaxis=False)
        layout(fig, height=440)
        chart(fig)
    with c3:
        kpis([("Balance today", M(conv(now["total_bs"])), f"as of {date_txt(d_max)}"),
              (f"Close of {month_txt(cur_month)}", M(conv(close_min)), "projected" if abs(close_max - close_min) < 1
               else f"up to {M(conv(close_max))}"),
              (f"End of {d_max.year}", M(conv(year_end_mn)), f"up to {M(conv(year_end_mx))} depending on Christmas spending"
               if abs(year_end_mx - year_end_mn) >= 1 else "projected", cls(year_end_mn - now["total_bs"])),
              ("Growth to year-end", M(conv(year_end_mn - now["total_bs"])),
               change_txt((year_end_mn - now["total_bs"]) / now["total_bs"]) + " vs. balance today" if now["total_bs"] else "",
               cls(year_end_mn - now["total_bs"]))], gold=(2,), cols=1)

    with st.container(border=True):
        card_title("Projection by month", "Expected income and spending each month, and the estimated month-end balance")
        tbl = pd.DataFrame([{"Month": f["Month"], f"Income ({currency})": conv(f["Income"]), f"Spending ({currency})": conv(f["Spending"]),
                             f"Month-end balance ({currency})": (f"{num(conv(f['mn']))} – {num(conv(f['mx']))}" if abs(f["mx"] - f["mn"]) >= 1
                                                                 else num(conv(f["mn"]))), "Assumptions": f["Detail"]} for f in rows_p])
        st.dataframe(tbl, hide_index=True, width="stretch", height=38 + 35 * len(tbl),
                     column_config={f"Income ({currency})": st.column_config.NumberColumn(format="%.0f"),
                                    f"Spending ({currency})": st.column_config.NumberColumn(format="%.0f")})

footer(meta.get("refreshed_at", ""))
