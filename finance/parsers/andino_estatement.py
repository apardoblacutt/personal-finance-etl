"""Banco Andino (fictional) monthly e-statement PDF: date, sequence, short description, amount, balance.

It has no counterparty, so its rows only fill days that no detailed statement covers; they enter as
"Pending detail" until a detailed statement for those dates arrives (then the detailed rows win in deduplication).
"""
from __future__ import annotations

import re
from pathlib import Path

import pdfplumber

LINE = re.compile(r"^(\d{2})/(\d{2})/(\d{4}) (\d{7}) (.+?) (-?[\d,]+\.\d{2}) (-?[\d,]+\.\d{2})$")


def detect(path: Path) -> bool:
    if path.suffix.lower() != ".pdf":
        return False
    with pdfplumber.open(path) as pdf:
        text = pdf.pages[0].extract_text() or ""
    return "BANCO ANDINO" in text and "Monthly e-statement" in text


def read(path: Path) -> list[dict]:
    rows = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for line in (page.extract_text() or "").splitlines():
                m = LINE.match(line.strip())
                if not m:
                    continue
                d, mo, y, ref, desc, amount, balance = m.groups()
                rows.append({"date": f"{y}-{mo}-{d}", "time": "", "account": "Banco Andino Bs", "channel": "", "ref": ref,
                             "description": desc.strip(), "counterparty": "", "amount": float(amount.replace(",", "")),
                             "balance": float(balance.replace(",", "")), "currency": "BOB", "source_file": path.name, "source": "e-statement"})
    if not rows:
        raise ValueError(f"{path.name}: no transactions found")
    return rows
