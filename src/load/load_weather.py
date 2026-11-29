import os
import logging
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv
from src.extract.weather import extract_all_weather
from src.transform.validate_weather import validate_weather_data
from src.utils.validation_utils import reconcile_row_counts
load_dotenv()
logger = logging.getLogger(__name__)


def load_weather_data(validated_data: list[dict]):
    # ⚠️ DO NOT put extract_all_weather() or validate_weather_data() here!
    # The data comes from Airflow.

    # 2. Connect to Database
    conn = psycopg2.connect(
        host=os.getenv("WAREHOUSE_HOST", "postgres-warehouse"),
        port=os.getenv("WAREHOUSE_PORT", "5432"),
        dbname=os.getenv("WAREHOUSE_DB", "tourism_weather_dw"),
        user=os.getenv("WAREHOUSE_USER", "warehouse"),
        password=os.getenv("WAREHOUSE_PASS", "warehouse")
    )
    cursor = conn.cursor()

    # 3. Prepare values
    values = [
        (
            row["city"],
            row["time"],
            str(row["temperature_2m_mean"]),
            str(row["precipitation_sum"]),
            str(row["relative_humidity_2m_mean"]),
            str(row["wind_speed_10m_max"])
        ) for row in validated_data
    ]

    # 4. Upsert
    upsert_query = """
        INSERT INTO raw.weather_daily (city, time, temperature_2m_mean, precipitation_sum, relative_humidity_2m_mean, wind_speed_10m_max)
        VALUES %s
        ON CONFLICT (city, time) DO UPDATE SET
            temperature_2m_mean = EXCLUDED.temperature_2m_mean,
            precipitation_sum = EXCLUDED.precipitation_sum,
            relative_humidity_2m_mean = EXCLUDED.relative_humidity_2m_mean,
            wind_speed_10m_max = EXCLUDED.wind_speed_10m_max;
    """

    execute_values(cursor, upsert_query, values)
    conn.commit()

    # 5. Reconciliation Check
    city_name = validated_data[0]["city"]
    reconcile_row_counts(
        source_count=len(values),
        db_cursor=cursor,
        table_name="raw.weather_daily",
        where_clause="city = %s",
        params=(city_name,)
    )

    logger.info(
        f"Successfully upserted {len(values)} rows into raw.weather_daily.")

    cursor.close()
    conn.close()
