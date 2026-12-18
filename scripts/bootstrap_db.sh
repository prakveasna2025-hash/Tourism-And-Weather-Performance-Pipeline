#!/usr/bin/env bash
set -euo pipefail
for f in sql/01_create_schemas.sql sql/02_create_raw_tables.sql sql/02b_add_raw_constraints.sql sql/03_create_dim_date.sql sql/04_create_dim_location.sql sql/05_create_pipeline_runs.sql sql/06_create_fact_tables.sql; do
  echo "Running $f"
  docker compose exec -T postgres-warehouse psql -U warehouse -d tourism_weather_dw < "$f"
done
