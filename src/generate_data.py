"""
Generate synthetic customers + transactions and load them into the database.

Creates realistic spend behaviour across segments, seasonality, multiple
categories/channels, and a small fraction of flagged (risky) transactions so the
analytics queries have outliers and high-risk segments to surface.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from db import get_engine

RNG = np.random.default_rng(7)

CITIES = ["Mumbai", "Delhi", "Bengaluru", "Pune", "Chennai", "Hyderabad"]
SEGMENTS = ["retail", "affluent", "corporate"]
CATEGORIES = ["groceries", "travel", "dining", "shopping", "utilities",
              "fuel", "healthcare", "entertainment"]
CHANNELS = ["pos", "online", "atm", "upi"]


def make_customers(n: int = 800) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "customer_id": np.arange(1, n + 1),
            "signup_date": pd.to_datetime("2021-01-01")
            + pd.to_timedelta(RNG.integers(0, 1200, n), unit="D"),
            "age": RNG.integers(21, 68, n),
            "city": RNG.choice(CITIES, n),
            "segment": RNG.choice(SEGMENTS, n, p=[0.7, 0.22, 0.08]),
        }
    )


def make_transactions(customers: pd.DataFrame) -> pd.DataFrame:
    rows = []
    txn_id = 1
    seg_scale = {"retail": 1.0, "affluent": 3.0, "corporate": 8.0}

    for _, c in customers.iterrows():
        n_txn = RNG.integers(40, 200)
        base = seg_scale[c.segment]
        dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(
            RNG.integers(0, 540, n_txn), unit="D"
        )
        for d in dates:
            amount = float(np.round(RNG.lognormal(7.0, 0.8) * base, 2))
            flagged = int(RNG.uniform() < 0.004 or amount > 200000 * base / 8)
            rows.append(
                (
                    txn_id,
                    int(c.customer_id),
                    d.date(),
                    amount,
                    RNG.choice(CATEGORIES),
                    RNG.choice(CHANNELS),
                    flagged,
                )
            )
            txn_id += 1

    return pd.DataFrame(
        rows,
        columns=[
            "txn_id", "customer_id", "txn_date", "amount",
            "category", "channel", "is_flagged",
        ],
    )


def main():
    import os

    engine = get_engine()
    customers = make_customers()
    transactions = make_transactions(customers)

    customers.to_sql("customers", engine, if_exists="replace", index=False)
    transactions.to_sql("transactions", engine, if_exists="replace", index=False)

    # Also persist the raw data as CSV so the dataset is browsable in the repo.
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    os.makedirs(data_dir, exist_ok=True)
    customers.to_csv(os.path.join(data_dir, "customers.csv"), index=False)
    transactions.to_csv(os.path.join(data_dir, "transactions.csv"), index=False)

    print(f"Loaded {len(customers):,} customers and {len(transactions):,} "
          f"transactions into {engine.url}")
    print(f"Raw CSVs written to {os.path.abspath(data_dir)}")
    print(f"Flagged transactions: {transactions.is_flagged.sum():,}")


if __name__ == "__main__":
    main()
