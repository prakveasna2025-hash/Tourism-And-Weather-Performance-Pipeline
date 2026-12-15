-- ==========================================================
-- Day 30 - Task 2: Weather trend
-- Source: analytics.fact_weather_daily + analytics.dim_date + analytics.dim_location
-- Grain: daily -> monthly aggregation
-- ==========================================================

-- ----------------------------------------------------------
-- Query 1: Monthly weather trend per city (temperature + rainfall)
-- ----------------------------------------------------------
SELECT
    l.city_name,
    d.year,
    d.month,
    d.month_name,
    ROUND(AVG(f.temperature_c), 2)  AS avg_temp_c,
    ROUND(SUM(f.precipitation_mm), 2) AS total_rain_mm,
    ROUND(AVG(f.humidity_pct), 1)   AS avg_humidity_pct,
    ROUND(AVG(f.wind_speed_kmh), 2) AS avg_wind_kmh
FROM analytics.fact_weather_daily f
JOIN analytics.dim_date     d ON f.date_id     = d.date_id
JOIN analytics.dim_location l ON f.location_id = l.location_id
GROUP BY l.city_name, d.year, d.month, d.month_name
ORDER BY l.city_name, d.year, d.month;


-- ----------------------------------------------------------
-- Query 2: Yearly average temperature by city (climate trend)
-- ----------------------------------------------------------
SELECT
    l.city_name,
    d.year,
    ROUND(AVG(f.temperature_c), 2)  AS yearly_avg_temp_c,
    ROUND(SUM(f.precipitation_mm), 1) AS yearly_total_rain_mm
FROM analytics.fact_weather_daily f
JOIN analytics.dim_date     d ON f.date_id     = d.date_id
JOIN analytics.dim_location l ON f.location_id = l.location_id
GROUP BY l.city_name, d.year
ORDER BY l.city_name, d.year;


-- ----------------------------------------------------------
-- Query 3: Seasonal pattern (avg temp per calendar month across all years)
-- ----------------------------------------------------------
SELECT
    d.month,
    d.month_name,
    ROUND(AVG(f.temperature_c), 2) AS avg_temp_c,
    ROUND(AVG(f.precipitation_mm), 2) AS avg_daily_rain_mm,
    ROUND(STDDEV_SAMP(f.temperature_c), 2) AS temp_stddev
FROM analytics.fact_weather_daily f
JOIN analytics.dim_date d ON f.date_id = d.date_id
GROUP BY d.month, d.month_name
ORDER BY d.month;