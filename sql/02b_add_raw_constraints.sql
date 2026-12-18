ALTER TABLE raw.exchange_rate_daily DROP CONSTRAINT IF EXISTS unique_exchange_date;
ALTER TABLE raw.exchange_rate_daily ADD CONSTRAINT unique_exchange_date UNIQUE (date);

ALTER TABLE raw.tourism_monthly DROP CONSTRAINT IF EXISTS unique_tourism_year_month;
ALTER TABLE raw.tourism_monthly ADD CONSTRAINT unique_tourism_year_month UNIQUE (year, months);

ALTER TABLE raw.weather_daily DROP CONSTRAINT IF EXISTS unique_weather_city_time;
ALTER TABLE raw.weather_daily ADD CONSTRAINT unique_weather_city_time UNIQUE (city, time);
