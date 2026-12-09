"""Rules-based transaction classifier. Rules live in config/rules.toml, not in code.

Priority:
1. one-off overrides (date + amount),
2. automatic netting pairs (purchase and refund, same counterparty, same day),
3. keyword rules on counterparty / description (first match in file order),
4. "Other" (or "Pending detail" for e-statement rows that have no counterparty yet).
Every transaction keeps the rule that classified it in ``classified_by``.
"""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PENDING = "Pending detail"
PERSON = re.compile(r"^[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+( [A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){1,3}$")


@dataclass
class Rule:
    category: str
    kind: str
    contains: list[str]
    person: bool = False
    channel: str | None = None

    def matches(self, row) -> bool:
        if self.channel and row.channel != self.channel:
            return False
        if self.person:
            return bool(PERSON.match(row.counterparty or "")) and (row.amount > 0) == (self.kind == "income")
        text = f"{row.counterparty} {row.description}".upper()
        return any(k.upper() in text for k in self.contains)


class Classifier:
    def __init__(self, rules_file: Path):
        cfg = tomllib.loads(Path(rules_file).read_text(encoding="utf-8"))
        s = cfg.get("settings", {})
        self.other = s.get("other", "Other")
        self.threshold = float(s.get("large_other_threshold", 300))
        self.rules = [Rule(name, r["type"], r.get("contains", []), r.get("contains_any_person", False), r.get("channel"))
                      for name, r in cfg.get("categories", {}).items()]
        self.kind = {r.category: r.kind for r in self.rules}
        self.netting = cfg.get("netting", {})
        if self.netting:
            self.kind[self.netting["category"]] = "excluded"
        self.overrides = cfg.get("override", [])
        for o in self.overrides:
            self.kind.setdefault(o["category"], "expense" if o["amount"] < 0 else "income")
        self.kind[self.other] = "expense"
        self.kind[PENDING] = "pending"

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["category"], df["classified_by"], df["note"] = None, None, ""
        # 1. overrides
        for i, o in enumerate(self.overrides):
            hit = (df.date == str(o["date"])) & (df.amount.round(2) == round(float(o["amount"]), 2)) & df.category.isna()
            df.loc[hit, ["category", "classified_by", "note"]] = [o["category"], f"override #{i + 1}", o.get("note", "")]
        # 2. netting: a debit and a credit of the same size, same counterparty, same day
        if self.netting:
            free = df[df.category.isna() & (df.counterparty != "")]
            for _, g in free.groupby(["date", "counterparty"]):
                debits = g[g.amount < 0]
                for idx, d in debits.iterrows():
                    match = g[(g.amount == -d.amount) & (g.index != idx) & df.loc[g.index, "category"].isna()]
                    if len(match):
                        df.loc[[idx, match.index[0]], ["category", "classified_by"]] = [self.netting["category"], "netting pair"]
        # 3. keyword rules
        for idx in df.index[df.category.isna()]:
            row = df.loc[idx]
            rule = next((r for r in self.rules if r.matches(row)), None)
            if rule:
                df.loc[idx, ["category", "classified_by"]] = [rule.category, f"rule: {rule.category}"]
        # 4. fallback
        rest = df.category.isna()
        pending = rest & (df.source == "e-statement")
        df.loc[pending, ["category", "classified_by"]] = [PENDING, "e-statement (no counterparty)"]
        df.loc[rest & ~pending, ["category", "classified_by"]] = [self.other, "no rule"]
        df["type"] = df.category.map(self.kind).fillna("expense")
        # sub-category: the counterparty (or the bank's description when there is none)
        name = df.counterparty.where(df.counterparty.fillna("") != "", df.description.fillna(""))
        df["subcategory"] = name.str.title().str.replace(r"\bS\.R\.L\.?$", "SRL", regex=True)
        df.loc[df.category == PENDING, "subcategory"] = ""
        # rows still pending detail count as income or spending by sign, so monthly totals stay complete
        df.loc[df.category == PENDING, "type"] = df.amount.map(lambda a: "income" if a > 0 else "expense")
        return df

    def review(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transactions that need a new rule: anything 'Other' above the threshold, and pending e-statement rows."""
        big_other = (df.category == self.other) & (df.amount.abs() >= self.threshold)
        return df[big_other | (df.category == PENDING)].sort_values("date")
