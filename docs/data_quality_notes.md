# Data Quality Notes & Limitations

This file records known data-quality issues, how they were handled, and what the analysis can and cannot claim.

## 1. Source-level quality issues

### Tourism (MOT via MEF Open Data API)
- `year` and `number_of_tourists` come back as floats (`2018.0`, `596241.0`) → cast to `int` then `str` in `extract_tourism.py`.
- `months` is a 3-letter abbreviation (`Jan`..`Dec`), not a date → converted in SQL with `TO_DATE(months, 'Mon')` when joining to `dim_date`.
- The API currently returns 94 rows; 2025 Nov/Dec are missing (year not finished). Validation logs a warning rather than failing the run.
- **Grain:** national only — the dataset has no per-zone or per-city column, so tourism is replicated across the three `dim_location` rows in the summary table.

### Weather (Open-Meteo ERA5 archive API)
- Daily values are aggregated from a ~9–11 km reanalysis grid; requested city coordinates snap to the nearest grid cell. Snapshot metadata stores both requested and returned coordinates (provenance).
- `timezone=Asia/Phnom_Penh` is required — otherwise daily boundaries default to GMT and are offset by 7 hours.
- Humidity comes back as an integer sometimes and float other times → raw layer stores `TEXT`, casting happens in analytics.
- No statistical outlier removal: COVID-era drops and recovery spikes are real events, not sensor errors (D-002/D-011 context).

### Exchange rate (NBC via MEF Open Data CSV)
- UTF-8 BOM at the start of the CSV → read with `encoding='utf-8-sig'` in pandas.
- Date format is `M/D/YYYY` → parsed with `format='%m/%d/%Y'`.
- ~30 missing days in April 2008 → resampled monthly; outside the 2019–2023 analysis window.
- Occasional `purchase > sale` rows and a few midpoint inconsistencies → documented in D-008; affect rows outside the window.
- Coverage ends 2023-12-31 → analysis window is 2019–2023 (D-007).

## 2. Validation rules that are enforced
- Null checks on critical fields; invalid month strings rejected.
- Negative values rejected for tourists, rainfall and wind.
- Humidity constrained to 0–100%; temperatures bounded to realistic Cambodia range.
- Dates must be parseable and not in the future.
- Duplicate-key checks on `(year, months)` for tourism and `(city, time)` for weather.
- Referential-integrity tests (`test_integrity.py`) ensure no fact row references a missing dimension.
- Missing-month completeness test against a date spine (2019-01 → 2023-12 × 3 cities = 180 rows).

## 3. How to read the results (important)
**Correlation is not causation.** This project measures co-occurrence between monthly tourist arrivals, local weather, and KHR/USD exchange rates. It does **not** establish that weather or exchange rates *caused* changes in arrivals.

The dominant event in 2020–2023 was the COVID-19 pandemic and associated travel restrictions — not weather. Any claim that “rainfall caused arrivals to fall” would be misleading. Weather may contribute to seasonal patterns within normal years; it cannot explain the 2020–2021 collapse.

## 4. Limitations
- 2019–2023 window only, because the exchange-rate archive ends 2023-12 (D-007).
- Tourism is national, not regional. Zone-level analysis (Siem Reap vs Coastal) is not possible with this source.
- Power BI is a local `.pbix` in Import mode — refresh is manual after new loads.
- Local Postgres auth uses `md5` for Power BI/Npgsql compatibility (D-010); not a production posture.
- `staging` schema is reserved but not populated (ELT pattern; transformation happens in SQL from raw → analytics).