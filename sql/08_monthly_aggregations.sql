-- ==============================================================================
-- 1. MONTHLY WEATHER AGGREGATION
-- ==============================================================================
CREATE TABLE IF NOT EXISTS analytics.agg_weather_monthly (
    year INT,
    month INT,
    location_id INT REFERENCES analytics.dim_location(location_id),
    avg_temperature_c NUMERIC(5,2),
    total_precipitation_mm NUMERIC(8,2),
    PRIMARY KEY (year, month, location_id)
);

-- Insert aggregated weather data
INSERT INTO analytics.agg_weather_monthly (year, month, location_id, avg_temperature_c, total_precipitation_mm)
SELECT 
    d.year,
    d.month,
    f.location_id,
    ROUND(AVG(f.temperature_c), 2) AS avg_temperature_c,
    ROUND(SUM(f.precipitation_mm), 2) AS total_precipitation_mm
FROM analytics.fact_weather_daily f
JOIN analytics.dim_date d ON f.date_id = d.date_id
GROUP BY d.year, d.month, f.location_id
ON CONFLICT (year, month, location_id) DO UPDATE SET
    avg_temperature_c = EXCLUDED.avg_temperature_c,
    total_precipitation_mm = EXCLUDED.total_precipitation_mm;


-- ==============================================================================
-- 2. MONTHLY EXCHANGE RATE AGGREGATION
-- ==============================================================================
CREATE TABLE IF NOT EXISTS analytics.agg_exchange_rate_monthly (
    year INT,
    month INT,
    avg_exchange_rate NUMERIC(8,2),
    PRIMARY KEY (year, month)
);

-- Insert aggregated exchange rate data
INSERT INTO analytics.agg_exchange_rate_monthly (year, month, avg_exchange_rate)
SELECT 
    d.year,
    d.month,
    ROUND(AVG(f.exchange_rate), 2) AS avg_exchange_rate
FROM analytics.fact_exchange_rate_daily f
JOIN analytics.dim_date d ON f.date_id = d.date_id
GROUP BY d.year, d.month
ON CONFLICT (year, month) DO UPDATE SET
    avg_exchange_rate = EXCLUDED.avg_exchange_rate;