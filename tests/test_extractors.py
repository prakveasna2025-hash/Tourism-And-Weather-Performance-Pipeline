from src.extract import weather as weather_mod
from src.extract import tourism as tourism_mod
from src.extract.exchange_rate import extract_exchange_rate


# ==========================================
# Weather extractor — fake API (columnar → rows)
# ==========================================

def test_weather_extractor_transposes_columnar_data(monkeypatch):
    fake_response = {
        "latitude": 11.56,
        "longitude": 104.92,
        "daily": {
            "time": ["2023-01-01", "2023-01-02"],
            "temperature_2m_mean": [27.1, 28.2],
            "precipitation_sum": [0.0, 1.5],
            "relative_humidity_2m_mean": [70, 75],
            "wind_speed_10m_max": [10.0, 12.0],
        },
    }

    monkeypatch.setattr(weather_mod, "fetch_json",
                        lambda *a, **kw: fake_response)

    rows = weather_mod.extract_weather_city(
        "Phnom Penh", 11.5564, 104.9282, "2023-01-01", "2023-01-02")
    assert len(rows) == 2
    assert rows[0]["city"] == "Phnom Penh"
    assert rows[0]["time"] == "2023-01-01"
    assert rows[0]["temperature_2m_mean"] == 27.1
    assert rows[1]["precipitation_sum"] == 1.5


def test_weather_extractor_handles_empty_daily(monkeypatch):
    monkeypatch.setattr(weather_mod, "fetch_json",
                        lambda *a, **kw: {"daily": {}})
    rows = weather_mod.extract_weather_city(
        "Phnom Penh", 11.5, 104.9, "2023-01-01", "2023-01-02")
    assert rows == []


# ==========================================
# Tourism extractor — fake API, cleaning & bad data
# ==========================================

def test_tourism_extractor_paginates_and_cleans(monkeypatch):
    calls = {"page": 0}

    def fake_fetch(url, params=None, **kw):
        page = params.get("page", 1) if params else 1
        calls["page"] += 1
        if page == 1:
            return {
                "items": [
                    {"year": 2019.0, "months": "Jan",
                        "number_of_tourists": 1000.0},
                    {"year": 2019.0, "months": "Feb",
                        "number_of_tourists": 2000.0},
                ],
                "total_pages": 2,
            }
        return {
            "items": [{"year": 2020.0, "months": "Jan", "number_of_tourists": 500.0}],
            "total_pages": 2,
        }

    monkeypatch.setattr(tourism_mod, "fetch_json", fake_fetch)

    rows = tourism_mod.extract_tourism_data("2019-01-01", "2020-12-31")
    assert calls["page"] == 2  # both pages fetched
    assert len(rows) == 3
    assert rows[0]["year"] == "2019"
    assert rows[0]["number_of_tourists"] == "1000"
    assert isinstance(rows[0]["year"], str)


def test_tourism_extractor_filters_by_year_window(monkeypatch):
    def fake_fetch(url, params=None, **kw):
        return {
            "items": [
                {"year": 2018.0, "months": "Jan", "number_of_tourists": 10.0},
                {"year": 2019.0, "months": "Jan", "number_of_tourists": 20.0},
                {"year": 2022.0, "months": "Jan", "number_of_tourists": 30.0},
            ],
            "total_pages": 1,
        }

    monkeypatch.setattr(tourism_mod, "fetch_json", fake_fetch)
    rows = tourism_mod.extract_tourism_data("2019-01-01", "2019-12-31")
    assert len(rows) == 1
    assert rows[0]["year"] == "2019"


# ==========================================
# Exchange-rate extractor — real CSV, date window
# ==========================================

def test_exchange_rate_extractor_returns_strings():
    rows = extract_exchange_rate("2019-01-01", "2019-01-05")
    assert len(rows) == 5
    # Must be string dates (not pandas Timestamp) for XCom safety
    assert isinstance(rows[0]["date"], str)
    assert rows[0]["date"].startswith("2019-01-01")
