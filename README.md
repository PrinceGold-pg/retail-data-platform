# Online Retail Data Platform

A data pipeline for an online retail company. It **extracts** data from a read-only PostgreSQL source (Supabase, schema `shop`), **loads** it incrementally into a local PostgreSQL warehouse, and **transforms** it with dbt into a tested star schema used for business analysis.

## Architecture

```mermaid
flowchart LR
    A[(Source DB<br/>Supabase PostgreSQL<br/>schema: shop<br/>read-only)] -->|Python extract<br/>chunked, incremental| B[(Warehouse: staging<br/>raw copies)]
    B -->|dbt staging models<br/>clean and standardise| C[(staging_models<br/>stg_* views)]
    C -->|dbt marts| D[(analytics<br/>star schema)]
    D --> E[SQL analysis<br/>5 business questions]
```

Warehouse ERD, grain and design decisions: see [docs/warehouse_erd.md](docs/warehouse_erd.md).
Problems found in the source data and how each was handled: see [docs/data_quality.md](docs/data_quality.md).

![dbt lineage graph](docs/lineage_graph.png)

## Extraction approach: Python (Option 1)

I chose Python because it gives full control over incremental logic, logging and retries, and every behaviour is visible in code and logs.

| Requirement | How it is done |
|---|---|
| Full load for small tables | `categories`, `products`: truncate and reload inside one transaction (all or nothing) |
| Incremental load | `customers`, `addresses`, `orders`, `order_items`, `payments`: only rows with `updated_at >= watermark` |
| Watermark | Stored per table in `staging.etl_watermark`; it is never allowed to move past the current time |
| No duplicates | `INSERT ... ON CONFLICT (primary key) DO UPDATE`, so re-runs are idempotent |
| Chunked reads | Streamed from the source in chunks of 5,000 rows |
| Logging | `logs/pipeline_YYYYMMDD.log` (start, end, rows read, rows loaded, errors) and a `staging.pipeline_run_log` table |
| Retries | Connections and each table load retry 3 times with a 5 second wait |
| Read-only source | The pipeline only ever runs `SELECT` on the source |

### Failure and recovery (real log from this project)

A source connection failed because the host name could not be resolved. The pipeline logged a warning, retried, and succeeded on the next attempt without manual action:

```
WARNING | source connection test failed (attempt 1/3): could not translate host name ... to address
INFO    | source connection OK
INFO    | START categories (mode=full)
```

If a table still fails after all retries, the failure is written to `staging.pipeline_run_log` with the error message, the other tables still run, and the process exits with a non-zero code. Because loads are idempotent and the watermark only moves after rows are committed, the fix is simply to re-run `python src/main.py`.

A real bug was also found and fixed: 15 `order_items` had a future `updated_at`, which pushed the watermark into the future and would have skipped genuine updates. The watermark is now capped at the current time (see data quality report, item 9).

## Setup

Requirements: Python 3.11 or newer, a local PostgreSQL server, and Git.

```
git clone <this-repo-url>
cd retail-data-platform
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env
```

1. Create an empty database named `retail_dw` in your local PostgreSQL.
2. Fill in `.env` with the source credentials (from the instructor) and your warehouse credentials. Never commit `.env`.
3. Copy `dbt_project/profiles.yml.example` to `dbt_project/profiles.yml` and put your warehouse password in it (this file is git-ignored).

## How to run

```
# 1. Create the staging tables (once)
python src/main.py --init

# 2. Extract and load (run again any time; only changed rows move)
python src/main.py
python src/main.py --tables orders payments     # optional: specific tables
python src/main.py --full-refresh               # optional: ignore watermarks

# 3. Transform and test with dbt
cd dbt_project
dbt seed
dbt run
dbt test

# 4. Browse the docs and lineage graph
dbt docs generate
dbt docs serve

# 5. Business analysis (from the project root)
cd ..
python src/query.py sql/analysis_queries.sql
```

## Data model

- **Fact tables:** `fact_order_items` (incremental, one row per valid order item) and `fact_payments` (one row per payment attempt)
- **Dimensions:** `dim_customer`, `dim_product`, `dim_date`, `dim_payment_method` (built from the `payment_methods` seed), all with surrogate keys
- **Tests:** 32 dbt tests (`unique`, `not_null`, `relationships`, `accepted_values`), all passing

## Business analysis

The five questions are answered in [sql/analysis_queries.sql](sql/analysis_queries.sql), each with a one-line interpretation: monthly revenue with month-over-month change, top 5 products per category, customer lifetime value tiers, payment success rate by method, and new versus returning customers per month.

## Project structure

```
retail-data-platform/
├── src/                 Python pipeline (config, db, extract, load, logger, main, query)
├── sql/                 warehouse_ddl.sql and analysis_queries.sql
├── dbt_project/         sources, staging models, marts, seed, tests
├── docs/                warehouse ERD, data quality report, lineage graph
└── logs/                run logs (git-ignored)
```
## AI assistance disclosure

I used an AI assistant (Claude) during this project for code scaffolding, drafting documentation, and debugging. I ran every command myself, explored the source data, found the data quality problems documented in `docs/data_quality.md`, and tested and validated the pipeline, the dbt models and the analysis results.

## Tests

- **Pipeline:** `python tests/test_watermark.py` checks that a watermark can never move into the future (the bug found in `order_items`), keeps the latest timestamp, and handles missing values.
- **Data:** `dbt test` runs 32 data tests on the staging and mart models.
