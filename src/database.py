import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from .config import ROOT

REPORTS = ["seller_performance", "regional_performance", "category_performance",
           "monthly_late_rate", "review_distribution"]


def run_sql(tables: dict, db_path: Path) -> tuple[pd.DataFrame, dict]:
    """Build the database, then return (order_base, {report name: result})."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    Path(db_path).unlink(missing_ok=True)
    with closing(sqlite3.connect(db_path)) as con:
        for name, df in tables.items():
            if name != "geolocation":  # used only in pandas
                df.to_sql(name, con, index=False)
        for name, col in [("items", "order_id"), ("reviews", "order_id"), ("orders", "order_id"),
                          ("customers", "customer_id"), ("products", "product_id"), ("sellers", "seller_id")]:
            con.execute(f"CREATE INDEX ix_{name}_{col} ON {name}({col})")
        for view in ("00_order_base.sql", "01_delivered.sql"):
            con.executescript((ROOT / "sql" / view).read_text(encoding="utf-8"))
        results = {n: pd.read_sql((ROOT / "sql" / f"{n}.sql").read_text(encoding="utf-8"), con)
                   for n in REPORTS}
        base = pd.read_sql("SELECT * FROM order_base", con)
        con.commit()
    return base, results
