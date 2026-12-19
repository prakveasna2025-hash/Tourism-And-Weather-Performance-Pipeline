 # connection database by using Airflow's PostgresHook:
"I tested the database connectivity by using Airflow's PostgresHook inside the container. This bypasses local browser restrictions and proves that the Airflow executor can successfully authenticate and run SQL against the warehouse."


# Why? (Interview Gold): In modern Data Engineering (like the Medallion Architecture), this is the difference between Bronze, Silver, and Gold layers.

Raw (Bronze): Data exactly as it came from the API/CSV (often all text strings or messy JSON).

Staging (Silver): Cleaned data. Types are cast (e.g., text "596241" becomes integer 596241, text "Jan" becomes date 2018-01-01), nulls are handled, and deduplication happens.

Analytics (Gold): The final aggregated tables, joined together, ready for BI tools.


# "Why make every column in the raw layer TEXT?"
"To ensure the ingestion pipeline never fails. If a CSV has a missing value or a typo in a date, inserting into a DATE column will crash the pipeline. By loading everything as TEXT, we can safely capture the bad data in the raw layer and handle/filter it during the Staging transform."


# "How did you organize your database schemas?"
"I used a three-tier architecture: raw (immutable string data), staging (typed, deduplicated data), and analytics (dimensional models ready for BI). This separates concerns and makes debugging much easier."

# Why do we need a Date Dimension? (Interview Gold)
If you just store 2023-11-17 as a date in a fact table, every time an analyst wants to know "How many tourists arrived on weekends?", they have to write complex date math in their SQL. By creating a dim_date table, we pre-calculate attributes like year, month, day_of_week, and is_weekend. Analysts can just do a simple JOIN and WHERE is_weekend = TRUE.


# Why do we do confirm the base tables exist in PostgreSQL? (Interview Focus)

In a real data pipeline, you never assume the database state. A previous script might have failed silently, or you might be connected to the wrong environment. Always write verification queries to confirm your DDL (Data Definition Language) actually applied.


# "Why do we create a Date Dimension instead of just storing the date in the fact table?"

"To avoid complex date math in queries. If an analyst wants weekend data, they just join to dim_date and filter WHERE is_weekend = TRUE. It also provides a centralized, consistent calendar for all reporting."

# Why build the dimensions before the Fact tables?"

"Because Fact tables rely on the dimensions. A Fact table needs date_id and location_id as Foreign Keys. If the dimension tables don't exist yet, you can't enforce referential integrity on the Fact tables."


# What does ON CONFLICT DO NOTHING do?"

"It makes the SQL script idempotent. If the pipeline runs twice, it won't fail trying to insert duplicate cities or dates. It just skips them."


# How do you handle a dirty CSV with encoding issues?"

"If a file has a UTF-8 BOM (Byte Order Mark), it adds an invisible character to the first column name. I always read CSVs with encoding='utf-8-sig' in pandas to strip it out automatically."

# Explain how your HTTP client handles API failures."

"I use urllib3.Retry mounted to a requests.Session. It automatically retries on 429 and 5xx errors with exponential backoff (1s, 2s, 4s) to handle temporary network blips and rate limits. I also enforce a 10-second timeout to prevent hanging."

# How do you handle file paths in Python?"

"I never hardcode absolute paths. I use pathlib.Path(__file__).resolve().parent to dynamically resolve the project root, making the code portable across any environment."

# "What is an Upsert and why use it?"

"Upsert means Update or Insert. It's used to make a pipeline idempotent. Instead of risking duplicate rows when a pipeline reruns, the ON CONFLICT DO UPDATE clause checks if the row exists and updates it, or inserts it if it's new."

# How do you load 100,000 rows into PostgreSQL efficiently in Python?"

I would not use a for loop with individual INSERT statements, as that causes massive network overhead. I use psycopg2.extras.execute_values to batch the rows into a single bulk insert command."

# How do you handle database secrets in your code?"

"I use python-dotenv. Credentials are stored in a local .env file which is included in .gitignore, so they are never pushed to version control."

# How do you handle API pagination in Python?"

"I use a while loop that checks the total_pages metadata returned in the API response. I append the data from each page into a list and increment the page counter until I've reached the last page."

# Why did you cast the API floats to strings before loading?"

"The JSON API returned years as 2018.0 (floats). Since my raw database column is TEXT, loading floats directly introduces a decimal point that will break future joins. Casting to int then str cleans the data before insertion."

# What the different between API and CSV?

When you use a CSV: Best for historical backfills, one-time bulk exports, or data shared by teams that work in spreadsheets. Because it's a single file, you get all rows at once, though you have to manually replace the file when new data arrives.

When you use an API: Best for recurring, automated pipelines (like daily weather or monthly tourism stats). Instead of downloading a new file every month, your script asks the server for updates—though you have to write extra logic (like pagination loops and retry handlers) to fetch the data reliably.


# "How do you handle outliers in your data pipelines?"

"I first ask if the outlier is a data error or a real-world event. For example, in tourism data, the COVID-19 drop in 2020 is a real structural break, not an error. I avoid automated statistical rejection and instead rely on business rules for validation."

# What happens if your pipeline runs before the end of the month?"

"My validation script checks for missing months and logs a warning. It doesn't crash the pipeline; it simply processes the data available up to that day."

# Where do you put validation logic in your repo?"

"In the src/transform/ folder. Validation is the first step of the 'T' in ELT. Extractors should just grab data; transforms should validate and clean it."

🎯 Interview Takeaway
If an interviewer asks: "Do you validate all your data sources the same way?"

Say this:
"No. I tailor validation to the risk profile of the source. For a static historical CSV, I focus on structural integrity—checking that the file format, encoding, and date parsing are correct. For a live API, I focus on pagination completeness, schema drift, and logical constraints like ensuring we don't have negative numbers or missing periods. In both cases, I use domain knowledge to avoid dropping real-world anomalies like the COVID-19 pandemic."


# How do you handle type casting from an API to a database?"

"Weather APIs often re-run their global models (like ERA5) to improve historical accuracy. An Upsert allows the pipeline to overwrite the old data with the newly calibrated data automatically."


# "How do you scale a data pipeline to handle multiple sources or locations?"

"I use config-driven development. Instead of writing a new script for every city, I define the cities and their parameters in a centralized dictionary or YAML file, and my extractor loops through them."

# "What happens if the business asks you to add a new city tomorrow?"

"Because of the refactored config-driven architecture, adding a new city takes exactly one line of code (adding the city name and coordinates to the dictionary). The extraction, validation, and loading logic remain untouched."

# "Why is hardcoding parameters considered an anti-pattern?"

"Hardcoding means you have to modify and redeploy the core logic every time a business requirement changes. It increases the risk of introducing bugs. Externalizing config separates the 'what' from the 'how'."


#  Interview Takeaway
If an interviewer asks: "Why does your pipeline work locally but fail when deployed to Docker/Airflow?"

Say this:
"It's almost always a networking issue with localhost. When running locally, localhost points to the host machine where the database is exposed on a mapped port. But inside a Docker container, localhost points to the container itself. To fix it, I use the Docker Compose service name (like postgres-warehouse) as the hostname and the internal container port (5432) instead of the externally mapped port (5435)."



# What are the first things you check when validating a new dataset?"

I perform structural validation first. I check for schema conformance (are all expected columns present?), row count (is the data volume reasonable?), nulls in critical columns, and duplicates based on the primary/unique keys."


# How do you test your validation logic?"

I use pytest and pytest.fixture to create dummy Pandas DataFrames. I write happy-path tests to ensure valid data passes, and I use pytest.raises() to intentionally inject bad data (like nulls or duplicates) to prove the validation functions actually catch them."

# Why is failing fast important in a pipeline?"

If bad structural data gets past the validation layer, it can corrupt the staging tables or cause the analytical layer to crash. Failing fast at the structural layer prevents bad data from propagating downstream."


# What is data reconciliation and why is it important?"

Reconciliation is checking that the number of rows loaded into the warehouse matches the number of rows extracted from the source. It proves data completeness. Without it, you could silently lose data due to network drops or database constraints and never know."


# "How do you ensure your pipeline fails loudly on bad data?"

I build explicit validation functions that raise ValueError with detailed, human-readable messages. If a date is in the future or a value is negative, the Airflow task fails immediately, and the log tells the engineer exactly which column and row caused the issue."


# How do you structure a pipeline that relies on multiple data sources?"

I use a fan-out/fan-in architecture. I extract all the sources in parallel to save time. Then, I use a barrier task (validation) that depends on all the parallel extracts finishing successfully. This ensures I don't lo


# What happens if one of your parallel extract tasks fails?"

Because of the barrier validation task, the pipeline will halt before loading. The downstream load task will be marked as 'upstream_failed' and won't execute. This prevents data corruption."


# Why separate the Extract and Load tasks instead of doing both in one Python script?"

In orchestration, separation of concerns is key. If the database is down, I want to retry just the Load task without wasting time and API rate limits re-running the Extract task. It also allows me to parallelize extraction while keeping loads manageable."



# How do you handle pipeline backfills without crashing your database?"

I set max_active_runs=1 on the DAG. This forces Airflow to process backfill dates sequentially rather than spawning 50 parallel runs that exhaust database connection pools."


# How do you pass data between Airflow tasks?"

I use XComs by returning values from @task functions. However, because XComs are saved as JSON, I always ensure the returned data is JSON-serializable, converting Pandas Timestamps or Numpy arrays to native Python strings and ints first."


# What happens if one of your parallel extract tasks fails?"

The downstream validation task acts as a barrier. It will not run until all extracts succeed. The failed extract will retry 3 times with exponential backoff. If it still fails, the pipeline halts without loading partial data."

#  Why an Audit Table? (Interview Gold)

If your pipeline runs 100 times a day, how do you know which runs succeeded and how long they took? You create an audit table. Every time a pipeline runs, it writes a row to this table saying: "I started at 10:00, finished at 10:05, loaded 1,826 rows, and status was SUCCESS." This is exactly what production Data Engineers do to monitor pipelines.
  

# How do you pass large datasets between Airflow tasks?"

I don't pass them directly via XCom, as it will bloat the metadata database and cause JSON serialization errors. Instead, I save the dataset to a file (like JSON or Parquet) in an S3 bucket or local disk, and pass the file path and row count through XCom."


# What is data_interval_start in Airflow?"

It represents the start of the time window that the DAG run is responsible for. I use it to make my pipelines incremental—extracting only the data that falls within that specific window instead of pulling the entire history every time."

# How do you monitor the success of your pipelines?"

I build an audit table (e.g., pipeline_runs) into the data warehouse. Every time a DAG runs, it writes a row with the run ID, status, row count, and error messages. This makes it easy to query and build dashboards for data pipeline health."

# Watermark vs. Schedule

Schedule-based (Day 22): "The calendar says it's January 2019, so I will fetch January 2019 data." If your pipeline breaks for 3 days and you restart it, Airflow will run the missed days. But what if you run a manual run? It fetches today's window.

Watermark-based (Day 23): "Let me ask the database: What is the maximum date you currently have? Okay, 2023-12-31? Then I will only fetch 2024-01-01 to today." This is the most bulletproof way to ensure you never miss data and never duplicate data, even if your Airflow schedule gets messed up.


# How do you handle incremental data loads in your pipeline?"

I use a watermark strategy. Before extracting, the pipeline queries the destination database for the maximum loaded date. It then uses that date as the start date for the API call, ensuring we only fetch new or changed data."


# How do you handle overlapping or duplicate data from incremental loads?"

I always implement an Upsert (ON CONFLICT DO UPDATE) at the load stage. If the watermark causes an overlap (e.g., fetching the same day twice), the database will update the existing record rather than throwing a primary key violation."


# What is the difference between full-refresh and incremental loading?"


Full-refresh truncates and reloads the entire table. It's simple but slow and expensive. Incremental loading only fetches data since the last successful run. It's much faster and cheaper, but requires more complex logic (watermarks, upserts)."


# How do you backfill a new pipeline without crashing your database?"

I set max_active_runs=1 on the DAG. This forces Airflow to process historical dates sequentially rather than spawning dozens of parallel runs. I also ensure my loaders use Upserts."


# If a pipeline crashes, how do you safely rerun it?"

Because I use a Watermark strategy (querying MAX(date)) and an Upsert strategy (ON CONFLICT DO UPDATE), the pipeline is idempotent. Rerunning it only fetches missing data and safely updates overlapping data."

# Why not pass the DataFrame via XCom?"

XComs are stored in Airflow's metadata database. Passing thousands of rows will bloat the DB and crash the worker with serialization errors. I save the data to JSON/Parquet and pass the file path instead."

# How does Airflow execute a historical backfill?"

Airflow creates a separate DAG Run for every interval between the start_date and the current date. In the UI, you see them as queued (empty) boxes. By setting max_active_runs=1, Airflow ensures these backfill runs execute sequentially, starting from the oldest date, preventing database overload."


# What is a Star Schema and why use it?"

A Star Schema is a dimensional model with a central Fact table containing metrics and foreign keys, surrounded by Dimension tables containing descriptive attributes. It's optimized for fast analytical queries (OLAP) because it minimizes complex joins."

# What is the difference between a Fact and a Dimension?"

In dimensional modeling (such as a Star Schema), Fact tables store the measurable events or numbers of a business process, while Dimension tables store the descriptive context ("who, what, where, when, and why") that gives those numbers meaning.

# What is 'grain' in a data warehouse?"

Grain is what a single row in a table represents. For example, a daily weather table has a daily grain, while a tourism table has a monthly grain. You must align grains before joining tables, otherwise you get data duplication (fan-out)."

# How do you align daily data with monthly data?"

I aggregate the daily data to the monthly level using GROUP BY on the year and month, and apply functions like AVG() or SUM(). Then I can join it safely to the monthly tables."

# Why round decimal numbers in SQL?"

To reduce floating-point noise and present clean, readable metrics to business stakeholders. I typically use NUMERIC(8,2) to ensure exact precision."


#  Why do we test the database? (Interview Gold)

In the real world, you don't just test your Python code; you test the data itself. This is called Data Observability.
We will use pytest (which we set up on Day 12) to run SQL queries against our PostgreSQL warehouse. If a query finds bad data (like a negative tourist count), the test fails and alerts the Data Engineer.

# "How do you test the data in your warehouse?"

I write automated tests that query the warehouse using assertions. For example, I check for impossible values (like negative rainfall), future dates, and duplicate primary keys. If any assertion fails, the CI/CD pipeline blocks the deployment."

# Your tests pass locally but fail in the CI/CD pipeline. Why?"

It's usually a network context issue. My local test might point to localhost:5435, but the CI/CD runner expects to connect via the Docker internal network (e.g., postgres-warehouse:5432). I fix this by using environment variables for database connections."

# Why test for unique keys?"

Because duplicates destroy analytical accuracy. If a fact table has duplicate rows due to a failed Upsert, any SUM() or AVG() calculation will be inflated and wrong."

# How do you detect orphan fact records?"

Anti-join: LEFT JOIN the fact table to the dimension and count rows where the dimension's key is NULL. Anything returned is an orphan and breaks downstream joins."

# How do you test that your monthly table has no gaps?"

I generate a date spine — every expected (year, month, location) combination — and anti-join it against the summary table. Any missing rows reveal silent pipeline failures."

# How do you test extractors without hitting the API?"

I use pytest's monkeypatch to inject fake JSON responses, so tests are fast, deterministic, and verify the parsing/transformation logic separately from network availability."

# How do you confirm bad data is caught?"

I inject bad values — negative rainfall, 150% humidity, impossible temperatures, invalid months — and assert either that they're filtered out or that a ValueError is raised. Testing the failure path is as important as the happy path."

# How do you calculate month-over-month growth in SQL?"

Use LAG(metric) OVER (ORDER BY year, month) to fetch the previous month's value, then compute (current - prev) / prev * 100, guarded with CASE for NULL/zero denominators."

# Why use RANK() instead of ROW_NUMBER()?"

RANK() gives tied values the same rank (and skips the next rank), which is correct for 'top N' queries. ROW_NUMBER() arbitrarily breaks ties, which can misrepresent the data."

# When would you use AVG vs SUM?"

Use AVG for rates/intensities like temperature or exchange rate; use SUM for additive flows like rainfall or tourist counts. Mixing them up is a classic analytical bug."

# How do you measure seasonality or variability in SQL?"

Use STDDEV_SAMP or STDDEV_POP alongside AVG, grouped by month, to see how variable each period is across years."

# How is YoY different from MoM in SQL?"

MoM uses LAG(x, 1), YoY uses LAG(x, 12). YoY removes seasonality — critical for tourism where December is always a peak. But LAG(12) requires the monthly series to have no gaps, or it silently grabs the wrong month."

# How do you verify your monthly series is gap-free?"

A completeness test against a date spine: cross-join every expected month with every location, anti-join against the actual table, assert zero missing. I run this in pytest as part of the CI suite."

# Why use STDDEV_SAMP alongside AVG?"

 The average hides instability. Two months can have the same average exchange rate but very different behavior — one flat, one volatile. STDDEV_SAMP tells you which is which.

# Your Power BI chart shows the same value for every category — why?"

The dimension column on the axis has no relationship to the fact/summary table, so Power BI evaluates a grand total. Fix: create the grouping column directly on the fact/summary table or add the missing relationship."

# Why didn't you transform the data in Power Query?"

Cleaning and joining live in the warehouse (ELT). Power BI only does presentation: relationships, calculated columns for labels/sort, and DAX measures for dynamic aggregation."

# Why Mermaid instead of a PNG architecture diagram?"

Mermaid is text — it diffs in Git, renders natively on GitHub, and lives next to the code it describes. A PNG goes stale the moment a table is renamed."


# What limitations would you flag in this project?"

Three: (1) the analysis window is 2019–2023 because the exchange-rate archive ends 2023-12; (2) tourism is national-only so it is replicated across the 3 location rows; (3) local auth uses md5 for Power BI compatibility. Each is documented in project_decisions.md rather than hidden."


# How do you prove your project is reproducible?"

Clean-room test: clone into an empty directory, follow only the README. No local .env, no pre-existing data, no old Docker volumes. If something fails, the README is incomplete — fix the repo, commit, push, re-pull, re-test."

# What bugs does a clean-room test catch that normal testing misses?"

Bugs that only exist on a fresh machine: ad-hoc DB commands that were never saved to SQL, gitignored files the code depends on, Compose project-name collisions, Docker container UID/permission mismatches, half-attached networks. None of these exist on your laptop."


# Your UPSERTs fail on a fresh clone with InvalidColumnReference: no unique or exclusion constraint matching the ON CONFLICT specification. Why?"

ON CONFLICT requires a matching UNIQUE constraint. If the constraint was added via an ad-hoc psql command and never captured in the SQL bootstrap, a fresh clone has no constraint. Fix: put the ALTER TABLE ... ADD CONSTRAINT UNIQUE in a .sql file included in bootstrap_db.sh."

# Why keep the DAG paused during a cleanroom test?"

catchup=True with a 2019 start_date queues ~95 monthly runs. Combined with retries + exponential backoff, a single failing task can hold the run for 10+ minutes. For testing: keep DAG paused, trigger one manual run. For backfilling: let it run, but watch the scheduler."

# Why chown 50000:0 instead of chmod 777?"

The Airflow image's container user is UID 50000 (AIRFLOW_UID=50000). Bind-mount folders created by Docker as root aren't writable by UID 50000. Matching ownership to the container UID is the correct fix — chmod 777 works but is an anti-pattern that masks permission problems."


