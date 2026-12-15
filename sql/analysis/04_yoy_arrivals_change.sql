-- ==========================================================
-- Day 31 - Task 2a: Year-over-Year (YoY) change in arrivals
-- Same month vs. same month last year (removes seasonality)
-- Assumes no missing months (verified by Day 29 completeness test)
-- ==========================================================

WITH monthly AS (
    SELECT
        d.year,
        d.month,
        SUM(f.number_of_tourists)::INT AS total_tourists
    FROM analytics.fact_tourism_arrivals f
    JOIN analytics.dim_date d ON f.date_id = d.date_id
    GROUP BY d.year, d.month
),
with_prev_year AS (
    SELECT
        year,
        month,
        total_tourists,
        LAG(total_tourists, 12) OVER (ORDER BY year, month) AS prev_year_tourists
    FROM monthly
)
SELECT
    year,
    month,
    total_tourists,
    prev_year_tourists,
    CASE
        WHEN prev_year_tourists IS NULL THEN NULL
        WHEN prev_year_tourists = 0    THEN NULL
        ELSE ROUND(
            (total_tourists - prev_year_tourists)::NUMERIC
            / prev_year_tourists * 100,
            2
        )
    END AS yoy_change_pct
FROM with_prev_year
ORDER BY year, month;