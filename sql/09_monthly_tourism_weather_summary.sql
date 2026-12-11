-- Create the Summary Table
CREATE TABLE IF NOT EXISTS analytics.monthly_tourism_weather_summary (
    year INT NOT NULL,
    month INT NOT NULL,
    location_id INT REFERENCES analytics.dim_location(location_id),
    avg_temperature_c NUMERIC(5,2),
    total_precipitation_mm NUMERIC(8,2),
    avg_exchange_rate NUMERIC(8,2),
    number_of_tourists INT,
    arrivals_change_pct NUMERIC(8,2),
    PRIMARY KEY (year, month, location_id)
);

-- Insert and calculate the metrics
WITH NationalTourism AS (
    -- We aggregate tourism here to ensure it's exactly one row per month
    SELECT 
        d.year, 
        d.month, 
        SUM(f.number_of_tourists) AS total_tourists
    FROM analytics.fact_tourism_arrivals f
    JOIN analytics.dim_date d ON f.date_id = d.date_id
    GROUP BY d.year, d.month
),
BaseData AS (
    -- Join all the monthly sources together
    SELECT 
        w.year,
        w.month,
        w.location_id,
        w.avg_temperature_c,
        w.total_precipitation_mm,
        e.avg_exchange_rate,
        t.total_tourists
    FROM analytics.agg_weather_monthly w
    JOIN analytics.agg_exchange_rate_monthly e 
        ON w.year = e.year AND w.month = e.month
    JOIN NationalTourism t 
        ON w.year = t.year AND w.month = t.month
),
CalculateChange AS (
    -- Use LAG to get the previous month's tourists, and calculate percentage change
    SELECT 
        *,
        LAG(total_tourists) OVER (PARTITION BY location_id ORDER BY year, month) AS prev_tourists
    FROM BaseData
)
-- Final Insert
INSERT INTO analytics.monthly_tourism_weather_summary (
    year, month, location_id, avg_temperature_c, total_precipitation_mm, 
    avg_exchange_rate, number_of_tourists, arrivals_change_pct
)
SELECT 
    year,
    month,
    location_id,
    avg_temperature_c,
    total_precipitation_mm,
    avg_exchange_rate,
    total_tourists,
    -- ★ TASK 3: Handle divide-by-zero and first month (NULL)
    ROUND(
        CASE 
            WHEN prev_tourists IS NULL THEN NULL
            WHEN prev_tourists = 0 THEN NULL -- Prevents divide-by-zero
            ELSE ((total_tourists - prev_tourists)::numeric / prev_tourists) * 100
        END, 2
    ) AS arrivals_change_pct
FROM CalculateChange
ON CONFLICT (year, month, location_id) DO UPDATE SET
    avg_temperature_c = EXCLUDED.avg_temperature_c,
    total_precipitation_mm = EXCLUDED.total_precipitation_mm,
    avg_exchange_rate = EXCLUDED.avg_exchange_rate,
    number_of_tourists = EXCLUDED.number_of_tourists,
    arrivals_change_pct = EXCLUDED.arrivals_change_pct;