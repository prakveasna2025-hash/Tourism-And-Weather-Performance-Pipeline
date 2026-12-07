import time
import json
import logging
import os
from datetime import datetime, timedelta
from airflow.decorators import dag, task
from airflow.providers.postgres.hooks.postgres import PostgresHook

# Import our custom code from src/
from src.extract.tourism import extract_tourism_data
from src.extract.weather import extract_weather_city
from src.extract.exchange_rate import extract_exchange_rate

from src.transform.validate_tourism import validate_tourism_data
from src.transform.validate_weather import validate_weather_data

from src.load.load_tourism import load_tourism_data
from src.load.load_weather import load_weather_data
from src.load.load_exchange_rate import load_exchange_rate
from src.utils.db_utils import get_latest_loaded_date

logger = logging.getLogger(__name__)

CITY_CONFIGS = [
    {"name": "Phnom Penh", "lat": 11.5564, "lon": 104.9282},
    {"name": "Siem Reap", "lat": 13.3671, "lon": 103.8448},
    {"name": "Sihanoukville", "lat": 10.6253, "lon": 103.5234}
]

default_args = {
    "owner": "data_team",
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=15)
}


@dag(
    dag_id="cambodia_tourism_weather_pipeline",
    default_args=default_args,
    start_date=datetime(2019, 1, 1),
    schedule="0 0 5 * *",
    catchup=True,
    max_active_runs=1,
    tags=["tourism", "weather", "exchange", "master_pipeline"]
)
def cambodia_pipeline():

    # --- 1. PARALLEL EXTRACT TASKS ---
    @task
    def extract_tourism(**context):
        start_time = time.time()

        # Watermark: get the max year, convert to Jan 1st of that year
        start_date_db = get_latest_loaded_date("raw.tourism_monthly", "year")
        if start_date_db == "2019-01-01":
            start_date = "2019-01-01"
        else:
            start_date = f"{start_date_db}-01-01"

        end_date = context["data_interval_end"].strftime('%Y-%m-%d')

        logger.info(f"Extracting Tourism data ({start_date} to {end_date})")
        data = extract_tourism_data(start_date, end_date)

        file_path = f"/opt/airflow/data/raw/tourism_{start_date}.json"
        with open(file_path, 'w') as f:
            json.dump(data, f, default=str)

        duration = round(time.time() - start_time, 2)
        logger.info(
            f"SUCCESS: Extracted {len(data)} rows in {duration} seconds.")
        return {"file_path": file_path, "row_count": len(data), "start_date": start_date, "end_date": end_date}

    @task
    def extract_weather(city_config: dict, **context):
        start_time = time.time()

        # Watermark: get the max date from weather table
        start_date = get_latest_loaded_date("raw.weather_daily", "time")
        end_date = context["data_interval_end"].strftime('%Y-%m-%d')

        logger.info(
            f"Extracting Weather for {city_config['name']} ({start_date} to {end_date})")
        data = extract_weather_city(
            city_config["name"], city_config["lat"], city_config["lon"], start_date, end_date
        )

        file_path = f"/opt/airflow/data/raw/weather_{city_config['name']}_{start_date}.json"
        with open(file_path, 'w') as f:
            json.dump(data, f, default=str)

        duration = round(time.time() - start_time, 2)
        logger.info(
            f"SUCCESS: Extracted {len(data)} rows for {city_config['name']} in {duration} seconds.")
        return {"file_path": file_path, "row_count": len(data), "start_date": start_date, "end_date": end_date}

    @task
    def extract_exchange(**context):
        start_time = time.time()

        # Watermark: get the max date from exchange table
        start_date = get_latest_loaded_date("raw.exchange_rate_daily", "date")
        end_date = context["data_interval_end"].strftime('%Y-%m-%d')

        logger.info(f"Extracting Exchange Rate ({start_date} to {end_date})")
        data = extract_exchange_rate(start_date, end_date)

        file_path = f"/opt/airflow/data/raw/exchange_{start_date}.json"
        with open(file_path, 'w') as f:
            json.dump(data, f, default=str)

        duration = round(time.time() - start_time, 2)
        logger.info(
            f"SUCCESS: Extracted {len(data)} rows in {duration} seconds.")
        return {"file_path": file_path, "row_count": len(data), "start_date": start_date, "end_date": end_date}

    tourism_meta = extract_tourism()
    weather_meta = extract_weather.expand(city_config=CITY_CONFIGS)
    exchange_meta = extract_exchange()

    # --- 2. VALIDATION & LOAD (Depends on all extracts) ---
    @task
    def validate_and_load(tourism_meta: dict, weather_meta: list, exchange_meta: dict, **context):
        logger.info("Starting Validation and Load phase...")

        total_rows = 0

        # 1. Load Tourism (Only if there is data)
        with open(tourism_meta["file_path"], 'r') as f:
            tourism_data = json.load(f)

        if len(tourism_data) > 0:
            valid_tourism = validate_tourism_data(tourism_data)
            load_tourism_data(valid_tourism)
            total_rows += len(valid_tourism)
        else:
            logger.info("No new tourism data to load.")

        # 2. Load Weather
        total_weather_rows = 0
        for meta in weather_meta:
            with open(meta["file_path"], 'r') as f:
                weather_data = json.load(f)

            if len(weather_data) > 0:
                valid_weather = validate_weather_data(weather_data)
                load_weather_data(valid_weather)
                total_weather_rows += len(valid_weather)
            else:
                logger.info(
                    f"No new weather data to load for {meta['file_path']}.")

        # 3. Load Exchange Rate
        with open(exchange_meta["file_path"], 'r') as f:
            exchange_data = json.load(f)

        if len(exchange_data) > 0:
            load_exchange_rate(exchange_data)
            total_rows += len(exchange_data)
        else:
            logger.info("No new exchange rate data to load.")

        total_rows += total_weather_rows

        # 4. Audit Log
        hook = PostgresHook(postgres_conn_id="postgres_warehouse")
        conn = hook.get_conn()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO analytics.pipeline_runs (dag_run_id, pipeline_name, status, rows_loaded)
            VALUES (%s, %s, %s, %s)
        """, (context["run_id"], "cambodia_master", "SUCCESS", total_rows))
        conn.commit()
        cursor.close()
        conn.close()

        return f"Loaded {total_rows} total rows."

    result = validate_and_load(tourism_meta, weather_meta, exchange_meta)

    # --- 3. SUMMARY ---
    @task
    def summary(status: str):
        logger.info(f"PIPELINE SUMMARY: {status}")

    summary(result)


cambodia_pipeline()
