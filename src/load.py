"""Writes to the WAREHOUSE staging schema. Loads are idempotent (INSERT ... ON CONFLICT)."""
from sqlalchemy import MetaData, Table, text
from sqlalchemy.dialects.postgresql import insert
from config import STAGING_SCHEMA

def get_watermark(conn, table):
    row = conn.execute(
        text(f"SELECT last_updated_at FROM {STAGING_SCHEMA}.etl_watermark WHERE table_name = :t"),
        {"t": table},
    ).fetchone()
    return row[0] if row else None

def set_watermark(conn, table, value):
    conn.execute(text(f"""
        INSERT INTO {STAGING_SCHEMA}.etl_watermark (table_name, last_updated_at, last_run_at)
        VALUES (:t, :v, now())
        ON CONFLICT (table_name) DO UPDATE
        SET last_updated_at = EXCLUDED.last_updated_at, last_run_at = now()
    """), {"t": table, "v": value})

def truncate(conn, table):
    conn.execute(text(f"TRUNCATE TABLE {STAGING_SCHEMA}.{table}"))

def reflect(engine, table):
    return Table(table, MetaData(), schema=STAGING_SCHEMA, autoload_with=engine)

def upsert_chunk(conn, tbl, df, pk):
    """Insert rows; on primary-key conflict, update the existing row. Returns rows written."""
    if df.empty:
        return 0
    records = df.astype(object).where(df.notna(), None).to_dict("records")  # NaN/NaT -> NULL
    stmt = insert(tbl)
    update_cols = {c.name: stmt.excluded[c.name] for c in tbl.columns if c.name not in pk}
    stmt = stmt.on_conflict_do_update(index_elements=pk, set_=update_cols)
    conn.execute(stmt, records)
    return len(records)

def log_run(conn, table, mode, status, rows_read, rows_loaded, started, error=None):
    conn.execute(text(f"""
        INSERT INTO {STAGING_SCHEMA}.pipeline_run_log
        (table_name, mode, status, rows_read, rows_loaded, started_at, finished_at, error_message)
        VALUES (:t, :m, :s, :rr, :rl, :st, now(), :e)
    """), {"t": table, "m": mode, "s": status, "rr": rows_read, "rl": rows_loaded,
           "st": started, "e": error})
