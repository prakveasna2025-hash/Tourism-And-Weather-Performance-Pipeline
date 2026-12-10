-- 1. Load Weather Facts
-- 1. Load Weather Facts
INSERT INTO analytics.fact_weather_daily (date_id, location_id, temperature_c, precipitation_mm, humidity_pct, wind_speed_kmh)
SELECT 
    d.date_id,
    l.location_id,
    r.temperature_2m_mean::numeric,
    r.precipitation_sum::numeric,
    r.relative_humidity_2m_mean::numeric,
    r.wind_speed_10m_max::numeric
FROM raw.weather_daily r
JOIN analytics.dim_date d ON r.time::date = d.full_date
JOIN analytics.dim_location l ON r.city = l.city_name;

-- 2. Load Exchange Rate Facts
INSERT INTO analytics.fact_exchange_rate_daily (date_id, purchase, sale, midpoint, exchange_rate)
SELECT 
    d.date_id,
    r.purchase::numeric,
    r.sale::numeric,
    r.midpoint::numeric,
    r.exchange_rate::numeric
FROM raw.exchange_rate_daily r
JOIN analytics.dim_date d ON r.date::date = d.full_date;

-- 3. Load Tourism Facts
-- We use TO_DATE to convert 'Jan' to '01', then concatenate to make '2019-01-01' to join with dim_date
INSERT INTO analytics.fact_tourism_arrivals (date_id, number_of_tourists)
SELECT 
    d.date_id,
    r.number_of_tourists::int
FROM raw.tourism_monthly r
JOIN analytics.dim_date d ON d.full_date = (r.year || '-' || TO_CHAR(TO_DATE(r.months, 'Mon'), 'MM') || '-01')::date;