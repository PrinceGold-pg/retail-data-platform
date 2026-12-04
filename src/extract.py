"""Reads from the SOURCE database only (read-only). Streams in chunks."""
import pandas as pd
from sqlalchemy import text
from config import SOURCE_SCHEMA, CHUNK_SIZE

def extract_chunks(engine, table, pk, watermark=None):
    """Yield DataFrames of up to CHUNK_SIZE rows.
    If watermark is given, only rows with updated_at >= watermark are returned.
    (>= is safe because the load is an idempotent upsert.)"""
    sql = f"SELECT * FROM {SOURCE_SCHEMA}.{table}"  # table comes from a fixed config list
    params = {}
    if watermark is not None:
        sql += " WHERE updated_at >= :wm"
        params["wm"] = watermark
    sql += " ORDER BY updated_at, " + ", ".join(pk)
    with engine.connect().execution_options(stream_results=True) as conn:
        for chunk in pd.read_sql(text(sql), conn, params=params, chunksize=CHUNK_SIZE):
            yield chunk
