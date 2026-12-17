"""Load the named SQL queries from sql/queries.sql and run them against the database."""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL_FILE = ROOT / "sql" / "queries.sql"
DB_PATH = ROOT / "data" / "sales.db"


def load_queries(path: Path = SQL_FILE) -> dict[str, str]:
    """Split the .sql file on '-- name: xxx' markers."""
    text = path.read_text()
    parts = re.split(r"^-- name: (\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def run_query(name: str, db_path: Path = DB_PATH) -> pd.DataFrame:
    with sqlite3.connect(db_path) as con:
        return pd.read_sql_query(load_queries()[name], con)


if __name__ == "__main__":
    pd.set_option("display.width", 120)
    for name in load_queries():
        print(f"\n=== {name} ===")
        print(run_query(name).to_string(index=False))
