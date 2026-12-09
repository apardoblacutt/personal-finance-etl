"""Banco Andino (fictional) account-activity PDF: one table row per transaction, with counterparty and balance."""
from __future__ import annotations

import re
from pathlib import Path

import pdfplumber

DATE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
HEADER = ["Date", "Time", "Channel", "Reference", "Description", "Debit", "Credit", "Balance Bs", "Counterparty"]


class BalanceChainError(ValueError):
    """The running balance does not match the amounts: a row was misread or is missing."""


def num(s: str | None) -> float | None:
    s = (s or "").replace(",", "").strip()
    return float(s) if s else None


def detect(path: Path) -> bool:
    if path.suffix.lower() != ".pdf":
        return False
    with pdfplumber.open(path) as pdf:
        text = pdf.pages[0].extract_text() or ""
    return "BANCO ANDINO" in text and "Account activity" in text


def check_balance_chain(rows: list[dict], name: str) -> None:
    for prev, cur in zip(rows, rows[1:], strict=False):
        if abs(round(prev["balance"] + cur["amount"], 2) - cur["balance"]) > 0.011:
            raise BalanceChainError(f"{name}: balance breaks at ref {cur['ref']} ({prev['balance']} + {cur['amount']} != {cur['balance']})")


def read(path: Path) -> list[dict]:
    rows = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for r in table:
                    if not r or len(r) < 9 or not DATE.match((r[0] or "").strip()):
                        continue
                    d, m, y = r[0].split("/")
                    debit, credit = num(r[5]), num(r[6])
                    rows.append({"date": f"{y}-{m}-{d}", "time": r[1], "account": "Banco Andino Bs", "channel": r[2],
                                 "ref": r[3].strip(), "description": " ".join(r[4].split()), "counterparty": " ".join((r[8] or "").split()),
                                 "amount": round((credit or 0) - (debit or 0), 2), "balance": num(r[7]), "currency": "BOB",
                                 "source_file": path.name, "source": "account statement"})
    if not rows:
        raise ValueError(f"{path.name}: no transactions found")
    check_balance_chain(rows, path.name)
    return rows
