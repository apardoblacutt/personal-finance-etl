import pytest

from finance.parsers import andes_cu, andino, andino_estatement, parser_for
from finance.parsers.andino import BalanceChainError, check_balance_chain


def test_every_file_has_a_parser(statements):
    files = [p for p in statements.rglob("*") if p.is_file()]
    assert files and all(parser_for(p) is not None for p in files)


def test_account_pdf(statements):
    path = sorted((statements / "andino").glob("*.pdf"))[0]
    rows = andino.read(path)
    assert len(rows) > 30
    r = rows[0]
    assert r["date"].startswith("2025-01") and r["counterparty"] and r["currency"] == "BOB"


def test_estatement_has_no_counterparty(statements):
    rows = andino_estatement.read(sorted((statements / "andino_estatements").glob("*.pdf"))[0])
    assert rows and all(r["counterparty"] == "" for r in rows)


def test_usd_csv(statements):
    rows = andes_cu.read(statements / "andes_cu" / "andes_cu_export.csv")
    assert rows[0]["currency"] == "USD" and rows[-1]["balance"] > rows[0]["balance"]


def test_balance_chain_catches_a_missing_row():
    rows = [{"ref": "1", "amount": -10.0, "balance": 90.0}, {"ref": "2", "amount": -5.0, "balance": 85.0},
            {"ref": "4", "amount": -1.0, "balance": 80.0}]  # ref 3 (-4.00) is missing
    with pytest.raises(BalanceChainError):
        check_balance_chain(rows, "test.pdf")
