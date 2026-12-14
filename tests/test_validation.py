import pandas as pd
import pytest

from src.transform.validate_tourism import validate_tourism_data
from src.transform.validate_weather import validate_weather_data
from src.utils.validation_utils import (
    check_required_columns,
    check_row_count,
    check_nulls,
    check_duplicates,
    check_dates,
    check_negative_values,
)


# ==========================================
# Weather validation
# ==========================================

def test_weather_valid_data_passes():
    data = [
        {
            "city": "Phnom Penh",
            "time": "2023-01-01",
            "temperature_2m_mean": 27.5,
            "precipitation_sum": 0.0,
            "relative_humidity_2m_mean": 70,
            "wind_speed_10m_max": 12.0,
        }
    ]
    result = validate_weather_data(data)
    assert len(result) == 1


def test_weather_bad_rows_are_filtered_out():
    """Feed impossible weather values — they must be removed."""
    data = [
        # Valid row
        {
            "city": "Phnom Penh",
            "time": "2023-01-01",
            "temperature_2m_mean": 27.5,
            "precipitation_sum": 0.0,
            "relative_humidity_2m_mean": 70,
            "wind_speed_10m_max": 12.0,
        },
        # Negative precipitation (impossible)
        {
            "city": "Phnom Penh",
            "time": "2023-01-02",
            "temperature_2m_mean": 28.0,
            "precipitation_sum": -5.0,
            "relative_humidity_2m_mean": 70,
            "wind_speed_10m_max": 10.0,
        },
        # Humidity > 100
        {
            "city": "Phnom Penh",
            "time": "2023-01-03",
            "temperature_2m_mean": 27.0,
            "precipitation_sum": 1.0,
            "relative_humidity_2m_mean": 150,
            "wind_speed_10m_max": 11.0,
        },
        # Unrealistic temp for Cambodia
        {
            "city": "Phnom Penh",
            "time": "2023-01-04",
            "temperature_2m_mean": 99.0,
            "precipitation_sum": 0.0,
            "relative_humidity_2m_mean": 60,
            "wind_speed_10m_max": 12.0,
        },
    ]
    result = validate_weather_data(data)
    assert len(result) == 1
    assert result[0]["time"] == "2023-01-01"


def test_weather_empty_input_raises():
    with pytest.raises(ValueError, match="No weather data to validate"):
        validate_weather_data([])


# ==========================================
# Tourism validation
# ==========================================

def test_tourism_bad_rows_are_filtered_out():
    data = [
        # Valid
        {"year": "2019", "months": "Jan", "number_of_tourists": "1000"},
        # Invalid month
        {"year": "2019", "months": "Foo", "number_of_tourists": "1000"},
        # Negative tourists
        {"year": "2019", "months": "Feb", "number_of_tourists": "-5"},
    ]
    result = validate_tourism_data(data)
    assert len(result) == 1
    assert result[0]["months"] == "Jan"


def test_tourism_empty_input_raises():
    with pytest.raises(ValueError, match="No tourism data to validate"):
        validate_tourism_data([])


# ==========================================
# Generic validation utils (value/key checks)
# ==========================================

def test_check_negative_values_raises():
    df = pd.DataFrame({"temp": [25.0, -1.0]})
    with pytest.raises(ValueError, match="Found 1 negative values"):
        check_negative_values(df, ["temp"])


def test_check_dates_future_raises():
    df = pd.DataFrame({"date": ["2023-01-01", "2099-12-31"]})
    with pytest.raises(ValueError, match="Found 1 dates in the future"):
        check_dates(df, "date")


def test_check_nulls_raises():
    df = pd.DataFrame({"city": ["Phnom Penh", None]})
    with pytest.raises(ValueError, match="Null check failed"):
        check_nulls(df, ["city"])


def test_check_duplicates_raises():
    df = pd.DataFrame({"city": ["Phnom Penh", "Phnom Penh"], "date": [
                      "2023-01-01", "2023-01-01"]})
    with pytest.raises(ValueError, match="Duplicate check failed"):
        check_duplicates(df, ["city", "date"])
