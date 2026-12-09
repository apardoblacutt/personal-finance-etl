"""The ETL: statements/ -> parse -> deduplicate -> classify -> convert currency -> SQLite (data/finance.sqlite)."""
from __future__ import annotations

import json
import sqlite3
import tomllib
from datetime import datetime
from pathlib import Path

import pandas as pd

from .classifier import Classifier
from .dedupe import dedupe
from .parsers import parser_for

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 2  # bump when the database layout changes; the app rebuilds an older database
MANUAL = ["no rule", "e-statement (no counterparty)"]  # rows still waiting for a rule or for detail
STATEMENTS, CONFIG, DB = ROOT / "statements", ROOT / "config", ROOT / "data" / "finance.sqlite"


def extract(folder: Path = STATEMENTS, log=print) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, files = [], []
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and not p.name.startswith(".")):
        parser = parser_for(path)
        if parser is None:
            log(f"  skipped (unknown format): {path.name}")
            continue
        got = parser.read(path)
        rows += got
        files.append({"file": path.name, "parser": parser.__name__.rsplit(".", 1)[-1], "rows": len(got),
                      "first_date": min(r["date"] for r in got), "last_date": max(r["date"] for r in got)})
    if not rows:
        raise SystemExit(f"No statements found in {folder}. Run `python -m finance demo` to generate synthetic ones.")
    return pd.DataFrame(rows), pd.DataFrame(files)


def add_fx(df: pd.DataFrame, fx: pd.DataFrame) -> pd.DataFrame:
    """Amounts in both currencies at the central bank's month-end rate."""
    rate = dict(zip(fx.period.astype(str), fx.fx_close, strict=True))
    df = df.assign(month=df.date.str[:7])
    fxm = df.date.str[:4] + df.date.str[5:7]
    df["fx_close"] = fxm.map(rate)
    df["amount_bs"] = (df.amount * df.fx_close.where(df.currency == "USD", 1)).round(2)
    df["amount_usd"] = (df.amount_bs / df.fx_close).round(2)
    return df


def monthly_tables(tx: pd.DataFrame, fx: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    months = pd.period_range(tx.month.min(), tx.month.max(), freq="M").astype(str)
    inc = tx[tx.type == "income"].groupby("month").amount_bs.sum()
    exp = -tx[tx.type == "expense"].groupby("month").amount_bs.sum()
    last = tx.sort_values(["date", "ref"]).groupby(["account", "month"]).balance.last().unstack(0).reindex(months).ffill()
    last_day = pd.Timestamp(tx.date.max())
    rate = dict(zip(fx.period.astype(str).str[:4] + "-" + fx.period.astype(str).str[4:], fx.fx_close, strict=True))
    m = pd.DataFrame({"month": months})
    m["income_bs"] = m.month.map(inc).fillna(0).round(2)
    m["spending_bs"] = m.month.map(exp).fillna(0).round(2)
    m["net_bs"] = (m.income_bs - m.spending_bs).round(2)
    m["savings_rate"] = (m.net_bs / m.income_bs.where(m.income_bs > 0)).round(4)
    m["balance_bob_account"] = m.month.map(last.get("Banco Andino Bs", pd.Series(dtype=float))).round(2)
    m["balance_usd_account"] = m.month.map(last.get("Andes Credit Union USD", pd.Series(dtype=float))).fillna(0).round(2)
    m["fx_close"] = m.month.map(rate)
    m["net_worth_bs"] = (m.balance_bob_account + m.balance_usd_account * m.fx_close).round(2)
    m["net_worth_usd"] = (m.net_worth_bs / m.fx_close).round(2)
    m["balance_usd_account_bs"] = (m.balance_usd_account * m.fx_close).round(2)
    m["complete"] = [int(pd.Period(x).end_time.normalize() <= last_day) for x in m.month]
    cat = tx[tx.type.isin(["income", "expense"])].groupby(["month", "category", "type"], as_index=False).amount_bs.sum()
    cat["amount_bs"] = cat.amount_bs.round(2)
    return m, cat


def run(statements: Path = STATEMENTS, db: Path = DB, log=print) -> dict:
    raw, files = extract(statements, log)
    tx, dropped = dedupe(raw)
    clf = Classifier(CONFIG / "rules.toml")
    tx = clf.classify(tx)
    fx = pd.read_csv(CONFIG / "fx_rates.csv", dtype={"period": str})
    tx = add_fx(tx, fx)
    monthly, category_month = monthly_tables(tx, fx)
    budget = tomllib.loads((CONFIG / "budget.toml").read_text(encoding="utf-8"))
    review = clf.review(tx)
    meta = {"schema": SCHEMA, "refreshed_at": datetime.now().isoformat(timespec="seconds"), "first_date": tx.date.min(), "last_date": tx.date.max(),
            "files": len(files), "raw_rows": len(raw), "duplicates_dropped": dropped, "transactions": len(tx),
            "to_review": len(review), "projection": budget.get("projection", {}), "share_auto_classified": round(float((~tx.classified_by.isin(MANUAL)).mean()), 4)}
    db.parent.mkdir(parents=True, exist_ok=True)
    cols = ["date", "time", "month", "account", "currency", "channel", "ref", "description", "counterparty", "amount", "amount_bs",
            "amount_usd", "balance", "category", "subcategory", "type", "classified_by", "note", "source", "source_file"]
    with sqlite3.connect(db) as con:
        tx[cols].to_sql("transactions", con, if_exists="replace", index=False)
        monthly.to_sql("monthly", con, if_exists="replace", index=False)
        category_month.to_sql("category_month", con, if_exists="replace", index=False)
        fx.rename(columns={"period": "month"}).to_sql("fx_rates", con, if_exists="replace", index=False)
        pd.DataFrame(budget.get("recurring", []), columns=["name", "category", "sub", "amount", "since", "until"]).to_sql(
            "recurring", con, if_exists="replace", index=False)
        pd.DataFrame(budget.get("pending", []), columns=["name", "amount", "month"]).to_sql("pending", con, if_exists="replace", index=False)
        pd.DataFrame(budget.get("receivable", []), columns=["name", "amount"]).assign(collected=0).to_sql(
            "receivables", con, if_exists="replace", index=False)
        pd.DataFrame([{"month": "", "category": k, "amount": float(v)} for k, v in budget.get("budget", {}).items()]).to_sql(
            "budget", con, if_exists="replace", index=False)
        exp = pd.DataFrame(budget.get("expected", []), columns=["type", "month", "name", "amount", "amount_max"])
        exp[["amount", "amount_max"]] = exp[["amount", "amount_max"]].astype(str).replace({"nan": None, "None": None})
        exp.assign(received=0).to_sql("expected", con, if_exists="replace", index=False)
        files.to_sql("files", con, if_exists="replace", index=False)
        pd.DataFrame({"key": list(meta), "value": [json.dumps(v) for v in meta.values()]}).to_sql("meta", con, if_exists="replace", index=False)
    log(f"{meta['files']} files · {meta['raw_rows']:,} rows read · {dropped:,} duplicates dropped · {len(tx):,} transactions "
        f"({meta['first_date']} to {meta['last_date']}) · {meta['share_auto_classified']:.1%} classified automatically · "
        f"{meta['to_review']} to review -> {db}")
    return meta
