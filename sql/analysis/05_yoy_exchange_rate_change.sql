-- ==========================================================
-- Day 31 - Task 2b: Year-over-Year (YoY) change in exchange rate
-- ==========================================================

WITH monthly AS (
    SELECT
        d.year,
        d.month,
        ROUND(AVG(f.exchange_rate), 2) AS avg_rate
    FROM analytics.fact_exchange_rate_daily f
    JOIN analytics.dim_date d ON f.date_id = d.date_id
    GROUP BY d.year, d.month
),
with_prev_year AS (
    SELECT
        year,
        month,
        avg_rate,
        LAG(avg_rate, 12) OVER (ORDER BY year, month) AS prev_year_avg_rate
    FROM monthly
)
SELECT
    year,
    month,
    avg_rate,
    prev_year_avg_rate,
    CASE
        WHEN prev_year_avg_rate IS NULL THEN NULL
        WHEN prev_year_avg_rate = 0    THEN NULL
        ELSE ROUND(
            (avg_rate - prev_year_avg_rate)::NUMERIC
            / prev_year_avg_rate * 100,
            2
        )
    END AS yoy_change_pct
FROM with_prev_year
ORDER BY year, month;