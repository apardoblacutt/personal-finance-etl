"""Data access: reads data/finance.sqlite (built by the ETL; built on first run if missing) into the tables the
dashboard uses."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from finance.etl import DB, SCHEMA, run

BOB, USD = "Banco Andino Bs", "Andes Credit Union USD"
TYPES = {"expense": "Expense", "income": "Income", "non_operating": "Non-operating", "excluded": "Excluded"}


def _schema(path: Path) -> int:
    try:
        with sqlite3.connect(path) as con:
            row = con.execute("SELECT value FROM meta WHERE key = 'schema'").fetchone()
        return int(json.loads(row[0])) if row else 0
    except sqlite3.Error:
        return 0


def db_path() -> Path:
    """The database, (re)built by the ETL when it is missing or was built by an older version of the code."""
    if not DB.exists() or _schema(DB) != SCHEMA:
        run(log=lambda *_: None)
    return DB


@st.cache_data(show_spinner="Loading the synthetic statements…")
def load(path: str, _mtime: float) -> dict:
    with sqlite3.connect(path) as con:
        t = {n: pd.read_sql(f"SELECT * FROM {n}", con)
             for n in ("transactions", "fx_rates", "recurring", "pending", "receivables", "budget", "expected", "files")}
        meta = {k: json.loads(v) for k, v in con.execute("SELECT key, value FROM meta")}
    tx = t.pop("transactions")
    tx["date"] = pd.to_datetime(tx.date)
    tx["type"] = tx.type.map(TYPES).fillna("Expense")
    tx["subcategory"] = tx.subcategory.fillna("")
    # main account (bolivianos): every income and expense; the USD account only contributes its balance
    mov = tx[tx.account == BOB].sort_values(["date", "ref"]).reset_index(drop=True)
    mov["balance_bs"] = mov.balance
    usd = tx[tx.account == USD].sort_values(["date", "ref"])[["date", "account", "description", "amount", "balance"]]
    usd = usd.rename(columns={"amount": "amount_usd", "balance": "balance_usd"}).reset_index(drop=True)

    fx = t.pop("fx_rates").rename(columns={"month": "period"})
    fx["month"] = fx.period.str[:4] + "-" + fx.period.str[4:]
    fx = fx[["month", "fx_close"]].rename(columns={"fx_close": "fx"}).assign(source="BCB")

    # monthly table from the same transactions the dashboard shows
    months = pd.period_range(mov.month.min(), mov.month.max(), freq="M").astype(str)
    last_day = mov.date.max()
    fxm = dict(zip(fx.month, fx.fx, strict=True))
    rows = []
    for m in months:
        g = mov[mov.month == m]
        end = pd.Period(m).end_time.normalize()
        b = mov[mov.date <= end].balance_bs
        u = usd[usd.date <= end].balance_usd
        r = fxm.get(m, list(fxm.values())[-1])
        bob_bs, usd_usd = float(b.iloc[-1]) if len(b) else 0.0, float(u.iloc[-1]) if len(u) else 0.0
        rows.append(dict(month=m, complete=int(end <= last_day), fx=r,
                         income_bs=float(g[g.type == "Income"].amount_bs.sum()),
                         spending_bs=float(-g[g.type == "Expense"].amount_bs.sum()),
                         bob_bs=bob_bs, usd_usd=usd_usd, usd_bs=usd_usd * r,
                         net_worth_bs=bob_bs + usd_usd * r, net_worth_usd=bob_bs / r + usd_usd))
    t.update(mov=mov, usd=usd, fx=fx, monthly=pd.DataFrame(rows), meta=meta)
    return t


def data() -> dict:
    p = db_path()
    return load(str(p), p.stat().st_mtime)
