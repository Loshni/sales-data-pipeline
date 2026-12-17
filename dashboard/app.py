"""Streamlit dashboard on top of the clean sales database.

Run:  streamlit run dashboard/app.py
"""
import json
import sqlite3
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))
from queries import run_query  # noqa: E402

DB_PATH = ROOT / "data" / "sales.db"

st.set_page_config(page_title="Penang Kopitiam Sales", layout="wide")
st.title("Penang Kopitiam Chain — Sales Dashboard (2025)")

if not DB_PATH.exists():
    st.error("Database not found. Run `python data/generate_raw.py` then `python etl/pipeline.py`.")
    st.stop()


@st.cache_data
def load_sales() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as con:
        return pd.read_sql_query(
            """SELECT f.date, o.outlet, p.product, p.category, f.quantity, f.revenue,
                      f.payment_method
               FROM fact_sales f
               JOIN dim_outlet o USING (outlet_id)
               JOIN dim_product p USING (product_id)""", con, parse_dates=["date"])


def ranked_bar(series: pd.Series, label: str):
    """Horizontal bar chart, largest first, axis always starting at zero."""
    df = series.rename("value").reset_index().rename(columns={series.index.name or "index": "name"})
    df.columns = ["name", "value"]
    chart = alt.Chart(df).mark_bar().encode(
        x=alt.X("value:Q", title=label, scale=alt.Scale(zero=True)),
        y=alt.Y("name:N", sort="-x", title=None),
        tooltip=["name", alt.Tooltip("value:Q", format=",.0f")],
    )
    st.altair_chart(chart, width="stretch")


sales = load_sales()

# Sidebar filters
outlets = st.sidebar.multiselect("Outlet", sorted(sales["outlet"].unique()),
                                 default=sorted(sales["outlet"].unique()))
categories = st.sidebar.multiselect("Category", sorted(sales["category"].unique()),
                                    default=sorted(sales["category"].unique()))
view = sales[sales["outlet"].isin(outlets) & sales["category"].isin(categories)]

# KPI row
c1, c2, c3, c4 = st.columns(4)
c1.metric("Revenue", f"RM {view['revenue'].sum():,.0f}")
c2.metric("Transactions", f"{len(view):,}")
c3.metric("Avg transaction", f"RM {view['revenue'].mean():,.2f}" if len(view) else "-")
c4.metric("Items sold", f"{view['quantity'].sum():,}")

left, right = st.columns(2)
with left:
    st.subheader("Monthly revenue")
    monthly = view.set_index("date").resample("MS")["revenue"].sum().reset_index()
    line = alt.Chart(monthly).mark_line(point=True).encode(
        x=alt.X("yearmonth(date):T", title=None, axis=alt.Axis(format="%b")),
        y=alt.Y("revenue:Q", title="Revenue (RM)", scale=alt.Scale(zero=True)),
        tooltip=[alt.Tooltip("yearmonth(date):T", title="Month"),
                 alt.Tooltip("revenue:Q", format=",.0f")],
    )
    st.altair_chart(line, width="stretch")
with right:
    st.subheader("Revenue by outlet")
    ranked_bar(view.groupby("outlet")["revenue"].sum(), "Revenue (RM)")

left, right = st.columns(2)
with left:
    st.subheader("Top products (units)")
    ranked_bar(view.groupby("product")["quantity"].sum(), "Units sold")
with right:
    st.subheader("Payment methods")
    ranked_bar(view["payment_method"].value_counts(), "Transactions")

with st.expander("SQL analysis: month-over-month growth"):
    st.dataframe(run_query("monthly_revenue"), width="stretch")

report_path = ROOT / "data" / "quality_report.json"
if report_path.exists():
    with st.expander("Data quality report from the ETL step"):
        st.json(json.loads(report_path.read_text()))
