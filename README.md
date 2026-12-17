# Sales Data Pipeline & Dashboard

An end-to-end data project for a fictional 5-outlet kopitiam chain in Penang:
messy monthly POS exports → Python ETL → SQLite database → SQL analysis →
interactive Streamlit dashboard.

![CI](https://github.com/Loshni/sales-data-pipeline/actions/workflows/ci.yml/badge.svg)

![Dashboard](docs/dashboard.png)

## What it does

| Step | File | What happens |
|---|---|---|
| Raw data | `data/generate_raw.py` | Creates 20,500 synthetic transactions across 12 monthly CSVs, with real-world problems: duplicates, missing values, 3 date formats, inconsistent product names, prices stored as text, negative quantities |
| Extract + Transform | `etl/pipeline.py` | Cleans and validates the data and writes a data-quality report |
| Load | `etl/pipeline.py` | Builds a star schema in SQLite: `fact_sales`, `dim_product`, `dim_outlet` |
| Analyse | `sql/queries.sql` | 5 business questions answered with SQL (CTEs, joins, window functions `LAG`, `RANK`, `PARTITION BY`) |
| Visualise | `dashboard/app.py` | Streamlit dashboard with KPI cards, outlet and category filters, and charts |
| Test | `tests/` | pytest checks for the cleaning rules; GitHub Actions runs everything on each push |

## Data quality results

| Issue | Rows |
|---|---|
| Raw rows | 20,500 |
| Duplicates removed | 500 |
| Missing quantity | 300 |
| Negative quantity | 60 |
| Missing outlet | 150 |
| **Clean rows loaded** | **19,490 (4.9% removed)** |

A unit test caught a real bug while I was building this: letting pandas guess
mixed date formats with `dayfirst=True` silently turned `2025-03-01` into
3 January. The pipeline now tries each known format explicitly.

## Findings

- George Town brings in the most revenue (about 32% of the total).
- Weekend baskets are about 31% bigger than weekday baskets (RM 23.13 vs RM 17.66).
- Nasi Lemak is the biggest earner (21% of revenue), while Teh Tarik sells the most units.
- E-wallets are the most used payment method at every outlet (about 40%).

## Run it

```bash
pip install -r requirements.txt
python data/generate_raw.py      # create messy raw files
python etl/pipeline.py           # clean + load into data/sales.db
python etl/queries.py            # print the SQL analysis
streamlit run dashboard/app.py   # open the dashboard at http://localhost:8501
pytest -q tests
```

## Tech

Python, Pandas, SQL (SQLite), Streamlit, pytest, GitHub Actions

## Next steps

- Load into PostgreSQL instead of SQLite
- Schedule the pipeline to run daily
- Rebuild the dashboard in Power BI
