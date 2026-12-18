# Architecture

## Data Flow

```mermaid
flowchart LR
    subgraph Sources
        MOT[MOT Tourism API<br/>via MEF Open Data]
        OM[Open-Meteo Historical API<br/>ERA5 reanalysis]
        NBC[NBC Exchange Rate CSV<br/>via MEF Open Data]
    end

    subgraph Extract[src/extract]
        ET[tourism.py]
        EW[weather.py]
        EE[exchange_rate.py]
    end

    subgraph Validate[src/transform]
        VT[validate_tourism.py]
        VW[validate_weather.py]
        VU[validation_utils.py]
    end

    subgraph Load[src/load]
        LT[load_tourism.py]
        LW[load_weather.py]
        LE[load_exchange_rate.py]
    end

    subgraph Warehouse[PostgreSQL tourism_weather_dw]
        RAW[(raw schema)]
        ANA[(analytics schema)]
    end

    subgraph Orchestration[Apache Airflow]
        DAG[cambodia_tourism_weather_pipeline]
    end

    subgraph BI[Power BI]
        PB[Pipeline-Visual.pbix]
    end

    MOT --> ET --> VT --> LT --> RAW
    OM --> EW --> VW --> LW --> RAW
    NBC --> EE --> LE --> RAW
    RAW -->|SQL 06-09| ANA
    DAG -.orchestrates.-> Extract
    DAG -.orchestrates.-> Validate
    DAG -.orchestrates.-> Load
    ANA --> PB
```

## Airflow DAG

![Airflow DAG](images/airflow_dag.png)

## Layers

| Layer | Location | Purpose |
|---|---|---|
| Raw | `raw` schema | Immutable text data straight from sources |
| Analytics | `analytics` schema | Typed facts, dimensions, aggregations, summary table |
| Orchestration | Airflow DAG | Parallel extracts, validation barrier, single load, audit |
| BI | Power BI | Dashboard on top of the analytics summary |
