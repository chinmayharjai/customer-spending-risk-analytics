# Customer Spending & Risk Analytics

> Turning raw transaction data into business and risk insights using **advanced SQL** (CTEs, window
> functions, aggregations) queried from **PostgreSQL** into **Python/pandas**. Surfaces spending trends,
> anomalous transactions, and high-risk customer segments.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-SQL-blue)](https://www.postgresql.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

📓 **Start here:** [`notebooks/01_customer_spending_risk_analytics.ipynb`](notebooks/01_customer_spending_risk_analytics.ipynb)
— a fully-explained, **already-executed** walkthrough that renders with charts directly on GitHub
(data model → window-function SQL → outliers → risk scoring → Q&A).

---

## Table of contents
1. [The problem](#1-the-problem)
2. [Why this matters](#2-why-this-matters)
3. [The data model](#3-the-data-model)
4. [The analyses (and the SQL behind them)](#4-the-analyses-and-the-sql-behind-them)
5. [Results & insights](#5-results--insights)
6. [Project structure](#6-project-structure)
7. [Setup & installation](#7-setup--installation)
8. [How to run](#8-how-to-run)
9. [FAQ — questions an interviewer might ask](#9-faq--questions-an-interviewer-might-ask)
10. [Limitations](#10-limitations)
11. [Future work](#11-future-work)
12. [Tech stack](#12-tech-stack)

---

## 1. The problem

Banks generate millions of card and account transactions. Buried in that data are answers the business
cares about:

> *Who are our most valuable customers? Whose spending is behaving abnormally? Which customers are risky?*

This project answers those questions with **advanced SQL** run close to the data, then a thin **pandas**
layer that turns the results into plain-English insights and visualisations.

## 2. Why this matters

- **Customer value:** identify top spenders per segment for retention and cross-sell.
- **Fraud / AML:** flag anomalous transactions relative to each customer's own behaviour.
- **Risk management:** rank customers by a transparent composite risk score.
- **Behavioural insight:** category share-of-wallet informs product and marketing decisions.

The design deliberately pushes heavy aggregation **into the database** (where it scales) and uses Python
only for the final insight/visualisation layer — the pattern used in real analytics stacks.

## 3. The data model

Two tables — a classic transactional schema (see [`sql/schema.sql`](sql/schema.sql)):

**`customers`**

| Column | Meaning |
|---|---|
| `customer_id` | Unique identifier |
| `signup_date` | Account opening date |
| `age` | Customer age |
| `city` | City |
| `segment` | `retail` \| `affluent` \| `corporate` |

**`transactions`**

| Column | Meaning |
|---|---|
| `txn_id` | Unique transaction id |
| `customer_id` | FK → customers |
| `txn_date` | Transaction date |
| `amount` | Transaction amount |
| `category` | groceries, travel, dining, … |
| `channel` | pos, online, atm, upi |
| `is_flagged` | 1 if caught by fraud/AML rules |

Raw data is committed as CSVs ([`data/customers.csv`](data/customers.csv), 800 customers;
[`data/transactions.csv`](data/transactions.csv), ~97k transactions) and loaded into the database by
[`src/generate_data.py`](src/generate_data.py).

> **PostgreSQL is the primary target.** For a zero-setup run, the project falls back to a local **SQLite**
> database, so the notebook runs anywhere. All SQL constructs used (CTEs, `LAG`, `RANK`, `NTILE`, window
> `AVG`/`SUM`) work on both engines; [`src/queries.py`](src/queries.py) keeps dialect-aware variants
> because SQLite lacks `date_trunc`/`STDDEV`.

## 4. The analyses (and the SQL behind them)

The canonical PostgreSQL queries live in [`sql/analytics_queries.sql`](sql/analytics_queries.sql).

| # | Analysis | Key SQL technique |
|---|---|---|
| 1 | **Monthly spend trend** with month-over-month growth | CTE + `LAG()` window function |
| 2 | **Top 5 spenders per segment** | `RANK() OVER (PARTITION BY segment ...)` |
| 3 | **Spending outliers** (transactions >3σ from a customer's own mean) | window `AVG`/`STDDEV` + z-score |
| 4 | **High-risk customers/segments** | composite score + `NTILE(4)` bucketing |
| 5 | **Category share of wallet** | window `SUM` for percentage of total |

### How the risk score works
A transparent, tunable composite per customer:

```
risk_score = 0.5 × flagged_transaction_rate
           + 0.3 × spend_volatility (std ÷ mean) × 10
           + 0.2 × large_transaction_count
```

Customers are then bucketed into quartiles with `NTILE(4)` — quartile 4 is the highest-risk cohort.

## 5. Results & insights

Running the pipeline on the sample data produces, for example:
- **Monthly spend trends** per customer with MoM growth %.
- **Top spenders** cleanly separated by segment (corporate ≫ affluent ≫ retail).
- **~2,000 outlier transactions** flagged at |z| > 3.
- A **ranked high-risk customer list**, average risk by segment and by city, and the share of total spend
  held by the highest-risk quartile.
- **Category share of wallet** across the book.

The notebook visualises each of these and prints the business takeaways.

## 6. Project structure

```
customer-spending-risk-analytics/
├── sql/
│   ├── schema.sql                  # customers + transactions schema
│   └── analytics_queries.sql       # canonical PostgreSQL analytical queries
├── data/
│   ├── customers.csv               # raw data (800 customers)
│   └── transactions.csv            # raw data (~97k transactions)
├── notebooks/
│   └── 01_customer_spending_risk_analytics.ipynb   # explained, executed walkthrough
├── src/
│   ├── db.py                       # SQLAlchemy engine (Postgres or SQLite fallback)
│   ├── generate_data.py            # synthetic customers + transactions loader
│   ├── queries.py                  # dialect-aware query builders
│   └── run_analytics.py            # runs queries + pandas insight layer
├── requirements.txt
├── LICENSE
└── README.md
```

## 7. Setup & installation

```bash
git clone https://github.com/chinmayharjai/customer-spending-risk-analytics.git
cd customer-spending-risk-analytics
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 8. How to run

### Option A — PostgreSQL (production target)
```bash
export DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/analytics"
psql "$DATABASE_URL" -f sql/schema.sql        # optional explicit schema
cd src
python generate_data.py
python run_analytics.py
```

### Option B — zero-setup SQLite fallback
If `DATABASE_URL` is not set, a local SQLite file (`data/analytics.db`) is used automatically:
```bash
cd src
python generate_data.py
python run_analytics.py
```

Or open the notebook for the full narrative with charts:
```bash
jupyter notebook notebooks/01_customer_spending_risk_analytics.ipynb
```

## 9. FAQ — questions an interviewer might ask

**Q: Why do the heavy lifting in SQL instead of pandas?**
Window functions and aggregations run **inside the database**, close to the data, which scales to millions
of rows and avoids pulling everything into memory. Python is used only for the final, small insight layer.

**Q: What is a CTE and why use one?**
A Common Table Expression (`WITH ... AS`) is a named, readable sub-query. It lets you express the analysis
in clear steps (e.g. *aggregate per month → compute growth*) instead of deeply nested sub-queries.

**Q: What's the difference between `RANK`, `DENSE_RANK` and `ROW_NUMBER`?**
`ROW_NUMBER` always gives unique sequential numbers; `RANK` gives ties the same rank and leaves gaps;
`DENSE_RANK` gives ties the same rank with no gaps. We use `RANK` to find top spenders per segment.

**Q: How do you define an "outlier" here, and why z-scores?**
Each transaction is compared to that **customer's own** mean and standard deviation; >3σ is flagged.
Per-customer normalisation matters: a 50k transaction is an outlier for a small spender but normal for a
corporate. Z-scores are simple, explainable, and easy to defend to a risk team.

**Q: How is the risk score designed, and why those weights?**
It's a transparent weighted sum of flagged-transaction rate (0.5), spend volatility (0.3) and
large-transaction count (0.2), then bucketed with `NTILE(4)`. The weights are explainable and easy to
calibrate with the business; a more advanced version would learn them from labelled outcomes.

**Q: What does `NTILE(4)` do?**
It distributes rows into 4 roughly equal buckets ordered by the risk score — an easy way to define
quartile-based risk tiers.

**Q: PostgreSQL vs SQLite — why support both?**
PostgreSQL is the production target. SQLite is a zero-setup fallback so anyone can run the project. The
dialect-aware layer in `queries.py` handles the few differences (`date_trunc`, `STDDEV`).

**Q: How would you productionise this?**
Schedule the queries (e.g. dbt + a warehouse like BigQuery/Snowflake), materialise the customer-risk table,
add data-quality tests, and feed the risk scores into dashboards (Power BI / Tableau) and alerting.

**Q: Is this synthetic data?**
Yes — real transaction data is confidential. The generator produces realistic behaviour (segments,
seasonality, flagged transactions), so the analytics surface genuine trends, outliers and risk segments.
Point `DATABASE_URL` at a real warehouse and the same SQL runs unchanged.

## 10. Limitations

- Synthetic data: distributions are designed, so absolute figures are illustrative.
- The risk score uses hand-set weights rather than weights learned from labelled defaults/fraud.
- No scheduling/orchestration or dashboard layer in the committed code.

## 11. Future work

- Learn risk-score weights from labelled fraud/default outcomes.
- Orchestrate with **dbt** on a cloud warehouse; add data-quality tests.
- Build **Power BI / Tableau** dashboards on top of the materialised tables.
- Add time-series anomaly detection (seasonal baselines) beyond static z-scores.

## 12. Tech stack

**SQL** (PostgreSQL; SQLite fallback), **SQLAlchemy**, **Python**, **pandas/NumPy**,
**matplotlib/seaborn**, **Jupyter**.

---

*Real transaction data cannot be shared; this project uses realistic synthetic data so the full pipeline is
reproducible end-to-end. Licensed under [MIT](LICENSE).*
