"""Run every statement in a SQL file (default sql/scratch.sql) against the warehouse and print each result."""
import sys
import pandas as pd
from config import ROOT
from db import warehouse_engine

path = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "sql/scratch.sql")
statements = [s.strip() for s in path.read_text().split(";") if s.strip()]
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)

with warehouse_engine().connect() as conn:
    n = 0
    for stmt in statements:
        if not any(l.strip() and not l.strip().startswith("--") for l in stmt.splitlines()):
            continue  # comment-only block
        n += 1
        res = conn.exec_driver_sql(stmt)
        df = pd.DataFrame(res.fetchall(), columns=list(res.keys()))
        print(f"\n--- Result {n} ({len(df)} rows, showing up to 25) ---")
        print(df.head(25).to_string(index=False))
