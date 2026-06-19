"""
Analytical queries used by the Python workflow.

The canonical PostgreSQL versions live in `sql/analytics_queries.sql`. Here we
keep dialect-aware variants so the same analysis runs on PostgreSQL *or* the
SQLite fallback (SQLite lacks `date_trunc`/`stddev`, which we substitute).
"""
from __future__ import annotations


def _month_expr(pg: bool) -> str:
    return "date_trunc('month', txn_date)" if pg else "strftime('%Y-%m', txn_date)"


def _stddev(pg: bool, col: str) -> str:
    # SQLite has no STDDEV; emulate population stddev with the algebraic identity.
    if pg:
        return f"STDDEV({col})"
    return (f"SQRT(AVG({col}*{col}) - AVG({col})*AVG({col}))")


def monthly_trend(pg: bool) -> str:
    m = _month_expr(pg)
    return f"""
    WITH monthly AS (
        SELECT customer_id, {m} AS month,
               SUM(amount) AS monthly_spend, COUNT(*) AS txn_count
        FROM transactions GROUP BY customer_id, {m}
    )
    SELECT customer_id, month, monthly_spend, txn_count,
           LAG(monthly_spend) OVER (PARTITION BY customer_id ORDER BY month) AS prev_spend,
           ROUND(100.0 * (monthly_spend -
               LAG(monthly_spend) OVER (PARTITION BY customer_id ORDER BY month))
               / NULLIF(LAG(monthly_spend)
               OVER (PARTITION BY customer_id ORDER BY month), 0), 2) AS mom_growth_pct
    FROM monthly
    ORDER BY customer_id, month
    """


def top_spenders_per_segment() -> str:
    return """
    WITH cust_spend AS (
        SELECT c.customer_id, c.segment, SUM(t.amount) AS total_spend
        FROM customers c JOIN transactions t ON t.customer_id = c.customer_id
        GROUP BY c.customer_id, c.segment
    )
    SELECT * FROM (
        SELECT customer_id, segment, total_spend,
               RANK() OVER (PARTITION BY segment ORDER BY total_spend DESC) AS spend_rank
        FROM cust_spend
    ) r
    WHERE spend_rank <= 5
    ORDER BY segment, spend_rank
    """


def spending_outliers(pg: bool) -> str:
    if pg:
        # PostgreSQL supports STDDEV as a window function directly.
        return """
        WITH stats AS (
            SELECT customer_id, amount,
                   AVG(amount)    OVER (PARTITION BY customer_id) AS cust_avg,
                   STDDEV(amount) OVER (PARTITION BY customer_id) AS cust_std
            FROM transactions
        )
        SELECT customer_id, amount, ROUND(cust_avg, 2) AS cust_avg,
               ROUND((amount - cust_avg) / NULLIF(cust_std, 0), 2) AS z_score
        FROM stats
        WHERE cust_std IS NOT NULL
          AND ABS((amount - cust_avg) / NULLIF(cust_std, 0)) > 3
        ORDER BY z_score DESC
        """
    # SQLite: SQRT cannot be a window function, so compute E[x] and E[x^2] as
    # window aggregates first, then derive the std (and z-score) in an outer pass.
    return """
    WITH moments AS (
        SELECT customer_id, amount,
               AVG(amount)          OVER (PARTITION BY customer_id) AS cust_avg,
               AVG(amount * amount) OVER (PARTITION BY customer_id) AS cust_avg_sq
        FROM transactions
    ),
    stats AS (
        SELECT customer_id, amount, cust_avg,
               SQRT(MAX(cust_avg_sq - cust_avg * cust_avg, 0)) AS cust_std
        FROM moments
    )
    SELECT customer_id, amount, ROUND(cust_avg, 2) AS cust_avg,
           ROUND((amount - cust_avg) / NULLIF(cust_std, 0), 2) AS z_score
    FROM stats
    WHERE cust_std > 0
      AND ABS((amount - cust_avg) / NULLIF(cust_std, 0)) > 3
    ORDER BY z_score DESC
    """


def high_risk_segments(pg: bool) -> str:
    std = _stddev(pg, "amount")
    return f"""
    WITH per_customer AS (
        SELECT customer_id, COUNT(*) AS txn_count, SUM(amount) AS total_spend,
               AVG(amount) AS avg_amount, {std} AS std_amount,
               SUM(is_flagged) AS flagged_count,
               SUM(CASE WHEN amount > 50000 THEN 1 ELSE 0 END) AS large_txns
        FROM transactions GROUP BY customer_id
    ),
    scored AS (
        SELECT pc.*, c.segment, c.city,
               ROUND(100.0 * flagged_count / NULLIF(txn_count, 0), 2) AS flagged_pct,
               ROUND(std_amount / NULLIF(avg_amount, 0), 2) AS volatility
        FROM per_customer pc JOIN customers c ON c.customer_id = pc.customer_id
    )
    SELECT customer_id, segment, city, txn_count,
           ROUND(total_spend, 2) AS total_spend, flagged_pct, volatility, large_txns,
           ROUND(0.5 * COALESCE(flagged_pct,0)
               + 0.3 * COALESCE(volatility,0) * 10
               + 0.2 * large_txns, 2) AS risk_score,
           NTILE(4) OVER (ORDER BY 0.5 * COALESCE(flagged_pct,0)
               + 0.3 * COALESCE(volatility,0) * 10
               + 0.2 * large_txns) AS risk_quartile
    FROM scored
    ORDER BY risk_score DESC
    """


def category_share_of_wallet() -> str:
    return """
    SELECT customer_id, category, SUM(amount) AS category_spend,
           ROUND(100.0 * SUM(amount)
               / SUM(SUM(amount)) OVER (PARTITION BY customer_id), 2) AS pct_of_wallet
    FROM transactions
    GROUP BY customer_id, category
    ORDER BY customer_id, pct_of_wallet DESC
    """
