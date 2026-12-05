"""Run the SQL in sql/scratch.sql (or a file you name) against the warehouse and print the result."""
import sys
import pandas as pd
from config import ROOT
from db import warehouse_engine

path = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "sql/scratch.sql")
sql = path.read_text()
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 200)
with warehouse_engine().connect() as conn:
    res = conn.exec_driver_sql(sql)
    print(pd.DataFrame(res.fetchall(), columns=list(res.keys())).to_string(index=False))