import pandas as pd
import logging

logger = logging.getLogger(__name__)


def check_required_columns(df: pd.DataFrame, required_cols: list[str]):
    """Ensures all required columns exist in the DataFrame."""
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    logger.info(
        f"Schema check passed: All {len(required_cols)} required columns present.")


def check_row_count(df: pd.DataFrame, min_rows: int = 1):
    """Ensures the DataFrame has a minimum number of rows."""
    if len(df) < min_rows:
        raise ValueError(
            f"Row count check failed: Expected at least {min_rows} rows, got {len(df)}")
    logger.info(f"Row count check passed: {len(df)} rows found.")


def check_nulls(df: pd.DataFrame, critical_cols: list[str]):
    """Ensures no null values exist in critical columns."""
    null_counts = df[critical_cols].isnull().sum()
    nulls_found = null_counts[null_counts > 0]
    if not nulls_found.empty:
        raise ValueError(f"Null check failed. Nulls found in:\n{nulls_found}")
    logger.info("Null check passed: No nulls found in critical columns.")


def check_duplicates(df: pd.DataFrame, unique_cols: list[str]):
    """Ensures no duplicate rows exist based on unique identifier columns."""
    duplicates = df.duplicated(subset=unique_cols).sum()
    if duplicates > 0:
        raise ValueError(
            f"Duplicate check failed: Found {duplicates} duplicate rows based on {unique_cols}.")
    logger.info(
        f"Duplicate check passed: No duplicates found on {unique_cols}.")


def check_dates(df: pd.DataFrame, date_col: str):
    """
    Ensures dates are valid and not in the future.
    """
    # 1. Check if dates can be parsed
    try:
        parsed_dates = pd.to_datetime(df[date_col])
    except Exception as e:
        raise ValueError(
            f"Date check failed: Column '{date_col}' contains unparseable dates. Error: {e}")

    # 2. Check for future dates (using today's date)
    today = pd.Timestamp.today().normalize()
    future_dates = (parsed_dates > today).sum()
    if future_dates > 0:
        raise ValueError(
            f"Date check failed: Found {future_dates} dates in the future in column '{date_col}'.")

    logger.info(
        f"Date check passed: All dates in '{date_col}' are valid and in the past.")


def check_negative_values(df: pd.DataFrame, cols_to_check: list[str]):
    """
    Ensures specified numerical columns do not contain negative values.
    """
    for col in cols_to_check:
        if col in df.columns:
            # Convert to numeric, coercing errors to NaN, then check if < 0
            neg_count = (pd.to_numeric(df[col], errors='coerce') < 0).sum()
            if neg_count > 0:
                raise ValueError(
                    f"Negative value check failed: Found {neg_count} negative values in column '{col}'.")
    logger.info(f"Negative value check passed for columns: {cols_to_check}")


def reconcile_row_counts(source_count: int, db_cursor, table_name: str, where_clause: str = "", params: tuple = None):
    """
    Ensures the number of rows in the source matches the number of rows in the database.
    """
    query = f"SELECT COUNT(*) FROM {table_name}"
    if where_clause:
        query += f" WHERE {where_clause}"

    db_cursor.execute(query, params)
    db_count = db_cursor.fetchone()[0]

    # Task 3: Fail with a clear message
    if source_count != db_count:
        raise ValueError(
            f"Reconciliation failed: Source had {source_count} rows, but DB table '{table_name}' has {db_count} rows.")

    logger.info(
        f"Reconciliation passed: {source_count} rows confirmed in '{table_name}'.")
