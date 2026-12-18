#!/usr/bin/env bash
set -euo pipefail
for f in sql/07_load_fact_tables.sql sql/08_monthly_aggregations.sql sql/09_monthly_tourism_weather_summary.sql; do
  echo "Running $f"
  docker compose exec -T postgres-warehouse psql -U warehouse -d tourism_weather_dw < "$f"
done
