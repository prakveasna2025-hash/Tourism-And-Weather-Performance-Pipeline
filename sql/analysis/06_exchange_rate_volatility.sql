-- ==========================================================
-- Day 31 - Bonus: Exchange-rate volatility (annual)
-- Measures how much the market rate spread from the NBC rate
-- ==========================================================

SELECT
    d.year,
    ROUND(AVG(f.sale - f.purchase), 2)      AS avg_bid_ask_spread,
    ROUND(AVG(f.midpoint - f.exchange_rate), 2) AS avg_market_vs_official,
    ROUND(MAX(ABS(f.midpoint - f.exchange_rate)), 2) AS max_market_vs_official,
    COUNT(*) AS trading_days
FROM analytics.fact_exchange_rate_daily f
JOIN analytics.dim_date d ON f.date_id = d.date_id
GROUP BY d.year
ORDER BY d.year;