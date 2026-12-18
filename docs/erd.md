# Entity Relationship Diagram

Mermaid is a text-based diagram format — GitHub renders it automatically.

```mermaid
erDiagram
    dim_date {
        int date_id PK
        date full_date
        int year
        int quarter
        int month
        text month_name
        int day_of_month
        int day_of_week
        text day_name
        boolean is_weekend
    }
    dim_location {
        int location_id PK
        text city_name
        text region
        numeric latitude
        numeric longitude
    }
    fact_weather_daily {
        int fact_id PK
        int date_id FK
        int location_id FK
        numeric temperature_c
        numeric precipitation_mm
        int humidity_pct
        numeric wind_speed_kmh
    }
    fact_exchange_rate_daily {
        int fact_id PK
        int date_id FK
        numeric purchase
        numeric sale
        numeric midpoint
        numeric exchange_rate
    }
    fact_tourism_arrivals {
        int fact_id PK
        int date_id FK
        int number_of_tourists
    }
    agg_weather_monthly {
        int year PK
        int month PK
        int location_id PK, FK
        numeric avg_temperature_c
        numeric total_precipitation_mm
    }
    agg_exchange_rate_monthly {
        int year PK
        int month PK
        numeric avg_exchange_rate
    }
    monthly_tourism_weather_summary {
        int year PK
        int month PK
        int location_id PK, FK
        numeric avg_temperature_c
        numeric total_precipitation_mm
        numeric avg_exchange_rate
        int number_of_tourists
        numeric arrivals_change_pct
    }
    pipeline_runs {
        int run_id PK
        text dag_run_id
        text pipeline_name
        text status
        int rows_loaded
        text error_message
        timestamp start_time
        timestamp end_time
    }

    dim_date ||--o{ fact_weather_daily : date_id
    dim_location ||--o{ fact_weather_daily : location_id
    dim_date ||--o{ fact_exchange_rate_daily : date_id
    dim_date ||--o{ fact_tourism_arrivals : date_id
    dim_location ||--o{ agg_weather_monthly : location_id
    dim_location ||--o{ monthly_tourism_weather_summary : location_id