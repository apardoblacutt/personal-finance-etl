"""Month-end forecast: will I make it to payday, and how much will I save?

    projected close = cash today - fixed bills still due - expected variable spending - one-off expenses
                      + salary still to come + money owed to me
Expected variable spending = average daily variable spending of the last full months x days left in the month.
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date

import pandas as pd

FIXED_EXCLUDED = {"Large purchases"}  # lumpy, kept out of the "typical" variable spending


@dataclass
class Forecast:
    today: date
    cash_today: float
    fixed_due: float
    variable_expected: float
    one_offs: float
    salary_due: float
    receivables: float
    projected_close: float
    daily_variable: float
    savings_per_month: float
    due_items: list = field(default_factory=list)
    paid_items: list = field(default_factory=list)


def month_end_forecast(tx: pd.DataFrame, budget: dict, today: date | None = None) -> Forecast:
    bob = tx[tx.account == "Banco Andino Bs"].sort_values(["date", "ref"])
    today = today or date.fromisoformat(bob.date.max())
    month = today.strftime("%Y-%m")
    cash = float(bob[bob.date <= today.isoformat()].balance.iloc[-1])
    this = tx[tx.month == month]
    cfg = budget.get("forecast", {})

    due, paid = [], []
    for r in budget.get("recurring", []):
        spent = -this[(this.category == r["category"]) & (this.amount_bs < 0)].amount_bs.sum()
        (paid if spent >= 0.8 * r["amount"] else due).append({"name": r["name"], "amount": float(r["amount"]), "paid": round(spent, 2)})
    fixed_due = sum(x["amount"] for x in due)

    recurring_cats = {r["category"] for r in budget.get("recurring", [])}
    months = sorted(m for m in tx.month.unique() if m < month)[-int(cfg.get("months_for_average", 3)):]
    var = tx[tx.month.isin(months) & (tx.type == "expense") & ~tx.category.isin(recurring_cats | FIXED_EXCLUDED)]
    days = sum(calendar.monthrange(int(m[:4]), int(m[5:]))[1] for m in months) or 1
    daily = float(-var.amount_bs.sum() / days)
    left = calendar.monthrange(today.year, today.month)[1] - today.day
    variable = daily * left

    one_offs = sum(float(p["amount"]) for p in budget.get("pending", []) if p.get("month") == month)
    got_salary = (this.category == "Salary").any() and today.day >= int(cfg.get("salary_day", 28))
    salary = 0.0 if got_salary else float(cfg.get("salary", 0))
    owed = sum(float(r["amount"]) for r in budget.get("receivable", []))
    close = cash - fixed_due - variable - one_offs + salary + owed

    hist = tx[tx.month.isin(months)]
    savings = float((hist[hist.type == "income"].amount_bs.sum() + hist[hist.type == "expense"].amount_bs.sum()) / max(len(months), 1))
    return Forecast(today, round(cash, 2), round(fixed_due, 2), round(variable, 2), round(one_offs, 2), round(salary, 2), round(owed, 2),
                    round(close, 2), round(daily, 2), round(savings, 2), due, paid)
