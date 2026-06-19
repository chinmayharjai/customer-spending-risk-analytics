"""
End-to-end customer spending & risk analytics.

Queries transactional data from the database (PostgreSQL, or SQLite fallback),
runs the advanced-SQL analyses, integrates results into pandas workflows, and
translates them into interpretable insights for business & risk decision-making.

Usage:
    cd src
    python generate_data.py     # load data first (once)
    python run_analytics.py
"""
from __future__ import annotations

import pandas as pd

import queries as Q
from db import get_engine, is_postgres

pd.set_option("display.width", 140)
pd.set_option("display.max_columns", 20)


def run(engine, sql: str) -> pd.DataFrame:
    return pd.read_sql(sql, engine)


def main():
    engine = get_engine()
    pg = is_postgres(engine)
    print(f"Connected to {engine.dialect.name} ({engine.url})\n")

    # 1) Monthly spend trend (+ MoM growth)
    trend = run(engine, Q.monthly_trend(pg))
    print("=" * 70)
    print("MONTHLY SPEND TREND (sample)")
    print(trend.head(8).to_string(index=False))

    # 2) Top spenders per segment
    top = run(engine, Q.top_spenders_per_segment())
    print("\n" + "=" * 70)
    print("TOP 5 SPENDERS PER SEGMENT")
    print(top.to_string(index=False))

    # 3) Spending outliers (z-score > 3)
    outliers = run(engine, Q.spending_outliers(pg))
    print("\n" + "=" * 70)
    print(f"SPENDING OUTLIERS (|z| > 3): {len(outliers):,} transactions")
    print(outliers.head(10).to_string(index=False))

    # 4) High-risk customers / segments
    risk = run(engine, Q.high_risk_segments(pg))
    print("\n" + "=" * 70)
    print("HIGH-RISK CUSTOMERS (top 10 by composite risk score)")
    print(risk.head(10).to_string(index=False))

    # ---- Translate into interpretable insights (pandas integration) ----
    print("\n" + "=" * 70)
    print("INSIGHTS FOR BUSINESS & RISK")
    seg_risk = (
        risk.groupby("segment")["risk_score"].mean().sort_values(ascending=False)
    )
    print("\nAverage risk score by segment:")
    print(seg_risk.round(2).to_string())

    high_q = risk[risk["risk_quartile"] == 4]
    print(f"\nHighest-risk quartile: {len(high_q):,} customers "
          f"({len(high_q)/len(risk):.0%} of base), "
          f"contributing {high_q['total_spend'].sum():,.0f} in spend.")

    top_city = (
        risk.groupby("city")["risk_score"].mean().sort_values(ascending=False).head(1)
    )
    print(f"Highest-risk city (avg score): {top_city.index[0]} "
          f"({top_city.iloc[0]:.2f})")

    # 5) Category share of wallet
    sow = run(engine, Q.category_share_of_wallet())
    overall = (
        sow.groupby("category")["category_spend"].sum().sort_values(ascending=False)
    )
    print("\nOverall category share of total spend:")
    share = (overall / overall.sum() * 100).round(1)
    print(share.to_string())


if __name__ == "__main__":
    main()
