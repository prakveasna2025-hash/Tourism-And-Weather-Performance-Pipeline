CREATE TABLE IF NOT EXISTS analytics.pipeline_runs (
    run_id SERIAL PRIMARY KEY,
    dag_run_id TEXT NOT NULL,
    pipeline_name TEXT NOT NULL,
    status TEXT NOT NULL, -- 'STARTED', 'SUCCESS', 'FAILED'
    rows_loaded INTEGER,
    error_message TEXT,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP
);