"""Andes Credit Union (fictional) USD account: CSV export (date, description, amount_usd, balance_usd)."""
from __future__ import annotations

import csv
from pathlib import Path


def detect(path: Path) -> bool:
    if path.suffix.lower() != ".csv":
        return False
    with open(path, encoding="utf-8") as fh:
        return fh.readline().strip() == "date,description,amount_usd,balance_usd"


def read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [{"date": r["date"], "time": "", "account": "Andes Credit Union USD", "channel": "", "ref": f"CU-{i:05d}",
             "description": r["description"].upper(), "counterparty": "", "amount": float(r["amount_usd"]),
             "balance": float(r["balance_usd"]), "currency": "USD", "source_file": path.name, "source": "csv export"}
            for i, r in enumerate(rows, 1)]
