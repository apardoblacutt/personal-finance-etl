"""Remove duplicates across overlapping statements.

Downloads overlap (each one starts ~10 days before the month), and the monthly e-statement repeats transactions that
a detailed statement may also contain. A transaction is identified by (account, ref); when it appears in several
files, the most detailed source wins: account statement > e-statement > CSV export.
"""
from __future__ import annotations

import pandas as pd

PRIORITY = {"account statement": 0, "e-statement": 1, "csv export": 2}


def dedupe(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Return (unique transactions sorted in time, number of duplicates dropped)."""
    df = df.assign(_p=df.source.map(PRIORITY).fillna(9))
    out = df.sort_values(["_p", "source_file"]).drop_duplicates(["account", "ref"], keep="first")
    out = out.sort_values(["account", "date", "ref"]).drop(columns="_p").reset_index(drop=True)
    return out, len(df) - len(out)
