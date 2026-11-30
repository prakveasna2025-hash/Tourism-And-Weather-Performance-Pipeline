from airflow.decorators import dag, task
from datetime import datetime
import logging

# Import our custom code from src/
from src.extract.tourism import extract_tourism_data
from src.extract.weather import extract_weather_city, CITIES
from src.extract.exchange_rate import extract_exchange_rate

from src.transform.validate_tourism import validate_tourism_data
from src.transform.validate_weather import validate_weather_data
# Note: Exchange rate validation is currently handled inside the loader or simple enough
# to just run during the extract step in this DAG.

from src.load.load_tourism import load_tourism_data
from src.load.load_weather import load_weather_data
from src.load.load_exchange_rate import load_exchange_rate

logger = logging.getLogger(__name__)

CITY_CONFIGS = [
    {"name": "Phnom Penh", "lat": 11.5564, "lon": 104.9282},
    {"name": "Siem Reap", "lat": 13.3671, "lon": 103.8448},
    {"name": "Sihanoukville", "lat": 10.6253, "lon": 103.5234}
]


@dag(
    dag_id="cambodia_tourism_weather_pipeline",
    start_date=datetime(2024, 1, 1),
    schedule=None,
    catchup=False,
    tags=["tourism", "weather", "exchange", "master_pipeline"]
)
def cambodia_pipeline():

    # --- 1. PARALLEL EXTRACT TASKS ---
    @task
    def extract_tourism():
        return extract_tourism_data()

    @task
    def extract_weather(city_config: dict):
        return extract_weather_city(city_config["name"], city_config["lat"], city_config["lon"])

    @task
    def extract_exchange():
        return extract_exchange_rate()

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

        # Exchange rate is already clean, we just pass it through or do basic checks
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

        # 2. Load Weather (we need to group it back by city because the loader expects one city at a time)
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
