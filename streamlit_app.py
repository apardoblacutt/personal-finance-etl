"""Budget dashboard on top of data/finance.sqlite. Run: streamlit run streamlit_app.py"""
from __future__ import annotations

import json
import sqlite3
import tomllib
from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from finance.etl import CONFIG, DB, run
from finance.forecast import month_end_forecast

st.set_page_config(page_title="Personal Finance ETL · demo", page_icon="💳", layout="wide")
PALETTE = px.colors.qualitative.Safe
LAYOUT = dict(margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.2), hovermode="x unified")


@st.cache_data(show_spinner="Running the ETL on the synthetic statements…")
def load(_mtime: float | None):
    if not DB.exists():
        run(log=lambda *_: None)
    with sqlite3.connect(DB) as con:
        tx = pd.read_sql("SELECT * FROM transactions", con)
        monthly = pd.read_sql("SELECT * FROM monthly", con)
        files = pd.read_sql("SELECT * FROM files", con)
        meta = {k: json.loads(v) for k, v in con.execute("SELECT key, value FROM meta")}
    return tx, monthly, files, meta


def bs(v: float) -> str:
    return f"Bs {v:,.0f}"


tx, monthly, files, meta = load(DB.stat().st_mtime if DB.exists() else None)
budget = tomllib.loads((CONFIG / "budget.toml").read_text(encoding="utf-8"))
today = date.fromisoformat(meta["last_date"])
this_month = today.strftime("%Y-%m")
spend = tx[tx.type == "expense"].assign(spent=lambda d: -d.amount_bs)

st.title("Personal Finance ETL")
st.caption("Bank statements (PDF/CSV) → rules-based classifier → SQLite → this dashboard. "
           "[Code on GitHub](https://github.com/apardoblacutt/personal-finance-etl)")
st.info("**All data is synthetic.** The statements come from *Banco Andino* and *Andes Credit Union*, two fictional institutions; "
        "no real person's transactions are shown.", icon="🧪")

# ------------------------------------------------------------------ this month
st.header(f"This month · {today:%B %Y} (to {today:%d %b})")
fc = month_end_forecast(tx, budget, today)
spent_now = spend[spend.month == this_month].spent.sum()
prev = sorted(m for m in tx.month.unique() if m < this_month)[-3:]
same_point = spend[spend.month.isin(prev) & (spend.date.str[8:10].astype(int) <= today.day)].spent.sum() / max(len(prev), 1)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Cash today (Bs account)", bs(fc.cash_today))
c2.metric("Spent so far this month", bs(spent_now), f"{spent_now - same_point:+,.0f} vs. same point, last 3 months", delta_color="inverse")
c3.metric("Projected month-end cash", bs(fc.projected_close), f"{fc.projected_close - fc.cash_today:+,.0f} vs. today")
c4.metric("Typical savings per month", bs(fc.savings_per_month), "income − spending, last 3 months", delta_color="off")

left, right = st.columns([1.4, 1])
with left:
    st.subheader("Month-end forecast")
    steps = [("Cash today", fc.cash_today, "absolute"), ("Fixed bills still due", -fc.fixed_due, "relative"),
             ("Expected variable spending", -fc.variable_expected, "relative"), ("One-off expenses", -fc.one_offs, "relative"),
             ("Salary to come", fc.salary_due, "relative"), ("Money owed to me", fc.receivables, "relative"), ("Projected close", 0, "total")]
    fig = go.Figure(go.Waterfall(x=[s[0] for s in steps], y=[s[1] for s in steps], measure=[s[2] for s in steps],
                                 increasing={"marker": {"color": "#1a9e77"}}, decreasing={"marker": {"color": "#d95f02"}},
                                 totals={"marker": {"color": "#4b6fa5"}}, texttemplate="%{y:,.0f}", textposition="outside"))
    fig.update_layout(**LAYOUT, height=380, showlegend=False)
    st.plotly_chart(fig, width="stretch")
    st.caption(f"Expected variable spending = Bs {fc.daily_variable:,.0f} per day (average of the last 3 full months) × days left.")
with right:
    st.subheader("Fixed bills")
    bills = pd.DataFrame([{"Bill": x["name"], "Budget": x["amount"], "Status": "Due"} for x in fc.due_items] +
                         [{"Bill": x["name"], "Budget": x["amount"], "Status": f"Paid (Bs {x['paid']:,.0f})"} for x in fc.paid_items])
    st.dataframe(bills, hide_index=True, width="stretch")
    by_cat = spend[spend.month == this_month].groupby("category").spent.sum().sort_values(ascending=False)
    st.subheader("Where the money went this month")
    fig = px.bar(by_cat.head(8)[::-1], orientation="h", color_discrete_sequence=[PALETTE[0]])
    fig.update_layout(**LAYOUT, height=280, showlegend=False, xaxis_title="Bs", yaxis_title=None)
    st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ period analysis
st.header("Trends")
months = sorted(tx.month.unique())
a, b = st.select_slider("Period", options=months, value=(months[max(0, len(months) - 13)], months[-2]))
cats = sorted(spend.category.unique())
chosen = st.multiselect("Categories", cats, default=cats)
per = spend[spend.month.between(a, b) & spend.category.isin(chosen)]
mon = monthly[monthly.month.between(a, b)]

k1, k2, k3, k4 = st.columns(4)
k1.metric("Income", bs(mon.income_bs.sum()))
k2.metric("Spending", bs(mon.spending_bs.sum()))
k3.metric("Saved", bs(mon.net_bs.sum()), f"{mon.net_bs.sum() / max(mon.income_bs.sum(), 1):.0%} savings rate", delta_color="off")
k4.metric("Net worth at end", bs(mon.net_worth_bs.iloc[-1]), f"USD {mon.net_worth_usd.iloc[-1]:,.0f}", delta_color="off")

c1, c2 = st.columns(2)
with c1:
    st.subheader("Spending by category")
    tot = per.groupby("category").spent.sum().sort_values(ascending=False)
    tot = pd.concat([tot.head(8), pd.Series({"Everything else": tot.iloc[8:].sum()})]) if len(tot) > 9 else tot
    fig = px.pie(values=tot.values, names=tot.index, hole=.55, color_discrete_sequence=PALETTE)
    fig.update_layout(**LAYOUT, height=400)
    st.plotly_chart(fig, width="stretch")
with c2:
    st.subheader("Monthly spending by category")
    pm = per.groupby(["month", "category"], as_index=False).spent.sum()
    fig = px.bar(pm, x="month", y="spent", color="category", color_discrete_sequence=PALETTE)
    fig.update_layout(**LAYOUT, height=400, yaxis_title="Bs", xaxis_title=None)
    st.plotly_chart(fig, width="stretch")

c1, c2 = st.columns(2)
with c1:
    st.subheader("Income vs. spending")
    fig = go.Figure([go.Bar(x=mon.month, y=mon.income_bs, name="Income", marker_color="#1a9e77"),
                     go.Bar(x=mon.month, y=mon.spending_bs, name="Spending", marker_color="#d95f02"),
                     go.Scatter(x=mon.month, y=mon.net_bs, name="Saved", mode="lines+markers", line=dict(color="#4b6fa5"))])
    fig.update_layout(**LAYOUT, height=360, barmode="group")
    st.plotly_chart(fig, width="stretch")
with c2:
    st.subheader("Net worth in two currencies")
    fig = go.Figure([go.Scatter(x=mon.month, y=mon.net_worth_bs, name="Bs", line=dict(color="#4b6fa5", width=3)),
                     go.Scatter(x=mon.month, y=mon.net_worth_usd, name="USD (right axis)", yaxis="y2", line=dict(color="#e7a33e", dash="dot"))])
    fig.update_layout(**LAYOUT, height=360, yaxis2=dict(overlaying="y", side="right", showgrid=False))
    st.plotly_chart(fig, width="stretch")
    st.caption("USD values use the central bank's month-end rate: the mid-2026 exchange-rate reset shows up as a drop in dollars.")

# ------------------------------------------------------------------ data quality and transactions
st.header("Data quality")
q1, q2, q3, q4 = st.columns(4)
q1.metric("Files read", meta["files"])
q2.metric("Duplicates dropped", f"{meta['duplicates_dropped']:,}", "overlapping downloads", delta_color="off")
q3.metric("Classified automatically", f"{meta['share_auto_classified']:.1%}")
q4.metric("To review", meta["to_review"], "pending detail or large 'Other'", delta_color="off")
with st.expander("Files and lineage"):
    st.dataframe(files, hide_index=True, width="stretch")

st.header("Transactions")
q = st.text_input("Search counterparty, description or category", "")
view = tx[tx.month.between(a, b)]
if q:
    view = view[view[["counterparty", "description", "category"]].apply(lambda c: c.str.contains(q, case=False, na=False)).any(axis=1)]
cols = ["date", "account", "amount", "currency", "counterparty", "description", "category", "classified_by", "source_file"]
st.dataframe(view[cols].sort_values("date", ascending=False), hide_index=True, width="stretch", height=380)
st.download_button("Download CSV", view[cols].to_csv(index=False).encode(), "transactions.csv", "text/csv")
st.caption("Personal project — demo version with synthetic data. Built by Adrian Pardo.")
