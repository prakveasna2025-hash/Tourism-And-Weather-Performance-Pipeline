-- ==========================================================
-- Day 31 - Task 1: Exchange-rate trend
-- Monthly average, min, max, volatility of KHR/USD
-- ==========================================================

SELECT
    d.year,
    d.month,
    d.month_name,
    ROUND(AVG(f.exchange_rate), 2)     AS avg_official_rate,
    ROUND(MIN(f.exchange_rate), 2)     AS min_official_rate,
    ROUND(MAX(f.exchange_rate), 2)     AS max_official_rate,
    ROUND(STDDEV_SAMP(f.exchange_rate), 2) AS rate_stddev,
    ROUND(AVG(f.purchase), 2)          AS avg_purchase,
    ROUND(AVG(f.sale), 2)              AS avg_sale
FROM analytics.fact_exchange_rate_daily f
JOIN analytics.dim_date d ON f.date_id = d.date_id
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;