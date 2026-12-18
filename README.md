# Tourism & Weather Performance Pipeline

An end-to-end data pipeline that ingests Cambodia tourism, weather, and exchange-rate data; validates and models it into a PostgreSQL star schema; orchestrates the whole flow with Apache Airflow; and visualises the results in Power BI.

**Business question:** how do tourist arrivals to Cambodia correlate with seasonal weather and KHR/USD exchange-rate movements, and how did the 2020–2021 COVID-19 shock change that relationship?

**Data quality caveats:** see [`docs/data_quality_notes.md`](docs/data_quality_notes.md).

---

## Table of Contents
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Data Sources](#data-sources)
- [Data Model](#data-model)
- [Pipeline Flow](#pipeline-flow)
- [How to Run](#how-to-run)
- [Tests](#tests)
- [Dashboard](#dashboard)
- [Design Decisions](#design-decisions)
- [Limitations & Future Work](#limitations--future-work)
- [License](#license)

---

## Architecture

See [`docs/architecture.md`](docs/architecture.md) for the full data-flow diagram.

~~~text
Source APIs / CSVs
     │
     ▼
src/extract/   (Python + requests + pandas, retries/timeouts, pagination)
     │
     ▼
src/transform/ (validation utilities, month parsing, business rules)
     │
     ▼
src/load/      (psycopg2 upserts, idempotent by unique key)
     │
     ▼
PostgreSQL (raw → analytics schemas)  ◄── orchestrated by Airflow DAG
     │
     ▼
Power BI dashboard
~~~

---

## Tech Stack

| Layer | Tool | Why |
|---|---|---|
| Language | Python 3.13+ | standard for DE tooling |
| Package manager | **uv** (`pyproject.toml` + `uv.lock`) | deterministic, replaces pip + venv |
| Container runtime | **Docker Compose** | Airflow + 2 Postgres containers |
| Orchestration | **Apache Airflow 2.9** (LocalExecutor) | DAG-based, dynamic task mapping |
| Warehouse | **PostgreSQL 16** | clean star schema, SQL window functions |
| BI | **Power BI Desktop** | enterprise standard, connects over TCP |
| Tests | **pytest** | 36 tests across units, validation, integrity |
| Dev environment | WSL2 (Ubuntu) | matches production Linux target |

---

## Data Sources

All three sources are free, public, and require no authentication.

| Source | Endpoint / File | Coverage | Accessed | Terms |
|---|---|---|---|---|
| **MOT International Tourist Arrivals** (via MEF Open Data API) | `https://data.mef.gov.kh/api/v1/public-datasets/pd_6715e15d40cc5500017936e5/json` | 2018-01 → 2025-12, monthly, national | 2026-11-12 | Public government data — free to use with attribution to the Ministry of Tourism |
| **Open-Meteo Historical Weather** (ERA5 reanalysis) | `https://archive-api.open-meteo.com/v1/archive` | 1940 → today, daily, 3 Cambodian cities | 2026-11-13 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — attribution required |
| **NBC KHR/USD Exchange Rate** (via MEF Open Data CSV) | MEF Open Data dataset *Khmer Riel-USD Exchange Rate Data 2003-2023* | 2003-04 → 2023-12, daily | 2026-11-13 | Public government data — free to use with attribution to the National Bank of Cambodia |

**Analysis window:** 2019-01 → 2023-12 — the intersection of all three sources (see D-007 in [`docs/project_decisions.md`](docs/project_decisions.md)).

---

## Data Model

See [`docs/erd.md`](docs/erd.md) for the Mermaid ERD.

**Star schema** in the `analytics` schema:

- **Dimensions:** `dim_date` (1,826 rows, 2019–2023), `dim_location` (3 Cambodian cities with lat/lon)
- **Facts:** `fact_weather_daily`, `fact_exchange_rate_daily`, `fact_tourism_arrivals`
- **Aggregations:** `agg_weather_monthly`, `agg_exchange_rate_monthly`
- **Summary (gold layer):** `monthly_tourism_weather_summary` — grain `(year, month, location_id)`, includes MoM `arrivals_change_pct`
- **Audit:** `pipeline_runs` — records every DAG run's status and row count

Column names, units and timezone notes: [`docs/data_dictionary.md`](docs/data_dictionary.md).

---

## Pipeline Flow

Airflow DAG: **`cambodia_tourism_weather_pipeline`**

- **Schedule:** `0 0 5 * *` (monthly on the 5th)
- **Catchup:** `True`, `max_active_runs=1` (sequential backfill from 2019)
- **Retries:** 3 with exponential backoff (2m → 4m → 8m)
- **Pattern:** parallel extracts → validation barrier → single load → summary
- **Incremental:** watermark-based (`SELECT MAX(date)` from the warehouse) — each run only fetches new data
- **Audit:** every successful run writes a row to `analytics.pipeline_runs`

![Airflow DAG](docs/images/airflow_dag.png)

---

## How to Run

### Prerequisites
- Docker Desktop (with WSL 2 integration enabled)
- `uv` installed inside WSL2 Ubuntu
- Python 3.13+ (handled by uv)

### Steps

~~~bash
# 1. Install Python dependencies
uv sync

# 2. Start the Airflow + Postgres stack
docker compose up -d

# 3. Wait for Postgres to be healthy
docker compose ps

# 4. Create warehouse schemas, raw tables, dimensions, audit, and fact tables
bash scripts/bootstrap_db.sh

# 5. Register the Airflow -> warehouse connection
bash scripts/setup_airflow_connection.sh

# 6. Open Airflow UI -> http://localhost:8081 (admin / admin)
#    Trigger: cambodia_tourism_weather_pipeline
#    Wait for all task boxes to turn green.

# 7. After the DAG run succeeds, build facts, aggregations, and summary
bash scripts/build_analytics.sh

# 8. Verify
docker compose exec postgres-warehouse psql -U warehouse -d tourism_weather_dw \
  -c "SELECT COUNT(*) FROM analytics.monthly_tourism_weather_summary;"
# Expected: 180 rows (3 locations x 60 months)

# 9. Run tests
uv run pytest tests/ -v
~~~

**Ports:**
- `8081` → Airflow UI
- `5435` → PostgreSQL warehouse (external, for Power BI / pytest)
- `5432` → internal Docker network (Airflow → warehouse)

**Power BI:** open `dashboard/Pipeline-Visual.pbix`, connect to `localhost:5435` / `tourism_weather_dw` / `warehouse` / `warehouse`.

---

## Tests

~~~bash
uv run pytest tests/ -v
~~~

**36 tests** across 6 files, all passing:

| File | What it covers |
|---|---|
| `test_date_utils.py` | month-string → number conversion, error paths |
| `test_validation_utils.py` | required columns, row count, nulls, duplicates, dates, negatives |
| `test_data_warehouse.py` | fact tables: non-negative values, unique keys |
| `test_integrity.py` | referential integrity (no orphan FKs), missing-month date-spine completeness |
| `test_validation.py` | bad weather/tourism rows are filtered; empty inputs raise |
| `test_extractors.py` | fake-API tests (monkeypatch) for pagination, type casting, columnar transposition |

---

## Dashboard

**Power BI** connected to the `analytics` schema (Import mode).

Two pages:

**Page 1 — Arrivals & Weather**
![Arrivals & Weather page](dashboard/screenshots/01_arrivals_weather_page.png)

**Page 2 — Exchange Rate**
![Exchange Rate page](dashboard/screenshots/02_exchange_rate_page.png)

Report file: [`dashboard/Pipeline-Visual.pbix`](dashboard/Pipeline-Visual.pbix)

---

## Design Decisions

All architectural decisions are recorded in [`docs/project_decisions.md`](docs/project_decisions.md):

- **D-001** Tourism source: MEF Open Data API (MOT dataset)
- **D-002** Grain: national, monthly, international
- **D-003** Ingestion pattern: API → immutable raw snapshot
- **D-004** Dependency management: uv
- **D-005** Repo structure: stage-separated `src/`
- **D-006** Weather source: Open-Meteo ERA5
- **D-007** Exchange source + 2019–2023 analysis window
- **D-008** Exchange CSV data-quality issues deferred to transform
- **D-009** Keep `staging` schema (ELT, not ETL)
- **D-010** Local Postgres auth `md5` for Power BI compatibility

---

## Limitations & Future Work

> **Correlation, not causation.** The dashboard shows co-occurrence between tourist arrivals, local weather, and KHR/USD exchange-rate movements. It does not claim that weather or exchange rates caused changes in arrivals. The 2020–2021 collapse and 2022 recovery were driven by COVID-19 travel restrictions; weather is at most a seasonal factor in normal years.

**Known limitations:**
- **Analysis window is 2019–2023** — the NBC exchange-rate archive on MEF Open Data ends in December 2023, so 2024 is excluded. Documented in D-007.
- **Tourism is national-level only** — the MOT API does not expose per-zone data (Siem Reap / Coastal / Preah Sihanouk), so the summary table replicates the national figure across all 3 locations. Weather-specific analysis uses a single-city filter to avoid triple-counting.
- **Local Postgres auth is `md5`** — required for Power BI's bundled Npgsql 4.0.17 to talk to Postgres 16 (SCRAM issues). Not a production posture; a production setup would upgrade the BI driver.
- **No orchestrator-level auto-refresh of the BI layer** — Power BI is in Import mode; a manual Refresh is required after new loads.
- **Source-level data quality issues** — BOM in the exchange CSV, missing months in the latest tourism year, float types in the tourism API. All handled and documented in [`docs/data_quality_notes.md`](docs/data_quality_notes.md).

**Future work:**
- Migrate `sql/` transformations to **dbt** (modular models, tests, auto-generated lineage) — Airflow would then trigger `dbt run` + `dbt test` after the load step.
- **CI/CD** with GitHub Actions: run `pytest` on push, build Docker image, optionally deploy.
- **Streamlit** or hosted **Metabase** dashboard as an alternative to the local Power BI file.
- **Second tourism source** for regional (zone-level) arrivals to unlock city-specific correlations.
- Load `fact_weather_daily` and `fact_exchange_rate_daily` into Power BI for daily-grain visuals.

---

## License

MIT — see [LICENSE](LICENSE).
