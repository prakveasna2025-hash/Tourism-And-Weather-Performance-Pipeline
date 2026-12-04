from airflow.providers.postgres.hooks.postgres import PostgresHook
import os
import json
import time
import logging
from datetime import datetime, timedelta
from airflow.decorators import dag, task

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

# ★ TASK 2: Retries with exponential backoff
default_args = {
    "owner": "data_team",
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
    "retry_exponential_backoff": True,  # Waits 2m, then 4m, then 8m
    "max_retry_delay": timedelta(minutes=15)
}


# Import our custom code from src/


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

        # Since tourism is monthly, we query the max year from the DB
        from airflow.providers.postgres.hooks.postgres import PostgresHook
        hook = PostgresHook(postgres_conn_id="postgres_warehouse")
        conn = hook.get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(year) FROM raw.tourism_monthly;")
        max_year = cursor.fetchone()[0]
        cursor.close()
        conn.close()

        # If DB is empty, start from 2019. Otherwise, start from the latest year
        start_date = f"{max_year}-01-01" if max_year else "2019-01-01"
        end_date = context["data_interval_end"].strftime('%Y-%m-%d')

        logger.info(
            f"Extracting Tourism data (Watermark Year: {start_date} to {end_date})")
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

        # ★ TASK 1 & 2: Get the watermark from the database!
        # We ask Postgres: What is the max date in raw.weather_daily for 'time'?
        start_date = get_latest_loaded_date("raw.weather_daily", "time")

        # Use today's date (or Airflow's end date) as the end of the window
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
            f"SUCCESS: Extracted {len(data)} rows for {city_config['name']} in {duration} seconds."
        )

        return {"file_path": file_path, "row_count": len(data), "start_date": start_date, "end_date": end_date}

    @task
    def extract_exchange(**context):
        start_time = time.time()

        # Get watermark for Exchange Rate (column is 'date')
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

        # Read Tourism
        with open(tourism_meta["file_path"], 'r') as f:
            tourism_data = json.load(f)
        valid_tourism = validate_tourism_data(tourism_data)
        load_tourism_data(valid_tourism)

        # Read Weather (list of dicts from mapped tasks)
        total_weather_rows = 0
        for meta in weather_meta:
            with open(meta["file_path"], 'r') as f:
                weather_data = json.load(f)
            valid_weather = validate_weather_data(weather_data)
            load_weather_data(valid_weather)
            total_weather_rows += len(valid_weather)

        # Read Exchange
        with open(exchange_meta["file_path"], 'r') as f:
            exchange_data = json.load(f)
        load_exchange_rate(exchange_data)

        # ★ TASK 3: Write to Audit Table
        total_rows = tourism_meta["row_count"] + \
            total_weather_rows + exchange_meta["row_count"]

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

    # The dependency chain
    result = validate_and_load(tourism_meta, weather_meta, exchange_meta)

    # --- 4. SUMMARY ---
    @task
    def summary(status: str):
        logger.info(f"PIPELINE SUMMARY: {status}")

    summary(result)


cambodia_pipeline()


@dag(
    dag_id="cambodia_tourism_weather_pipeline",
    default_args=default_args,
    start_date=datetime(2019, 1, 1),
    schedule="0 0 5 * *",  # ★ TASK 1: Cron for midnight on the 5th of every month
    catchup=True,          # Backfill from 2019
    max_active_runs=1,     # Prevent parallel backfills from crashing the DB
    tags=["tourism", "weather", "exchange", "master_pipeline"]
)
def cambodia_pipeline():

    # --- 1. PARALLEL EXTRACT TASKS ---
    @task
    def extract_tourism():
        # ★ TASK 3: Professional Logging
        start_time = time.time()
        logger.info("Starting extraction: MOT Tourism API")
        try:
            data = extract_tourism_data()
            duration = round(time.time() - start_time, 2)
            logger.info(
                f"SUCCESS: Extracted {len(data)} rows from Tourism API in {duration} seconds.")
            return data
        except Exception as e:
            logger.error(f"FAILED: Tourism API extraction failed. Error: {e}")
            raise

    @task
    def extract_weather(city_config: dict):
        # ★ TASK 3: Professional Logging
        start_time = time.time()
        logger.info(
            f"Starting extraction: Open-Meteo API for {city_config['name']}")
        try:
            data = extract_weather_city(
                city_config["name"], city_config["lat"], city_config["lon"])
            duration = round(time.time() - start_time, 2)
            logger.info(
                f"SUCCESS: Extracted {len(data)} rows for {city_config['name']} in {duration} seconds.")
            return data
        except Exception as e:
            logger.error(
                f"FAILED: Weather extraction failed for {city_config['name']}. Error: {e}")
            raise

    @task
    def extract_exchange():
        # ★ TASK 3: Professional Logging
        start_time = time.time()
        logger.info("Starting extraction: NBC Exchange Rate CSV")
        try:
            data = extract_exchange_rate()
            duration = round(time.time() - start_time, 2)
            logger.info(
                f"SUCCESS: Extracted {len(data)} rows from Exchange Rate CSV in {duration} seconds.")
            return data
        except Exception as e:
            logger.error(
                f"FAILED: Exchange Rate extraction failed. Error: {e}")
            raise

    # Trigger parallel extracts
    tourism_raw = extract_tourism()
    weather_raw = extract_weather.expand(city_config=CITY_CONFIGS)
    exchange_raw = extract_exchange()

    # --- 2. VALIDATION (Depends on all extracts) ---
    @task
    def validate_all(tourism_data, weather_data, exchange_data):
        # Note: weather_data will be a list of lists (one list per city)
        # We need to flatten it.
        flat_weather = [row for city_data in weather_data for row in city_data]

        logger.info("Validating all data sources...")

        valid_tourism = validate_tourism_data(tourism_data)
        valid_weather = validate_weather_data(flat_weather)

        # Exchange rate is already clean, we just pass it through
        valid_exchange = exchange_data

        return {
            "tourism": valid_tourism,
            "weather": valid_weather,
            "exchange": valid_exchange
        }

    # The validate task waits for all three extracts to finish
    validated_data = validate_all(tourism_raw, weather_raw, exchange_raw)

    # --- 3. LOAD (Depends on validation) ---
    @task
    def load_all(data: dict):
        logger.info("Loading all data into the warehouse...")

        # 1. Load Tourism
        load_tourism_data(data["tourism"])

        # 2. Load Weather (group it back by city)
        weather_rows = data["weather"]
        cities = set(row["city"] for row in weather_rows)
        for city in cities:
            city_rows = [row for row in weather_rows if row["city"] == city]
            load_weather_data(city_rows)

        # 3. Load Exchange Rate
        load_exchange_rate(data["exchange"])

        return "All data loaded successfully!"

    loaded_status = load_all(validated_data)

    # --- 4. SUMMARY ---
    @task
    def summary(status: str):
        logger.info("=========================================")
        logger.info("PIPELINE SUMMARY")
        logger.info(f"Status: {status}")
        logger.info("=========================================")
        return "Summary complete."

    # Final dependency chain
    summary(loaded_status)


# Instantiate the DAG
cambodia_pipeline()
