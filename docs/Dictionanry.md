# What does mount mean!
In the context of software development, Docker, and data pipelines (like your project setup on Day 5 shown in your roadmap), mounting (or a volume mount) means linking a folder or file from your physical computer (the host machine) directly into a running Docker container.

How It Works
Normally, everything inside a Docker container is isolated—it lives inside its own virtual file system. If you write code on your computer, the container cannot see it by default.

When you mount a folder (like your dags/ or include/ folders):

You create a bridge between your local Windows machine and the Linux container.

Any changes you save on your local machine instantly appear inside the container without needing to rebuild or restart the whole Docker image.

Why It Matters for Airflow (Day 5)
In your project roadmap, mounting the dags/ folder means Airflow can automatically read and execute the Python DAG files you write in your local code editor (like Visual Studio Code) without you having to manually copy-paste them into the container every time.


# "How do you manage database credentials in your DAGs?"
"I never hardcode them. I store the host, port, and password in an Airflow Connection. In the code, I just pass the conn_id to a PostgresHook, and Airflow handles the authentication securely."

# "How does Airflow talk to your database?"
"Via Provider Packages. I use apache-airflow-providers-postgres which gives me the PostgresHook and PostgresOperator."

# "What is the difference between the Airflow metadata DB and the warehouse DB?"

"Metadata DB stores DAG run history and connections (e.g., postgres-metadata). The Warehouse DB stores the actual analytical data (e.g., postgres-warehouse)."

# "Why did you mount an include/ folder?"

"To keep the dags/ folder clean. dags/ should only contain DAG files. Complex SQL queries, CSV lookup tables, or Python helper scripts go in include/ so Airflow doesn't waste time parsing them as DAGs."


# Why do we use schemas?
In PostgreSQL, a "schema" is like a folder inside your database. Instead of throwing all tables into the default public schema, we organize them by their data maturity:

raw: Exact copies of the source data (API responses, CSVs). No transformations.

staging: Intermediate tables where we clean, cast types, and handle nulls.

analytics: Final, business-ready tables (facts and dimensions) that Power BI or data scientists will query.

# what ingestion refering:
In data engineering, ingestion is the process of pulling raw data from external sources (like APIs, CSV files, or external databases) and loading it into your own storage system or data warehouse (like your PostgreSQL database) so your pipeline can work with it.

# what data warehouse refer to:
A data warehouse is a central database designed specifically for storing, organizing, and analyzing historical data collected from multiple different sources (like APIs, CSV files, and business apps).

# How do you test your data pipelines?"

I write unit tests for isolated transformation logic using pytest, such as date-parsing utilities. For integration tests, I verify idempotency by running the loader twice against a local database to ensure row counts remain identical."

# Why use --dev when installing pytest?"

To separate development dependencies from production dependencies. When deploying to a server, you only want to install what's needed to run the pipeline, not the testing frameworks."


# What is validation mean?

Data validation is the process of checking that data is accurate, complete, and meets defined rules before it is stored, processed, or used for analysis. Think of it as a quality-control gatekeeper that catches bad data at the door before it corrupts downstream tables, dashboards, or models.


# Latgitude and Longitude

Latitude (lat): Measures how far north or south a point is from the Equator (0°), ranging from 90°S (-90) at the South Pole to 90°N (+90) at the North Pole. Lines of latitude run east-west parallel to the Equator.

Longitude (lon): Measures how far east or west a point is from the Prime Meridian (0°, passing through Greenwich, London), ranging from 180°W (-180) to 180°E (+180). Lines of longitude run north-south from pole to pole.

# Interation Mean:

In a data pipeline, an iteration is a single pass or cycle through a repeating process—such as processing one item in a list, running one batch of records, or executing one scheduled run of a pipeline.

# What is Dynamic Task Mapping in Airflow?"

It allows a single task definition to be expanded into multiple parallel task instances at runtime based on a list of inputs. I used it to fetch weather data for multiple cities simultaneously using .expand()."

# Why use .expand() instead of a Python for loop inside a task?"

If a loop runs inside a single task, a failure in one iteration fails the whole task. With .expand(), each iteration gets its own isolated task. If one city fails, the others can still succeed, and I can retry just the failed task."


# Why did your local script work, but the Airflow Docker task failed to connect to the DB?"

Inside a Docker container, localhost refers to the container itself, not the host machine. To reach another container, you must use the Docker Compose service name (e.g., postgres-warehouse) and the internal container port (e.g., 5432)."


# Monitor mean:

In data engineering, to monitor means continuously watching, measuring, and alerting on the health, performance, and data quality of your pipelines, orchestrators, and databases—so you catch silent failures or bad data before downstream users or dashboards notice.


# Serialization mean:

Serialization is the process of converting an in-memory object or complex data structure (like a Pandas DataFrame, a Python dictionary, or a Timestamp object) into a standardized format—such as JSON, CSV, Parquet, or a raw byte stream—so it can be stored on disk, saved in a database, or sent over a network to another program.

# How do you backfill a new pipeline without crashing your database?"

I set max_active_runs=1 on the DAG. This forces Airflow to process historical dates sequentially rather than spawning dozens of parallel runs. I also ensure my loaders use Upserts."

# Your Airflow task keeps failing with an old error even after you pushed a fix. What do you do?"

Airflow often caches Python bytecode (__pycache__). I clear the cache on my local disk, restart the Airflow scheduler and workers, and clear the task instance in the UI."


# How do you handle an API that returns 0 rows for a specific time window?"


I add guard clauses (if not data: return) in my validation and load functions. An empty batch is not an error; it just means there is no new data to process, so the pipeline should gracefully skip it and continue."

# Wondow Function:

1. LAG() window function — lets you look at the previous row (previous month) without a self-join. Used to compute Month-over-Month (MoM) percentage change.

2. RANK() window function — ranks each month by tourist arrivals so you can find the "top months." Unlike ROW_NUMBER(), RANK() gives ties the same rank.


# Scram-sha-256 vs md5:

Postgres auth methods (scram-sha-256 vs md5): PostgreSQL 16 defaults to SCRAM; older drivers (Power BI's Npgsql 4.0.17) can fail against it even with the right password.


# Cashed Credentials:

Power BI and Windows Credential Manager remember failed logins. Fixing the server doesn't help until the cache is cleared.