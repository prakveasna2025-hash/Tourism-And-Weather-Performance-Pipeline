import os
import logging
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

def load_exchange_rate(validated_data: list[dict]):
    if not validated_data:
        logger.info("No new exchange rate data to load.")
        return

    conn = psycopg2.connect(
        host=os.getenv("WAREHOUSE_HOST", "postgres-warehouse"),
        port=os.getenv("WAREHOUSE_PORT", "5432"),
        dbname=os.getenv("WAREHOUSE_DB", "tourism_weather_dw"),
        user=os.getenv("WAREHOUSE_USER", "warehouse"),
        password=os.getenv("WAREHOUSE_PASS", "warehouse")
    )
    cursor = conn.cursor()

    values = [
        (
            row['date'],
            str(row['purchase']),
            str(row['sale']),
            str(row['midpoint']),
            str(row['exchange_rate']),
            str(row['spread_market_day_x-1_over_oer_day_x_midpoint'])
        ) for row in validated_data
    ]

    upsert_query = """
        INSERT INTO raw.exchange_rate_daily (date, purchase, sale, midpoint, exchange_rate, spread_market_day_x_1_over_oer_day_x_midpoint)
        VALUES %s
        ON CONFLICT (date) DO UPDATE SET
            purchase = EXCLUDED.purchase,
            sale = EXCLUDED.sale,
            midpoint = EXCLUDED.midpoint,
            exchange_rate = EXCLUDED.exchange_rate,
            spread_market_day_x_1_over_oer_day_x_midpoint = EXCLUDED.spread_market_day_x_1_over_oer_day_x_midpoint;
    """
    
    execute_values(cursor, upsert_query, values)
    conn.commit()
    
    logger.info(f"Successfully upserted {len(values)} rows into raw.exchange_rate_daily.")
    cursor.close()
    conn.close()
