#!/usr/bin/env bash
set -euo pipefail
docker compose exec -T airflow-webserver airflow connections add postgres_warehouse \
  --conn-type postgres \
  --conn-host postgres-warehouse \
  --conn-port 5432 \
  --conn-login warehouse \
  --conn-password warehouse \
  --conn-schema tourism_weather_dw || true
