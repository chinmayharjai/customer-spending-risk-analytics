# Customer Spending & Risk Analytics

End-to-end customer spending analysis: transactional data is queried from
**PostgreSQL** and integrated into **Python** workflows. Advanced SQL constructs
— **CTEs, window functions and aggregations** — identify trends, outliers and
high-risk customer segments, and the outputs are translated into interpretable
insights to support business and risk decision-making.

📓 **Start here:** [`notebooks/01_customer_spending_risk_analytics.ipynb`](notebooks/01_customer_spending_risk_analytics.ipynb)
— a fully-explained, executed walkthrough (data model → window-function SQL → outliers → risk scoring →
Q&A) that renders with charts directly on GitHub.

## What it does
- **Monthly spend trend** with month-over-month growth (`LAG` window function).
- **Top spenders per segment** (`RANK` over aggregated spend).
- **Spending outliers** via per-customer z-scores (window `AVG`/`STDDEV`).
- **High-risk customer segments** — composite risk score from flagged-txn rate,
  spend volatility and large-txn exposure, bucketed with `NTILE`.
- **Category share of wallet** (window `SUM` for percentage of total).
- **Python insight layer** — pandas aggregates the SQL output into business
  takeaways (risk by segment/city, high-risk quartile contribution, etc.).

## Project structure
```
customer-spending-risk-analytics/
├── sql/
│   ├── schema.sql              # customers + transactions schema
│   └── analytics_queries.sql   # canonical PostgreSQL analytical queries
├── src/
│   ├── db.py                   # SQLAlchemy engine (Postgres or SQLite fallback)
│   ├── generate_data.py        # synthetic customers + transactions loader
│   ├── queries.py              # dialect-aware query builders
│   └── run_analytics.py        # runs queries + pandas insight layer
└── requirements.txt
```

## Setup
```bash
pip install -r requirements.txt
```

## Run

### Option A — PostgreSQL (as in the project)
```bash
# create a database, then point the app at it:
export DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/analytics"
psql "$DATABASE_URL" -f sql/schema.sql        # optional: explicit schema
cd src
python generate_data.py
python run_analytics.py
```

### Option B — zero-setup SQLite fallback
If `DATABASE_URL` is not set, the app uses a local SQLite file
(`data/analytics.db`) so it runs with no server:
```bash
cd src
python generate_data.py
python run_analytics.py
```

> The canonical queries in `sql/analytics_queries.sql` are written for
> PostgreSQL. `src/queries.py` provides dialect-aware variants so the same
> analysis also runs on SQLite (which lacks `date_trunc`/`stddev`).
