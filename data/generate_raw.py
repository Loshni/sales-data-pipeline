"""Create a deliberately messy raw sales export, the kind a real POS system produces.

Problems built in, so the ETL step has something real to clean:
- duplicate rows
- missing quantities and blank outlet names
- dates in three different formats
- product names with inconsistent capitalisation and extra spaces
- prices stored as text with "RM"
- a few negative quantities (refund mistakes)
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).parent / "raw"

PRODUCTS = {
    "Kopi O": ("Drinks", 3.50), "Teh Tarik": ("Drinks", 4.00), "Milo Ais": ("Drinks", 4.50),
    "Nasi Lemak": ("Food", 8.90), "Char Kway Teow": ("Food", 11.50), "Roti Canai": ("Food", 2.80),
    "Curry Mee": ("Food", 10.90), "Kaya Toast": ("Snacks", 4.20), "Pisang Goreng": ("Snacks", 3.80),
    "Cendol": ("Dessert", 6.50),
}
OUTLETS = ["George Town", "Bayan Lepas", "Butterworth", "Bukit Mertajam", "Air Itam"]
PAYMENTS = ["Cash", "Card", "E-Wallet"]


def messy_date(d: pd.Timestamp, rng) -> str:
    fmt = rng.choice(["%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y"])
    return d.strftime(fmt)


def messy_name(name: str, rng) -> str:
    style = rng.integers(0, 4)
    if style == 0:
        return name.upper()
    if style == 1:
        return name.lower()
    if style == 2:
        return f"  {name} "
    return name


def main(n_rows: int = 20000, seed: int = 7):
    rng = np.random.default_rng(seed)
    OUT.mkdir(exist_ok=True)

    dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, n_rows), unit="D")
    names = rng.choice(list(PRODUCTS), n_rows,
                       p=[.14, .14, .10, .14, .09, .12, .07, .08, .06, .06])
    weekend = dates.dayofweek >= 5
    qty = rng.poisson(np.where(weekend, 3, 2)) + 1

    df = pd.DataFrame({
        "transaction_id": [f"T{100000 + i}" for i in range(n_rows)],
        "date": [messy_date(d, rng) for d in dates],
        "outlet": rng.choice(OUTLETS, n_rows, p=[.32, .22, .2, .14, .12]),
        "product": [messy_name(n, rng) for n in names],
        "unit_price": [f"RM{PRODUCTS[n][1]:.2f}" for n in names],
        "quantity": qty.astype(float),
        "payment_method": rng.choice(PAYMENTS, n_rows, p=[.35, .25, .40]),
        "_month": dates.strftime("%Y-%m"),  # only used to split files, not exported
    })

    # Inject data-quality problems
    df.loc[rng.choice(n_rows, 300, replace=False), "quantity"] = np.nan
    df.loc[rng.choice(n_rows, 150, replace=False), "outlet"] = ""
    df.loc[rng.choice(n_rows, 60, replace=False), "quantity"] *= -1
    df = pd.concat([df, df.sample(500, random_state=seed)], ignore_index=True)
    df = df.sample(frac=1, random_state=seed).reset_index(drop=True)

    # Split into monthly files, like a real export
    for m, part in df.groupby("_month"):
        part.drop(columns="_month").to_csv(OUT / f"sales_{m}.csv", index=False)
    print(f"Wrote {len(df):,} raw rows into {df['_month'].nunique()} monthly files in {OUT}")


if __name__ == "__main__":
    main()
