
import pandas as pd

from finance.classifier import PENDING, Classifier
from finance.dedupe import dedupe
from finance.etl import CONFIG, extract

RULES = CONFIG / "rules.toml"


def tx(**kw):
    base = {"date": "2026-05-10", "time": "", "account": "Banco Andino Bs", "channel": "POS", "ref": "1", "description": "CARD PURCHASE",
            "counterparty": "", "amount": -10.0, "balance": 0.0, "currency": "BOB", "source_file": "f", "source": "account statement"}
    return base | kw


def test_dedupe_prefers_the_detailed_statement():
    df = pd.DataFrame([tx(ref="9", counterparty="SUSHI KAI", source="account statement", source_file="a.pdf"),
                       tx(ref="9", source="e-statement", source_file="b.pdf"), tx(ref="9", counterparty="SUSHI KAI", source_file="c.pdf")])
    out, dropped = dedupe(df)
    assert len(out) == 1 and dropped == 2 and out.counterparty.iloc[0] == "SUSHI KAI"


def test_rule_priority_override_then_netting_then_keywords():
    clf = Classifier(RULES)
    df = pd.DataFrame([
        tx(ref="1", counterparty="HIPERMERCADO NORTE", amount=-120.0),                                  # keyword rule
        tx(ref="2", counterparty="TIENDA ONLINE MAX", amount=-250.0), tx(ref="3", counterparty="TIENDA ONLINE MAX", amount=250.0),  # netting
        tx(ref="4", date="2026-10-10", channel="QR", counterparty="Mateo Mamani Vargas", amount=-199.0),  # override beats person rule
        tx(ref="5", channel="QR", counterparty="Mateo Mamani Vargas", amount=-80.0),                    # person rule
        tx(ref="6", counterparty="UNKNOWN SHOP", amount=-500.0),                                         # fallback
        tx(ref="7", source="e-statement", description="QR PAYMENT", amount=-30.0),                       # pending detail
    ])
    out = clf.classify(df).set_index("ref")
    assert out.loc["1", "category"] == "Groceries"
    assert out.loc["2", "category"] == out.loc["3", "category"] == "Refunded purchases (net 0)"
    assert out.loc["4", "category"] == "Gifts" and out.loc["4", "classified_by"].startswith("override")
    assert out.loc["5", "category"] == "Friends and social"
    assert out.loc["6", "category"] == "Other"
    assert out.loc["7", "category"] == PENDING and out.loc["7", "type"] == "expense"
    assert list(clf.review(out.reset_index()).ref) == ["6", "7"]


def test_full_etl_on_synthetic_data(statements, tmp_path):
    from finance import etl

    meta = etl.run(statements, tmp_path / "t.sqlite", log=lambda *_: None)
    assert meta["duplicates_dropped"] > 0 and meta["share_auto_classified"] > 0.9
    raw, _ = extract(statements, log=lambda *_: None)
    uniq, _ = dedupe(raw)
    bob = uniq[uniq.account == "Banco Andino Bs"].sort_values(["date", "ref"])
    # after deduplication the running balance is continuous across all files
    assert ((bob.balance.shift() + bob.amount).round(2).iloc[1:] == bob.balance.round(2).iloc[1:]).all()
