-- ==========================================================
-- Day 30 - Task 1: Arrivals trend and top months
-- Source: analytics.fact_tourism_arrivals + analytics.dim_date
-- Grain: one row per (year, month), national level
-- ==========================================================

-- Query 1: Monthly arrivals trend with Month-over-Month % change
WITH monthly_arrivals AS (
    SELECT
        d.year,
        d.month,
        d.month_name,
        SUM(f.number_of_tourists)::INT AS total_tourists
    FROM analytics.fact_tourism_arrivals f
    JOIN analytics.dim_date d
      ON f.date_id = d.date_id
    GROUP BY d.year, d.month, d.month_name
),
trend AS (
    SELECT
        year,
        month,
        month_name,
        total_tourists,
        LAG(total_tourists) OVER (ORDER BY year, month) AS prev_month_tourists,
        CASE
            WHEN LAG(total_tourists) OVER (ORDER BY year, month) IS NULL THEN NULL
            WHEN LAG(total_tourists) OVER (ORDER BY year, month) = 0   THEN NULL
            ELSE ROUND(
                (total_tourists - LAG(total_tourists) OVER (ORDER BY year, month))::NUMERIC
                / LAG(total_tourists) OVER (ORDER BY year, month) * 100,
                2
            )
        END AS mom_change_pct
    FROM monthly_arrivals
)
SELECT
    year,
    month,
    month_name,
    total_tourists,
    prev_month_tourists,
    mom_change_pct
FROM trend
ORDER BY year, month;


-- Query 2: Top 10 highest-arrival months (2019-2023)
WITH monthly_arrivals AS (
    SELECT
        d.year,
        d.month,
        d.month_name,
        SUM(f.number_of_tourists)::INT AS total_tourists
    FROM analytics.fact_tourism_arrivals f
    JOIN analytics.dim_date d
      ON f.date_id = d.date_id
    GROUP BY d.year, d.month, d.month_name
),
ranked AS (
    SELECT
        year,
        month,
        month_name,
        total_tourists,
        RANK() OVER (ORDER BY total_tourists DESC) AS arrivals_rank
    FROM monthly_arrivals
)
SELECT
    arrivals_rank,
    year,
    month_name,
    total_tourists
FROM ranked
WHERE arrivals_rank <= 10
ORDER BY arrivals_rank, year, month;