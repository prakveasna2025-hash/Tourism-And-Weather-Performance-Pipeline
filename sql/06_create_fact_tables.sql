-- 1. Fact: Weather Daily
CREATE TABLE IF NOT EXISTS analytics.fact_weather_daily (
    fact_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES analytics.dim_date(date_id),
    location_id INT REFERENCES analytics.dim_location(location_id),
    temperature_c NUMERIC(5,2),
    precipitation_mm NUMERIC(6,2),
    humidity_pct INT,
    wind_speed_kmh NUMERIC(5,2)
);

-- 2. Fact: Exchange Rate Daily
CREATE TABLE IF NOT EXISTS analytics.fact_exchange_rate_daily (
    fact_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES analytics.dim_date(date_id),
    purchase NUMERIC(8,2),
    sale NUMERIC(8,2),
    midpoint NUMERIC(8,2),
    exchange_rate NUMERIC(8,2)
);

-- 3. Fact: Tourism Arrivals (Monthly)
-- Note: No location_id here because the MOT data is national (Country level).
CREATE TABLE IF NOT EXISTS analytics.fact_tourism_arrivals (
    fact_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES analytics.dim_date(date_id),
    number_of_tourists INT
);