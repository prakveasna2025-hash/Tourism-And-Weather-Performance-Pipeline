import pytest
import psycopg2

# Fixture to provide a database connection for all tests


@pytest.fixture(scope="module")
def db_conn():
    conn = psycopg2.connect(
        host="localhost",   # Hardcoded for local testing
        port="5435",        # Hardcoded for local testing
        dbname="tourism_weather_dw",
        user="warehouse",
        password="warehouse"
    )
    yield conn
    conn.close()

# ==========================================
# TASK 1: Non-negative value and valid-date tests
# ==========================================


def test_non_negative_tourists(db_conn):
    """Fact table: Tourist arrivals cannot be negative."""
    cursor = db_conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM analytics.fact_tourism_arrivals WHERE number_of_tourists < 0;")
    bad_rows = cursor.fetchone()[0]
    cursor.close()
    assert bad_rows == 0, f"Found {bad_rows} rows with negative tourists!"


def test_non_negative_weather(db_conn):
    """Fact table: Precipitation and wind speed cannot be negative."""
    cursor = db_conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) FROM analytics.fact_weather_daily 
        WHERE precipitation_mm < 0 OR wind_speed_kmh < 0;
    """)
    bad_rows = cursor.fetchone()[0]
    cursor.close()
    assert bad_rows == 0, f"Found {bad_rows} rows with negative weather metrics!"


def test_valid_dates(db_conn):
    """Dimension table: No dates in the future, and no dates before 2019."""
    cursor = db_conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) FROM analytics.dim_date 
        WHERE full_date > CURRENT_DATE OR full_date < '2019-01-01';
    """)
    bad_rows = cursor.fetchone()[0]
    cursor.close()
    assert bad_rows == 0, f"Found {bad_rows} invalid dates in dim_date!"

# ==========================================
# TASK 2: Unique-key tests
# ==========================================


def test_unique_cities(db_conn):
    """Dimension table: Every city must be unique."""
    cursor = db_conn.cursor()
    # Count total rows vs count of distinct city names
    cursor.execute("""
        SELECT COUNT(*), COUNT(DISTINCT city_name) FROM analytics.dim_location;
    """)
    total, unique = cursor.fetchone()
    cursor.close()
    assert total == unique, "Found duplicate cities in dim_location!"


def test_unique_summary_rows(db_conn):
    """Summary table: Exactly one row per year, month, and location."""
    cursor = db_conn.cursor()
    # Check if the composite primary key is doing its job
    cursor.execute("""
        SELECT COUNT(*), COUNT(DISTINCT (year, month, location_id)) 
        FROM analytics.monthly_tourism_weather_summary;
    """)
    total, unique = cursor.fetchone()
    cursor.close()
    assert total == unique, "Found duplicate year-month-location rows in the summary table!"
