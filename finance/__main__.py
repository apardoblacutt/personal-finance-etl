"""Command line:

    python -m finance demo       # generate synthetic statements, then run the ETL
    python -m finance etl        # read statements/, rebuild data/finance.sqlite
    python -m finance review     # transactions that need a rule
    python -m finance watch      # re-run the ETL whenever a file in statements/ or config/ changes
    python -m finance dashboard  # open the Streamlit dashboard
"""
from __future__ import annotations

import sqlite3
import subprocess
import sys
import time

import pandas as pd

from .etl import CONFIG, DB, ROOT, STATEMENTS, run


def snapshot():
    return {p: p.stat().st_mtime for folder in (STATEMENTS, CONFIG) for p in folder.rglob("*") if p.is_file()}


def main(argv=None) -> None:
    cmd = (argv or sys.argv[1:] or ["etl"])[0]
    if cmd == "demo":
        from synthetic.generate import main as generate

        generate()
        run()
    elif cmd == "etl":
        run()
    elif cmd == "review":
        with sqlite3.connect(DB) as con:
            df = pd.read_sql("SELECT date, account, amount, counterparty, description, category FROM transactions "
                             "WHERE category = 'Pending detail' OR (category = 'Other' AND abs(amount_bs) >= 300) ORDER BY date", con)
        print(df.to_string(index=False) if len(df) else "Nothing to review: every transaction has a rule.")
    elif cmd == "watch":
        print("Watching statements/ and config/ (Ctrl+C to stop)")
        last = snapshot()
        while True:
            time.sleep(2)
            now = snapshot()
            if now != last:
                last = now
                try:
                    run()
                except Exception as exc:  # noqa: BLE001 - keep watching after a bad file
                    print(f"ETL failed: {exc}")
    elif cmd == "dashboard":
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(ROOT / "streamlit_app.py")], check=False)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
