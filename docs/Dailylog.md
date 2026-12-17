# How to Run Airflow Init
docker compose up airflow-init

# start the airflow stack
docker compose up -d

# How to check airflow list(if forget the airflow password!)
 docker compose exec airflow-webserver airflow users list

# always befor went to bed:
docker compose down

# Check connection database by using Airflow's PostgresHook:
docker compose exec airflow-webserver python -c "
from airflow.providers.postgres.hooks.postgres import PostgresHook
try:
    hook = PostgresHook(postgres_conn_id='postgres_warehouse')
    conn = hook.get_conn()
    cursor = conn.cursor()
    cursor.execute('SELECT version();')
    print('✅ CONNECTION SUCCESSFUL!')
    print(f'PostgreSQL version: {cursor.fetchone()[0]}')
    cursor.close()
    conn.close()
except Exception as e:
    print(f'❌ CONNECTION FAILED: {e}')
"

# Log by regular terminal:

wsl -d Ubuntu
cd ~/projects/Tourism-And-Weather-Performance-Pipeline
source .venv/bin/activate

# How to run the scipts:

uv run python -m src.load.load_exchange_rate

# Airflow rejects visits:
docker compose ps
sudo chown -R 50000:0 logs/
refresh docker.....


# How to run sql folder muandully:

for f in sql/analysis/*.sql; do
    echo "=== Running: $f ==="
    docker compose exec -T postgres-warehouse psql -U warehouse -d tourism_weather_dw < "$f" | tail -n 5
done



# How to lock setup dashboard in pipeline ( BI X PSQL ):

Step 1 — Test the TCP password from your host with Python:

uv run python -c "
import psycopg2
conn = psycopg2.connect(host='localhost', port=5435, dbname='tourism_weather_dw', user='warehouse', password='warehouse')
print('✅ TCP connection succeeded with password \"warehouse\"')
conn.close()
"


 Step 2 — Check the auth method inside Postgres


 docker compose exec postgres-warehouse cat /var/lib/postgresql/data/pg_hba.conf | grep -v '^#' | grep -v '^$'



Step 3 — If it shows scram-sha-256, switch to md5 for local dev

 # 1. Re-hash warehouse password using md5
docker compose exec postgres-warehouse psql -U warehouse -d tourism_weather_dw -c "SET password_encryption = 'md5'; ALTER USER warehouse WITH PASSWORD 'warehouse';"

# 2. Switch host auth method from scram-sha-256 to md5
docker compose exec postgres-warehouse sed -i 's/scram-sha-256/md5/g' /var/lib/postgresql/data/pg_hba.conf

# 3. Reload Postgres config (no container restart needed)
docker compose exec postgres-warehouse psql -U warehouse -d tourism_weather_dw -c "SELECT pg_reload_conf();"



