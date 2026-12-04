import logging
from airflow.providers.postgres.hooks.postgres import PostgresHook

logger = logging.getLogger(__name__)


def get_latest_loaded_date(table_name: str, date_col: str) -> str:
    """
    Queries the warehouse to find the maximum loaded date in a table.
    Returns a string in 'YYYY-MM-DD' format. If the table is empty, returns '2019-01-01'.
    """
    hook = PostgresHook(postgres_conn_id="postgres_warehouse")
    conn = hook.get_conn()
    cursor = conn.cursor()

    logger.info(f"Checking watermark for {table_name}...")
    cursor.execute(f"SELECT MAX({date_col}) FROM {table_name};")
    result = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    if result is None:
        logger.info(
            f"Table {table_name} is empty. Defaulting to start_date 2019-01-01.")
        return "2019-01-01"

    # If result is a date object, convert to string
    latest_date = str(result)
    logger.info(f"Watermark for {table_name} is {latest_date}.")
    return latest_date
