"""Generate synthetic bank statements for two FICTIONAL institutions, in the same formats the ETL reads.

* Banco Andino (fictional), savings account in bolivianos:
    - account statements as PDF, one per download, with OVERLAPPING date ranges (like real downloads),
      and two short gaps that only the monthly e-statement covers;
    - monthly e-statements as PDF (less detail: no counterparty);
* Andes Credit Union (fictional), USD account: CSV export.

Every name, amount and reference is invented with a fixed random seed. Run:  python -m synthetic.generate
"""
from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "statements"
START, END = date(2025, 1, 1), date(2026, 12, 5)
FX_FILE = ROOT / "config" / "fx_rates.csv"

FIRST = ["Lucia", "Mateo", "Valeria", "Diego", "Camila", "Andres", "Sofia", "Joaquin", "Daniela", "Tomas"]
LAST = ["Quispe Rojas", "Mamani Vargas", "Gutierrez Soto", "Choque Ramos", "Flores Arce", "Torrez Luna"]
FRIENDS = [f"{f} {LAST[i % len(LAST)]}" for i, f in enumerate(FIRST)]


@dataclass
class Tx:
    when: datetime
    channel: str
    description: str
    counterparty: str
    amount: float  # + credit, - debit
    ref: str = ""
    balance: float = 0.0


def daterange(a: date, b: date):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


def build_transactions(seed: int = 7) -> tuple[list[Tx], list[dict]]:
    rnd = random.Random(seed)
    txs: list[Tx] = []
    usd: list[dict] = []
    at = lambda d, h=None: datetime.combine(d, time(h if h is not None else rnd.randint(8, 21), rnd.randint(0, 59)))  # noqa: E731
    salary = 9_800.0
    for d in daterange(START, END):
        dom, wd = d.day, d.weekday()
        if dom == 1 and d.month == 1 and d.year == 2026:
            salary = 10_600.0  # raise
        if dom == 28:
            txs.append(Tx(at(d, 9), "TRANSFER", "PAYROLL DEPOSIT", "COMERCIAL DEL SUR S.R.L.", salary))
        if d.month == 12 and dom == 18:
            txs.append(Tx(at(d, 9), "TRANSFER", "PAYROLL DEPOSIT", "COMERCIAL DEL SUR S.R.L.", salary))  # year-end bonus
        if dom == 2:
            txs.append(Tx(at(d, 10), "ONLINE", "BILL PAYMENT", "AGUAS DEL VALLE (WATER)", -round(rnd.uniform(70, 120), 2)))
            txs.append(Tx(at(d, 10), "ONLINE", "BILL PAYMENT", "ELECTRICIDAD ANDINA", -round(rnd.uniform(140, 230), 2)))
        if dom == 5:
            txs.append(Tx(at(d, 11), "ONLINE", "TRANSFER", "INMOBILIARIA LOS PINOS", -2_400.0))  # rent
            txs.append(Tx(at(d, 7), "POS", "CARD PURCHASE", "FITZONE GYM", -350.0))
        if dom == 8:
            txs.append(Tx(at(d, 6), "POS", "CARD PURCHASE", "STREAMFLIX", -round(68.9 if d < date(2026, 7, 1) else 125.0, 2)))
            txs.append(Tx(at(d, 6), "POS", "CARD PURCHASE", "MELODIA MUSIC", -45.0))
        if dom == 10:
            txs.append(Tx(at(d, 12), "ONLINE", "BILL PAYMENT", "TELEMOVIL", -150.0))
        if dom == 29 and d.month != 2:
            amt = 1_000.0 if d < date(2026, 6, 1) else 1_500.0
            txs.append(Tx(at(d, 18), "ONLINE", "OWN ACCOUNT TRANSFER", "ANDES CREDIT UNION", -amt))  # to USD savings
        # variable spending
        if wd in (0, 1, 2, 3, 4) and rnd.random() < 0.75:
            txs.append(Tx(at(d, 13), "QR", "QR PAYMENT", rnd.choice(["CAFE LA PLAZA", "SALTEÑERIA DON PEPE", "MENU EJECUTIVO SOL"]), -round(rnd.uniform(25, 60), 1)))
        if rnd.random() < 0.18:
            txs.append(Tx(at(d), "POS", "CARD PURCHASE", rnd.choice(["HIPERMERCADO NORTE", "SUPERMERCADO FAMILIA", "MERCADO CENTRAL QR"]), -round(rnd.uniform(80, 420), 2)))
        if rnd.random() < 0.35:
            txs.append(Tx(at(d), "QR", "QR PAYMENT", rnd.choice(["MOVIL RIDE", "RADIO TAXI ANDES"]), -round(rnd.uniform(12, 45), 1)))
        if wd in (4, 5) and rnd.random() < 0.55:
            txs.append(Tx(at(d, 21), "QR", "QR PAYMENT", rnd.choice(["PIZZERIA NAPOLI", "SUSHI KAI", "PARRILLADA EL GAUCHO", "BAR LA ESQUINA"]), -round(rnd.uniform(90, 380), 1)))
        if wd == 5 and rnd.random() < 0.35:
            txs.append(Tx(at(d, 22), "QR", "QR TRANSFER", rnd.choice(FRIENDS), -round(rnd.uniform(50, 200), 0)))
        if rnd.random() < 0.03:
            txs.append(Tx(at(d), "ATM", "ATM WITHDRAWAL", "ATM RED ANDINA", -float(rnd.choice([200, 300, 500]))))
        if rnd.random() < 0.06:
            txs.append(Tx(at(d), "QR", "QR TRANSFER", rnd.choice(FRIENDS), round(rnd.uniform(40, 250), 0)))  # friends paying back
        if rnd.random() < 0.012:
            txs.append(Tx(at(d), "POS", "CARD PURCHASE", rnd.choice(["TECNOSTORE", "MUEBLERIA ARTE", "OPTICA VISION"]), -round(rnd.uniform(600, 3_200), 0)))
        if rnd.random() < 0.08:
            txs.append(Tx(at(d), "POS", "CARD PURCHASE", rnd.choice(["FARMACIA CENTRAL", "LIBRERIA ATENEO", "PELUQUERIA ESTILO"]), -round(rnd.uniform(30, 180), 1)))
        if rnd.random() < 0.012:  # a refund that cancels a purchase the same day
            amt = round(rnd.uniform(150, 400), 2)
            txs.append(Tx(at(d, 15), "POS", "CARD PURCHASE", "TIENDA ONLINE MAX", -amt))
            txs.append(Tx(at(d, 16), "POS", "CARD REFUND", "TIENDA ONLINE MAX", amt))
        if dom == 15 and d.month in (3, 9):
            txs.append(Tx(at(d), "TRANSFER", "INCOMING TRANSFER", "FREELANCE CLIENT DATA SRL", float(rnd.choice([1800, 2500, 3200]))))
    txs.sort(key=lambda t: t.when)
    bal = 6_500.0
    for i, t in enumerate(txs):
        bal = round(bal + t.amount, 2)
        t.balance, t.ref = bal, f"{700000 + i * 7:07d}"
    # USD account: deposits mirror the transfers (converted at the month's FX), plus monthly interest
    fx = {r["period"]: float(r["fx_close"]) for r in csv.DictReader(open(FX_FILE))}
    ubal = 1_200.0
    for t in txs:
        if t.counterparty == "ANDES CREDIT UNION":
            usd_amt = round(-t.amount / fx[t.when.strftime("%Y%m")], 2)
            ubal = round(ubal + usd_amt, 2)
            usd.append({"date": t.when.date().isoformat(), "description": "Deposit from Banco Andino", "amount_usd": usd_amt, "balance_usd": ubal})
        if t.when.day == 28 and t.description == "PAYROLL DEPOSIT":
            interest = round(ubal * 0.003, 2)
            ubal = round(ubal + interest, 2)
            usd.append({"date": t.when.date().isoformat(), "description": "Interest paid", "amount_usd": interest, "balance_usd": ubal})
    return txs, usd


STYLE = TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 7.2), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.2),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b8c2cc")), ("ALIGN", (5, 1), (-1, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE")])


def money(v: float | None) -> str:
    return "" if v is None else f"{v:,.2f}"


def account_pdf(path: Path, rows: list[Tx], a: date, b: date) -> None:
    """Detailed statement: one row per transaction, with counterparty and running balance."""
    ss = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
    head = [Paragraph("<b>BANCO ANDINO (fictional bank)</b> · Account activity · Savings account 4001-****-2201", ss["Normal"]),
            Paragraph(f"Period: {a:%d/%m/%Y} to {b:%d/%m/%Y} · Currency: Bs · SYNTHETIC DATA FOR DEMONSTRATION", ss["Normal"]), Spacer(1, 4 * mm)]
    data = [["Date", "Time", "Channel", "Reference", "Description", "Debit", "Credit", "Balance Bs", "Counterparty"]]
    for t in rows:
        data.append([t.when.strftime("%d/%m/%Y"), t.when.strftime("%H:%M"), t.channel, t.ref, t.description,
                     money(-t.amount if t.amount < 0 else None), money(t.amount if t.amount > 0 else None), money(t.balance), t.counterparty])
    tbl = Table(data, repeatRows=1, colWidths=[20 * mm, 12 * mm, 20 * mm, 20 * mm, 42 * mm, 22 * mm, 22 * mm, 26 * mm, 70 * mm])
    tbl.setStyle(STYLE)
    doc.build(head + [tbl])


def estatement_pdf(path: Path, rows: list[Tx], month: date) -> None:
    """Monthly e-statement: no time and no counterparty, only the bank's short description."""
    ss = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=14 * mm, bottomMargin=14 * mm)
    opening = round(rows[0].balance - rows[0].amount, 2) if rows else 0.0
    head = [Paragraph("<b>BANCO ANDINO (fictional bank)</b> · Monthly e-statement", ss["Title"]),
            Paragraph(f"Statement month: {month:%m/%Y} · Opening balance Bs {money(opening)} · SYNTHETIC DATA", ss["Normal"]), Spacer(1, 4 * mm)]
    data = [["Date", "Seq.", "Description", "Amount", "Balance"]]
    for t in rows:
        data.append([t.when.strftime("%d/%m/%Y"), t.ref, t.description[:24], money(t.amount), money(t.balance)])
    tbl = Table(data, repeatRows=1, colWidths=[24 * mm, 22 * mm, 60 * mm, 30 * mm, 32 * mm])
    tbl.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Courier", 8), ("FONT", (0, 0), (-1, 0), "Courier-Bold", 8),
                             ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.black), ("ALIGN", (3, 1), (-1, -1), "RIGHT")]))
    doc.build(head + [tbl])


def month_starts(a: date, b: date):
    d = date(a.year, a.month, 1)
    while d <= b:
        yield d
        d = date(d.year + d.month // 12, d.month % 12 + 1, 1)


def main() -> None:
    txs, usd = build_transactions()
    (OUT / "andino").mkdir(parents=True, exist_ok=True)
    (OUT / "andino_estatements").mkdir(parents=True, exist_ok=True)
    (OUT / "andes_cu").mkdir(parents=True, exist_ok=True)
    for f in OUT.rglob("*"):
        if f.is_file() and f.suffix in (".pdf", ".csv"):
            f.unlink()
    # detailed downloads: ~6-week windows every month (overlaps), skipping two windows (gaps)
    gaps = {date(2025, 8, 1), date(2026, 3, 1)}  # months whose detailed download stops on the 14th
    n = 0
    for m in month_starts(START, END):
        a = m - timedelta(days=10) if m > START else START
        b = min(date(m.year + m.month // 12, m.month % 12 + 1, 1) - timedelta(days=1), END)
        if m in gaps:
            b = m + timedelta(days=13)  # a gap of about a week until the next download: only the e-statement covers it
        rows = [t for t in txs if a <= t.when.date() <= b]
        account_pdf(OUT / "andino" / f"andino_activity_{a:%Y%m%d}_{b:%Y%m%d}.pdf", rows, a, b)
        n += 1
    # monthly e-statements for the gap months only (the e-statement arrives by e-mail)
    for m in sorted(gaps):
        e = date(m.year + m.month // 12, m.month % 12 + 1, 1) - timedelta(days=1)
        estatement_pdf(OUT / "andino_estatements" / f"andino_estatement_{m:%Y%m}.pdf", [t for t in txs if m <= t.when.date() <= e], m)
    with open(OUT / "andes_cu" / "andes_cu_export.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["date", "description", "amount_usd", "balance_usd"])
        w.writeheader()
        w.writerows(usd)
    print(f"{len(txs):,} synthetic transactions · {n} account PDFs · {len(gaps)} e-statements · {len(usd)} USD rows -> {OUT}")


if __name__ == "__main__":
    main()
