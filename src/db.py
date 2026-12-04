"""Connection helpers with retry logic."""
import time
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from config import SOURCE, WAREHOUSE, RETRY_ATTEMPTS, RETRY_WAIT_SECONDS
from logger import get_logger

log = get_logger()

def _engine(cfg):
    url = URL.create("postgresql+psycopg2", **cfg)  # safely handles special chars in passwords
    return create_engine(url, pool_pre_ping=True)

def source_engine():
    return _engine(SOURCE)

def warehouse_engine():
    return _engine(WAREHOUSE)

def with_retries(fn, what="operation"):
    """Run fn(); retry on failure up to RETRY_ATTEMPTS times, waiting between tries."""
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            return fn()
        except Exception as exc:
            log.warning(f"{what} failed (attempt {attempt}/{RETRY_ATTEMPTS}): {exc}")
            if attempt == RETRY_ATTEMPTS:
                log.error(f"{what} failed after {RETRY_ATTEMPTS} attempts")
                raise
            time.sleep(RETRY_WAIT_SECONDS)

def check_connection(engine, label):
    def _check():
        with engine.connect() as conn:
            conn.execute(text("select 1"))
    with_retries(_check, f"{label} connection test")
    log.info(f"{label} connection OK")
