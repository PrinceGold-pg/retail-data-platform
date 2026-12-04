"""Pipeline entry point.

Usage:
  python src/main.py --init            # create staging tables from sql/warehouse_ddl.sql
  python src/main.py                   # normal run (full for small tables, incremental for others)
  python src/main.py --full-refresh    # ignore watermarks and reload everything
  python src/main.py --tables orders payments
"""
import argparse
from datetime import datetime, timezone
from config import ROOT, TABLES
from logger import get_logger
from db import source_engine, warehouse_engine, check_connection, with_retries
from extract import extract_chunks
from load import (get_watermark, set_watermark, truncate, reflect,
                  upsert_chunk, log_run)

log = get_logger()

def init_warehouse(wh):
    ddl = (ROOT / "sql" / "warehouse_ddl.sql").read_text()
    with wh.begin() as conn:
        conn.exec_driver_sql(ddl)
    log.info("Warehouse staging schema initialised")

def _newer(a, b):
    now = datetime.now(timezone.utc)
    if b is not None and b > now:   # never let a watermark move into the future
        b = now
    return b if a is None or (b is not None and b > a) else a

def run_table(src, wh, table, cfg, full_refresh):
    pk, mode = cfg["pk"], cfg["mode"]
    started = datetime.now(timezone.utc)
    rows_read = rows_loaded = 0
    log.info(f"START {table} (mode={mode}{', forced full' if full_refresh else ''})")
    tbl = reflect(wh, table)
    try:
        if mode == "full" or full_refresh:
            # truncate + reload inside ONE transaction: all-or-nothing
            with wh.begin() as conn:
                truncate(conn, table)
                max_ts = None
                for chunk in extract_chunks(src, table, pk):
                    rows_read += len(chunk)
                    rows_loaded += upsert_chunk(conn, tbl, chunk, pk)
                    max_ts = _newer(max_ts, chunk["updated_at"].max())
                if max_ts is not None:
                    set_watermark(conn, table, max_ts)
        else:
            with wh.connect() as conn:
                watermark = get_watermark(conn, table)
            log.info(f"{table}: watermark = {watermark}")
            max_ts = watermark
            for chunk in extract_chunks(src, table, pk, watermark):
                rows_read += len(chunk)
                with wh.begin() as conn:  # commit per chunk; watermark moves with the data
                    rows_loaded += upsert_chunk(conn, tbl, chunk, pk)
                    max_ts = _newer(max_ts, chunk["updated_at"].max())
                    set_watermark(conn, table, max_ts)
        with wh.begin() as conn:
            log_run(conn, table, mode, "success", rows_read, rows_loaded, started)
        log.info(f"END   {table}: read={rows_read} loaded={rows_loaded}")
    except Exception as exc:
        log.error(f"FAIL  {table}: {exc}")
        try:
            with wh.begin() as conn:
                log_run(conn, table, mode, "failed", rows_read, rows_loaded, started, str(exc)[:500])
        except Exception:
            pass
        raise

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true")
    parser.add_argument("--full-refresh", action="store_true")
    parser.add_argument("--tables", nargs="*")
    args = parser.parse_args()

    wh = warehouse_engine()
    check_connection(wh, "warehouse")
    if args.init:
        init_warehouse(wh)
        return

    src = source_engine()
    check_connection(src, "source")

    chosen = args.tables or list(TABLES)
    failures = []
    for table in chosen:  # sequential on purpose: the source has limited connections
        try:
            with_retries(lambda t=table: run_table(src, wh, t, TABLES[t], args.full_refresh),
                         f"load {table}")
        except Exception:
            failures.append(table)
    src.dispose()
    wh.dispose()
    if failures:
        log.error(f"Run finished with failures: {failures}")
        raise SystemExit(1)
    log.info("Run finished successfully")

if __name__ == "__main__":
    main()
