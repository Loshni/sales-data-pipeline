import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "etl"))

from pipeline import transform  # noqa: E402
from queries import load_queries  # noqa: E402


def raw_sample() -> pd.DataFrame:
    return pd.DataFrame({
        "transaction_id": ["T1", "T1", "T2", "T3", "T4", "T5"],
        "date": ["2025-03-01", "2025-03-01", "02/03/2025", "03-Mar-2025", "2025-03-04", "2025-03-05"],
        "outlet": ["George Town", "George Town", "Butterworth", "", "Air Itam", "Air Itam"],
        "product": ["  nasi lemak ", "  nasi lemak ", "TEH TARIK", "Kopi O", "Cendol", "Cendol"],
        "unit_price": ["RM8.90", "RM8.90", "RM4.00", "RM3.50", "RM6.50", "RM6.50"],
        "quantity": [2.0, 2.0, 1.0, 1.0, None, -1.0],
        "payment_method": ["Cash"] * 6,
    })


def test_duplicates_removed():
    _, report = transform(raw_sample())
    assert report["duplicates_removed"] == 1


def test_bad_rows_dropped():
    clean, _ = transform(raw_sample())
    # Only T1 and T2 survive: T3 has no outlet, T4 no quantity, T5 negative quantity
    assert sorted(clean["transaction_id"]) == ["T1", "T2"]


def test_names_dates_and_prices_cleaned():
    clean, _ = transform(raw_sample())
    assert set(clean["product"]) == {"Nasi Lemak", "Teh Tarik"}
    assert clean["date"].dt.strftime("%Y-%m-%d").tolist() == ["2025-03-01", "2025-03-02"]
    assert clean.loc[clean["transaction_id"] == "T1", "revenue"].item() == 17.80


def test_all_named_queries_found():
    assert {"monthly_revenue", "outlet_performance", "top_products",
            "weekend_vs_weekday", "payment_mix"} <= set(load_queries())
