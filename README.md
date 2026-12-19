cd ~/projects/Tourism-And-Weather-Performance-Pipeline
cat << 'EOF' > README.md
# Tourism & Weather Performance Pipeline

An end-to-end data pipeline that ingests Cambodia tourism, weather, and exchange-rate data; validates and models it into a PostgreSQL star schema; orchestrates the whole flow with Apache Airflow; and visualises the results in Power BI.

**Business question:** how do tourist arrivals to Cambodia correlate with seasonal weather and KHR/USD exchange-rate movements, and how did the 2020–2021 COVID-19 shock change that relationship?

**Data quality caveats:** see [`docs/data_quality_notes.md`](docs/data_quality_notes.md).

---

## At a Glance

| Metric | Value |
|---|---|
| Pipeline DAG | `cambodia_tourism_weather_pipeline` |
| Schedule | `0 0 5 * *` (monthly, 5th) |
| Analysis window | 2019-01 → 2023-12 (60 months) |
| Warehouse tables | 9 (2 dim, 3 fact, 2 agg, 1 summary, 1 audit) |
| Tests | 36 passing |
| Summary table rows | 180 (3 cities × 60 months) |
| Clean-room verified | ✅ fresh clone → 180 rows, 36/36 tests |

**Dashboard preview:**

![Arrivals & Weather](dashboard/screenshots/01_arrivals_weather_page.png)
![Exchange Rate](dashboard/screenshots/02_exchange_rate_page.png)

---

## Table of Contents

- [Architecture](#architecture)
- [Data Sources](#data-sources)
- [Data Model (ERD)](#data-model-erd)
- [Repository Structure](#repository-structure)
- [Pipeline Flow](#pipeline-flow)
- [How to Run](#how-to-run)
- [Tests](#tests)
- [Dashboard](#dashboard)
- [Design Decisions](#design-decisions)
- [Data Quality & Limitations](#data-quality--limitations)
- [What I'd Tell Another Engineer](#what-id-tell-another-engineer)
- [License](#license)

---

## Architecture

Full architecture diagram (Mermaid, renderable on GitHub): [`docs/architecture.md`](docs/architecture.md)

Flow summary:

~~~text
Sources                      Extract (src/extract)            Warehouse (Postgres)
─────────────────            ────────────────────             ────────────────────
MOT Tourism API      ─┐      tourism.py               ─┐
   (MEF Open Data)    │                                 │
Open-Meteo ERA5 API  ─┼──►   weather.py               ─┼──►  raw.* (TEXT, immutable)
   (3 cities)         │                                 │         │
NBC Exchange Rate    ─┘      exchange_rate.py         ─┘         │  SQL 07–09
   CSV (MEF)                                                    │  (cast, join)
                                                                ▼
                                                       analytics.* (typed)
                                                       ├── dim_date
                                                       ├── dim_location
                                                       ├── fact_weather_daily
                                                       ├── fact_exchange_rate_daily
                                                       ├── fact_tourism_arrivals
                                                       ├── agg_weather_monthly
                                                       ├── agg_exchange_rate_monthly
                                                       └── monthly_tourism_weather_summary
                                                                │
                                                                ▼
                                                       Power BI dashboard
~~~

The Airflow DAG orchestrates: **3 parallel extracts** → **validation barrier** → **load** → **summary**. Every run writes an audit row to `analytics.pipeline_runs`.

![Airflow DAG](docs/images/airflow_dag.png)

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
| **MOT International Tourist Arrivals** (via MEF Open Data API) | `https://data.mef.gov.kh/api/v1/public-datasets/pd_6715e15d40cc5500017936e5/json` | 2018-01 → 2025-12, monthly, national | 2026-11-12 | Public government data — free with attribution to the Ministry of Tourism |
| **Open-Meteo Historical Weather** (ERA5 reanalysis) | `https://archive-api.open-meteo.com/v1/archive` | 1940 → today, daily, 3 Cambodian cities | 2026-11-13 | CC BY 4.0 — attribution required |
| **NBC KHR/USD Exchange Rate** (via MEF Open Data CSV) | MEF Open Data dataset *Khmer Riel-USD Exchange Rate Data 2003-2023* | 2003-04 → 2023-12, daily | 2026-11-13 | Public government data — free with attribution to the National Bank of Cambodia |

**Analysis window:** 2019-01 → 2023-12 — the intersection of all three sources (see D-007 in `docs/project_decisions.md`).

**Why 2019–2023:** the NBC exchange-rate archive on MEF Open Data ends in December 2023. A wider window would have a known gap. Honest scope > a bigger-but-misleading claim.

---

## Data Model (ERD)

Full ERD (Mermaid, renderable on GitHub): [`docs/erd.md`](docs/erd.md)

### Dimensions

| Table | Grain | Key Columns |
|---|---|---|
| `analytics.dim_date` | one row per date, 2019-01-01 → 2023-12-31 (1,826 rows) | `date_id` (PK), `full_date`, `year`, `quarter`, `month`, `day_of_week`, `is_weekend` |
| `analytics.dim_location` | one row per city (3 cities) | `location_id` (PK), `city_name`, `region`, `latitude`, `longitude` |

### Facts

| Table | Grain | Key Columns |
|---|---|---|
| `analytics.fact_weather_daily` | (city, day) | `date_id` → dim_date, `location_id` → dim_location, `temperature_c`, `precipitation_mm`, `humidity_pct`, `wind_speed_kmh` |
| `analytics.fact_exchange_rate_daily` | (day) | `date_id` → dim_date, `purchase`, `sale`, `midpoint`, `exchange_rate` |
| `analytics.fact_tourism_arrivals` | (month) | `date_id` → dim_date, `number_of_tourists` |

### Aggregations

| Table | Grain | Purpose |
|---|---|---|
| `analytics.agg_weather_monthly` | (year, month, location_id) | `avg_temperature_c`, `total_precipitation_mm` |
| `analytics.agg_exchange_rate_monthly` | (year, month) | `avg_exchange_rate` |

### Gold summary

| Table | Grain | Key Columns |
|---|---|---|
| `analytics.monthly_tourism_weather_summary` | (year, month, location_id) | All monthly metrics + `arrivals_change_pct` (MoM, NULL for first month) |

### Audit

| Table | Purpose |
|---|---|
| `analytics.pipeline_runs` | One row per DAG run: `dag_run_id`, `status`, `rows_loaded`, `start_time`, `end_time` |

### Relationships

- `dim_date` (1) → (many) `fact_weather_daily`, `fact_exchange_rate_daily`, `fact_tourism_arrivals`
- `dim_location` (1) → (many) `fact_weather_daily`, `agg_weather_monthly`, `monthly_tourism_weather_summary`
- `fact_*` → `dim_*` enforced by FK constraints

---

## Repository Structure

~~~text
.
├── dags/
│   └── cambodia_tourism_weather_pipeline.py   # master Airflow DAG
├── src/
│   ├── extract/                               # API + CSV extractors
│   │   ├── tourism.py
│   │   ├── weather.py
│   │   └── exchange_rate.py
│   ├── transform/                             # validators
│   │   ├── validate_tourism.py
│   │   └── validate_weather.py
│   ├── load/                                  # psycopg2 upserts
│   │   ├── load_tourism.py
│   │   ├── load_weather.py
│   │   └── load_exchange_rate.py
│   └── utils/
│       ├── http_client.py                     # retries + backoff + timeouts
│       ├── db_utils.py                        # watermark query
│       ├── validation_utils.py                # structural checks
│       └── date_utils.py                      # month-name → number
├── sql/
│   ├── 01_create_schemas.sql
│   ├── 02_create_raw_tables.sql
│   ├── 02b_add_raw_constraints.sql            # UNIQUE constraints for ON CONFLICT
│   ├── 03_create_dim_date.sql
│   ├── 04_create_dim_location.sql
│   ├── 05_create_pipeline_runs.sql
│   ├── 06_create_fact_tables.sql
│   ├── 07_load_fact_tables.sql
│   ├── 08_monthly_aggregations.sql
│   ├── 09_monthly_tourism_weather_summary.sql
│   └── analysis/                              # 6 files, 9 queries
│       ├── 01_arrivals_trend_top_months.sql
│       ├── 02_weather_trends.sql
│       ├── 03_exchange_rate_trend.sql
│       ├── 04_yoy_arrivals_change.sql
│       ├── 05_yoy_exchange_rate_change.sql
│       └── 06_exchange_rate_volatility.sql
├── scripts/
│   ├── bootstrap_db.sh                        # SQL 01–06 (create schema + tables)
│   ├── setup_airflow_connection.sh            # register postgres_warehouse conn
│   └── build_analytics.sh                     # SQL 07–09 (facts, aggs, summary)
├── tests/                                     # 36 tests
│   ├── test_date_utils.py
│   ├── test_validation_utils.py
│   ├── test_data_warehouse.py
│   ├── test_integrity.py
│   ├── test_validation.py
│   └── test_extractors.py
├── docs/
│   ├── architecture.md                        # Mermaid flowchart
│   ├── erd.md                                 # Mermaid ERD
│   ├── data_dictionary.md
│   ├── data_quality_notes.md
│   ├── project_decisions.md                   # D-001 … D-010
│   └── images/
│       └── airflow_dag.png
├── dashboard/
│   ├── Pipeline-Visual.pbix
│   └── screenshots/
│       ├── 01_arrivals_weather_page.png
│       └── 02_exchange_rate_page.png
├── data/
│   ├── raw/                                   # gitignored (except exchange CSV)
│   └── processed/
├── docker-compose.yml                         # Airflow + 2 Postgres containers
├── pyproject.toml + uv.lock                   # dependencies (uv)
├── .env.example
└── README.md
~~~

---

## Pipeline Flow

Airflow DAG: **`cambodia_tourism_weather_pipeline`**

- **Schedule:** `0 0 5 * *` (monthly on the 5th)
- **Catchup:** `True`, `max_active_runs=1` (sequential backfill from 2019)
- **Retries:** 3 with exponential backoff (2m → 4m → 8m)
- **Pattern:** parallel extracts → validation barrier → single load → summary
- **Incremental:** watermark-based — each run queries `SELECT MAX(date)` from the warehouse and only fetches new data
- **Audit:** every successful run writes a row to `analytics.pipeline_runs`
- **Task mapping:** the weather extract uses `.expand()` to spawn 3 parallel tasks (one per city)

Node graph:

~~~text
extract_tourism ─┐
extract_weather [×3] ─┼──► validate_and_load ──► summary
extract_exchange ─┘
~~~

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

# 6. Open Airflow UI -> http://localhost:8081 (airflow_one / chhanunde)
#    Trigger: cambodia_tourism_weather_pipeline
#    Keep the DAG paused — click Play to trigger one manual run.

# 7. After the DAG run succeeds, build facts, aggregations, and summary
bash scripts/build_analytics.sh

# 8. Verify
docker compose exec postgres-warehouse psql -U warehouse -d tourism_weather_dw \
  -c "SELECT COUNT(*) FROM analytics.monthly_tourism_weather_summary;"
# Expected: 180 rows (3 locations x 60 months)

# 9. Run tests
uv run pytest tests/ -v
# Expected: 36 passed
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

**36 tests** across 6 files — all passing:

| File | What it covers |
|---|---|
| `test_date_utils.py` | month-string → number conversion, error paths |
| `test_validation_utils.py` | required columns, row count, nulls, duplicates, dates, negatives |
| `test_data_warehouse.py` | fact tables: non-negative values, unique keys |
| `test_integrity.py` | referential integrity (no orphan FKs), missing-month date-spine completeness |
| `test_validation.py` | bad weather/tourism rows are filtered; empty inputs raise |
| `test_extractors.py` | fake-API tests (monkeypatch) for pagination, type casting, columnar transposition |

Sample output:

~~~text
tests/test_integrity.py::test_no_missing_months_in_summary PASSED
...
============================= 36 passed in 0.59s ==============================
~~~

---

## Dashboard

**Power BI** connected to the `analytics` schema (Import mode).

![Arrivals & Weather page](dashboard/screenshots/01_arrivals_weather_page.png)
![Exchange Rate page](dashboard/screenshots/02_exchange_rate_page.png)

Report file: [`dashboard/Pipeline-Visual.pbix`](dashboard/Pipeline-Visual.pbix)

**Pages:**
- **Arrivals & Weather** — KPI card (16M national arrivals 2019–2023), monthly arrivals line chart (log scale), yearly arrivals bar chart (COVID cliff: 2019 6.6M → 2021 0.2M → 2023 5.5M), monthly precipitation, seasonal temperature by month, weather-vs-arrivals scatter
- **Exchange Rate** — KPI card (~4.05K KHR/USD), monthly avg exchange rate line chart, arrivals-vs-exchange-rate combo chart, map of the 3 cities (latitude/longitude)

**Grain note:** tourism is a national measure, replicated across the 3 location rows in `monthly_tourism_weather_summary`. Filter to a single city (`city_name = "Phnom Penh"`) in Power BI to avoid 3× counting when summing arrivals.

---

## Design Decisions

Full decision log with rationale and tradeoffs: [`docs/project_decisions.md`](docs/project_decisions.md)

| ID | Decision |
|---|---|
| **D-001** | Tourism source: MEF Open Data API (MOT dataset) |
| **D-002** | Grain: national, monthly, international |
| **D-003** | Ingestion pattern: API → immutable raw snapshot |
| **D-004** | Dependency management: uv |
| **D-005** | Repo structure: stage-separated `src/` |
| **D-006** | Weather source: Open-Meteo ERA5 |
| **D-007** | Exchange source + 2019–2023 analysis window |
| **D-008** | Exchange CSV data-quality issues deferred to transform |
| **D-009** | Keep `staging` schema (ELT, not ETL) |
| **D-010** | Local Postgres auth `md5` for Power BI compatibility |

Highlights:
- **D-002** — tourism data is national-level, monthly, international arrivals only. Documented caveat: the MOT API does not expose per-zone data.
- **D-003** — extract saves a dated immutable snapshot; transform reads only from the snapshot. Reproducible even if APIs change.
- **D-007** — the analysis window is 2019–2023 because the NBC exchange archive ends Dec 2023. Honest scope.
- **D-010** — local Postgres auth uses `md5` because Power BI's bundled Npgsql 4.0.17 has known issues with Postgres 16's SCRAM. Not a production posture; a production setup would upgrade the BI driver.

---

## Data Quality & Limitations

> **Correlation, not causation.** The dashboard shows co-occurrence between tourist arrivals, local weather, and KHR/USD exchange-rate movements. It does not claim that weather or exchange rates caused changes in arrivals. The 2020–2021 collapse and 2022 recovery were driven by COVID-19 travel restrictions; weather is at most a seasonal factor in normal years.

**Source-level quality issues** (full detail in [`docs/data_quality_notes.md`](docs/data_quality_notes.md)):

- **Tourism:** API returns `year` and `number_of_tourists` as floats → cast to `int` then `str` in `extract_tourism.py`. `months` is a 3-letter abbreviation (`Jan`) → converted in SQL. 2025 Nov/Dec are missing (year not finished) — validation logs a warning, does not fail.
- **Weather:** daily values from a ~9–11 km ERA5 grid; coordinates snap to the nearest grid cell (both requested and returned are stored). `timezone=Asia/Phnom_Penh` is required — otherwise daily boundaries default to GMT.
- **Exchange:** UTF-8 BOM at file start (`encoding='utf-8-sig'`), dates in `M/D/YYYY` (`format='%m/%d/%Y'`), ~30 missing days in April 2008 (outside the window).

**Validation rules enforced:**
- null checks on critical fields, invalid month names rejected
- negative values rejected for tourists, rainfall, wind
- humidity constrained to 0–100%; temperature bounded to Cambodia-realistic range
- dates must be parseable and not in the future
- duplicate keys rejected: `(year, months)` for tourism, `(city, time)` for weather
- referential-integrity tests: no orphan FKs
- missing-month completeness test against a date spine (2019-01 → 2023-12 × 3 cities = 180 rows)

**Known limitations:**
- 2019–2023 window only (see D-007)
- tourism is national, not regional — zone-level analysis not possible with this source
- Power BI is a local `.pbix` in Import mode — manual refresh after new loads
- local Postgres auth uses `md5` (D-010)

**Future work:**
- migrate `sql/` transformations to **dbt** (modular models, tests, auto-generated lineage)
- CI/CD with GitHub Actions (run `pytest` on push)
- Streamlit or hosted Metabase dashboard as an alternative
- second tourism source for regional (zone-level) arrivals

---

## What I'd Tell Another Engineer

**The clean-room test is the most valuable thing in this repo.**

I cloned the repo into an empty directory and followed only the README. It failed — seven times. Each failure was a real reproducibility bug that no amount of local testing would have caught:

1. `scripts/` — the bootstrap scripts — had never been pushed
2. the exchange CSV was gitignored but required locally
3. Docker Compose derived the project name from the directory basename → the cleanroom clone was hitting the main stack's volumes (`CREATE SCHEMA` printed "already exists")
4. Airflow container runs as UID 50000; bind-mount folders created by Docker as root weren't writable (`PermissionError: /opt/airflow/logs/scheduler`)
5. `data/` folder ownership on fresh clone — Airflow couldn't write JSON snapshots
6. **UNIQUE constraints** on `raw.*` tables had been added via ad-hoc `psql -c` on Days 9/12/15 and were never saved to a `.sql` file → `ON CONFLICT` failed on a fresh clone (`InvalidColumnReference`)
7. Docker network half-attached after a port conflict (a partial `up`, then `down -v` + `up -d` fixes)

After fixing each in the repo and re-running: a fresh clone → **180 summary rows, 36/36 tests passing**.

**Interview takeaways:**
- *"A clean-room test is the only way to catch reproducibility bugs. My pipeline worked locally for weeks but was not reproducible by a stranger — the clean-room test found seven issues, each now fixed and documented."*
- *"`ON CONFLICT` needs a matching UNIQUE constraint. If the constraint was added via an ad-hoc `psql` command and never captured in the SQL bootstrap, a fresh clone has no constraint. Put it in a `.sql` file."*
- *"Docker Compose project name defaults to the directory basename — two clones with the same name share volumes. Fix: `COMPOSE_PROJECT_NAME=<unique>` in `.env`."*
- *"The Airflow image's container user is UID 50000. `chown 50000:0` the bind-mount folders — `chmod 777` is the anti-pattern."*
- *"`catchup=True` with a 2019 `start_date` and `max_active_runs=1` queues ~95 monthly runs. For testing, keep the DAG paused and trigger one manual run."*

---

## License

MIT — see [LICENSE](LICENSE).
EOF
