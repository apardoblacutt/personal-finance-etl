"""Smoke test: the Streamlit app renders every tab without errors, in both currencies."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


@pytest.mark.parametrize("currency", ["Bs", "USD"])
def test_app_renders(currency):
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state["currency"] = currency
    at.run()
    assert not at.exception, at.exception
    assert [t.label for t in at.tabs] == ["Today's balances", "Monthly analysis", "Historical analysis", "Projections"]
