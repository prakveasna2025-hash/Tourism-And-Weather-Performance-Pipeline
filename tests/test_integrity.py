import pytest
import psycopg2


@pytest.fixture(scope="module")
def db_conn():
    conn = psycopg2.connect(
        host="localhost",
        port="5435",
        dbname="tourism_weather_dw",
        user="warehouse",
        password="warehouse",
    )
    yield conn
    conn.close()


# ==========================================
# TASK 1: Referential-integrity tests
# ==========================================

def test_fact_weather_referential_integrity(db_conn):
    """Every weather fact must point to an existing date and location."""
    cur = db_conn.cursor()
    cur.execute("""
        SELECT COUNT(*)
        FROM analytics.fact_weather_daily f
        LEFT JOIN analytics.dim_date d ON f.date_id = d.date_id
        LEFT JOIN analytics.dim_location l ON f.location_id = l.location_id
        WHERE d.date_id IS NULL OR l.location_id IS NULL;
    """)
    orphans = cur.fetchone()[0]
    cur.close()
    assert orphans == 0, f"Found {orphans} orphan rows in fact_weather_daily"


def test_fact_exchange_referential_integrity(db_conn):
    """Every exchange fact must point to an existing date."""
    cur = db_conn.cursor()
    cur.execute("""
        SELECT COUNT(*)
        FROM analytics.fact_exchange_rate_daily f
        LEFT JOIN analytics.dim_date d ON f.date_id = d.date_id
        WHERE d.date_id IS NULL;
    """)
    orphans = cur.fetchone()[0]
    cur.close()
    assert orphans == 0, f"Found {orphans} orphan rows in fact_exchange_rate_daily"


def test_fact_tourism_referential_integrity(db_conn):
    """Every tourism fact must point to an existing date."""
    cur = db_conn.cursor()
    cur.execute("""
        SELECT COUNT(*)
        FROM analytics.fact_tourism_arrivals f
        LEFT JOIN analytics.dim_date d ON f.date_id = d.date_id
        WHERE d.date_id IS NULL;
    """)
    orphans = cur.fetchone()[0]
    cur.close()
    assert orphans == 0, f"Found {orphans} orphan rows in fact_tourism_arrivals"


def test_summary_referential_integrity(db_conn):
    """Every summary row must point to an existing location."""
    cur = db_conn.cursor()
    cur.execute("""
        SELECT COUNT(*)
        FROM analytics.monthly_tourism_weather_summary s
        LEFT JOIN analytics.dim_location l ON s.location_id = l.location_id
        WHERE l.location_id IS NULL;
    """)
    orphans = cur.fetchone()[0]
    cur.close()
    assert orphans == 0, f"Found {orphans} orphan rows in monthly_tourism_weather_summary"


# ==========================================
# TASK 2: Missing-month test
# ==========================================

def test_no_missing_months_in_summary(db_conn):
    """
    Expected spine: every month from 2019-01 to 2023-12 (60 months)
    for every location (3 cities) = 180 rows.
    """
    cur = db_conn.cursor()
    cur.execute("""
        WITH expected AS (
            SELECT d.year, d.month, l.location_id
            FROM analytics.dim_date d
            CROSS JOIN analytics.dim_location l
            WHERE d.full_date >= '2019-01-01'
              AND d.full_date <= '2023-12-01'
              AND d.day_of_month = 1
        )
        SELECT COUNT(*)
        FROM expected e
        LEFT JOIN analytics.monthly_tourism_weather_summary s
          ON e.year = s.year
         AND e.month = s.month
         AND e.location_id = s.location_id
        WHERE s.year IS NULL;
    """)
    missing = cur.fetchone()[0]
    cur.close()
    assert missing == 0, f"Found {missing} missing month-location combinations in summary table"
