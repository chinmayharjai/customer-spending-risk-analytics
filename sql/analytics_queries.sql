-- =============================================================================
-- Customer Spending & Risk Analytics — analytical SQL
-- Demonstrates CTEs, window functions and aggregations to surface trends,
-- outliers and high-risk customer segments.
-- =============================================================================


-- 1) MONTHLY SPEND TREND PER CUSTOMER with month-over-month growth
--    (CTE + LAG window function)
WITH monthly AS (
    SELECT
        customer_id,
        date_trunc('month', txn_date)         AS month,
        SUM(amount)                           AS monthly_spend,
        COUNT(*)                              AS txn_count
    FROM transactions
    GROUP BY customer_id, date_trunc('month', txn_date)
)
SELECT
    customer_id,
    month,
    monthly_spend,
    txn_count,
    LAG(monthly_spend) OVER (PARTITION BY customer_id ORDER BY month) AS prev_spend,
    ROUND(
        100.0 * (monthly_spend - LAG(monthly_spend)
            OVER (PARTITION BY customer_id ORDER BY month))
        / NULLIF(LAG(monthly_spend)
            OVER (PARTITION BY customer_id ORDER BY month), 0), 2
    ) AS mom_growth_pct
FROM monthly
ORDER BY customer_id, month;


-- 2) TOP SPENDERS PER SEGMENT (RANK window function over aggregation)
WITH cust_spend AS (
    SELECT
        c.customer_id,
        c.segment,
        SUM(t.amount) AS total_spend
    FROM customers c
    JOIN transactions t ON t.customer_id = c.customer_id
    GROUP BY c.customer_id, c.segment
)
SELECT *
FROM (
    SELECT
        customer_id,
        segment,
        total_spend,
        RANK() OVER (PARTITION BY segment ORDER BY total_spend DESC) AS spend_rank
    FROM cust_spend
) ranked
WHERE spend_rank <= 5
ORDER BY segment, spend_rank;


-- 3) SPENDING OUTLIERS via z-score (aggregation + window AVG/STDDEV)
WITH stats AS (
    SELECT
        customer_id,
        amount,
        AVG(amount)    OVER (PARTITION BY customer_id) AS cust_avg,
        STDDEV(amount) OVER (PARTITION BY customer_id) AS cust_std
    FROM transactions
)
SELECT
    customer_id,
    amount,
    ROUND(cust_avg, 2)                                  AS cust_avg,
    ROUND((amount - cust_avg) / NULLIF(cust_std, 0), 2) AS z_score
FROM stats
WHERE cust_std IS NOT NULL
  AND ABS((amount - cust_avg) / NULLIF(cust_std, 0)) > 3
ORDER BY z_score DESC;


-- 4) HIGH-RISK CUSTOMER SEGMENTS
--    Combine flagged-transaction rate, spend volatility and large-txn exposure
WITH per_customer AS (
    SELECT
        customer_id,
        COUNT(*)                                        AS txn_count,
        SUM(amount)                                     AS total_spend,
        AVG(amount)                                     AS avg_amount,
        STDDEV(amount)                                  AS std_amount,
        SUM(is_flagged)                                 AS flagged_count,
        SUM(CASE WHEN amount > 50000 THEN 1 ELSE 0 END) AS large_txns
    FROM transactions
    GROUP BY customer_id
),
scored AS (
    SELECT
        pc.*,
        c.segment,
        c.city,
        ROUND(100.0 * flagged_count / NULLIF(txn_count, 0), 2) AS flagged_pct,
        ROUND(std_amount / NULLIF(avg_amount, 0), 2)           AS volatility
    FROM per_customer pc
    JOIN customers c ON c.customer_id = pc.customer_id
)
SELECT
    customer_id,
    segment,
    city,
    txn_count,
    ROUND(total_spend, 2) AS total_spend,
    flagged_pct,
    volatility,
    large_txns,
    -- composite risk score
    ROUND(
        0.5 * COALESCE(flagged_pct, 0)
      + 0.3 * COALESCE(volatility, 0) * 10
      + 0.2 * large_txns, 2
    ) AS risk_score,
    NTILE(4) OVER (ORDER BY
        0.5 * COALESCE(flagged_pct, 0)
      + 0.3 * COALESCE(volatility, 0) * 10
      + 0.2 * large_txns
    ) AS risk_quartile
FROM scored
ORDER BY risk_score DESC;


-- 5) CATEGORY SHARE OF WALLET per customer (aggregation + window SUM)
SELECT
    customer_id,
    category,
    SUM(amount) AS category_spend,
    ROUND(
        100.0 * SUM(amount)
        / SUM(SUM(amount)) OVER (PARTITION BY customer_id), 2
    ) AS pct_of_wallet
FROM transactions
GROUP BY customer_id, category
ORDER BY customer_id, pct_of_wallet DESC;
