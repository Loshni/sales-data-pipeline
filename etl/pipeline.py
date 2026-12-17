"""ETL pipeline: messy monthly CSV exports -> clean SQLite database.

Extract   : read every data/raw/sales_*.csv
Transform : fix dates, names, prices; drop duplicates and bad rows; log what was removed
Load      : write a small star schema (fact_sales + dim_product + dim_outlet) into SQLite
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "sales.db"
REPORT = ROOT / "data" / "quality_report.json"

PRODUCT_CATEGORY = {
    "Kopi O": "Drinks", "Teh Tarik": "Drinks", "Milo Ais": "Drinks",
    "Nasi Lemak": "Food", "Char Kway Teow": "Food", "Roti Canai": "Food", "Curry Mee": "Food",
    "Kaya Toast": "Snacks", "Pisang Goreng": "Snacks", "Cendol": "Dessert",
}


def extract(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    files = sorted(raw_dir.glob("sales_*.csv"))
    if not files:
        raise FileNotFoundError(f"No raw files in {raw_dir}. Run data/generate_raw.py first.")
    return pd.concat((pd.read_csv(f, keep_default_na=False, na_values=[""]) for f in files),
                     ignore_index=True)


DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y"]


def parse_dates(col: pd.Series) -> pd.Series:
    """Try each known format in turn. (Letting pandas guess with dayfirst=True
    silently turned 2025-03-01 into 3 January, so the formats are explicit.)"""
    out = pd.Series(pd.NaT, index=col.index)
    for fmt in DATE_FORMATS:
        missing = out.isna()
        out[missing] = pd.to_datetime(col[missing], format=fmt, errors="coerce")
    return out


def transform(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    report = {"raw_rows": len(df)}

    df = df.drop_duplicates()
    report["duplicates_removed"] = report["raw_rows"] - len(df)

    df["date"] = parse_dates(df["date"])
    df["product"] = df["product"].str.strip().str.title()
    df["outlet"] = df["outlet"].str.strip()
    df["unit_price"] = df["unit_price"].astype(str).str.replace("RM", "", regex=False).astype(float)

    bad = (df["date"].isna() | df["quantity"].isna() | (df["quantity"] <= 0)
           | df["outlet"].isna() | (df["outlet"] == ""))
    report["missing_quantity"] = int(df["quantity"].isna().sum())
    report["negative_quantity"] = int((df["quantity"] <= 0).sum())
    report["missing_outlet"] = int((df["outlet"].isna() | (df["outlet"] == "")).sum())
    df = df[~bad].copy()

    df["quantity"] = df["quantity"].astype(int)
    df["revenue"] = (df["unit_price"] * df["quantity"]).round(2)
    report["clean_rows"] = len(df)
    report["rows_removed_pct"] = round(100 * (1 - len(df) / report["raw_rows"]), 2)
    return df, report


def load(df: pd.DataFrame, db_path: Path = DB_PATH) -> None:
    products = (df[["product", "unit_price"]].drop_duplicates("product")
                .sort_values("product").reset_index(drop=True))
    products["product_id"] = products.index + 1
    products["category"] = products["product"].map(PRODUCT_CATEGORY).fillna("Other")

    outlets = pd.DataFrame({"outlet": sorted(df["outlet"].unique())})
    outlets["outlet_id"] = outlets.index + 1

    fact = (df.merge(products[["product", "product_id"]], on="product")
              .merge(outlets, on="outlet"))
    fact = fact[["transaction_id", "date", "outlet_id", "product_id",
                 "quantity", "unit_price", "revenue", "payment_method"]]
    fact["date"] = fact["date"].dt.strftime("%Y-%m-%d")

    db_path.unlink(missing_ok=True)
    with sqlite3.connect(db_path) as con:
        products[["product_id", "product", "category", "unit_price"]].to_sql(
            "dim_product", con, index=False)
        outlets[["outlet_id", "outlet"]].to_sql("dim_outlet", con, index=False)
        fact.to_sql("fact_sales", con, index=False)
        con.execute("CREATE INDEX idx_sales_date ON fact_sales(date)")


def run() -> dict:
    raw = extract()
    clean, report = transform(raw)
    load(clean)
    REPORT.write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
    print(f"Database written to {DB_PATH}")
