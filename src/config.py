"""Loads settings from the .env file. Credentials are never hard-coded."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

SOURCE = {
    "host": os.getenv("SOURCE_DB_HOST"),
    "port": int(os.getenv("SOURCE_DB_PORT") or 5432),
    "database": os.getenv("SOURCE_DB_NAME", "postgres"),
    "username": os.getenv("SOURCE_DB_USER"),
    "password": os.getenv("SOURCE_DB_PASSWORD"),
}

WAREHOUSE = {
    "host": os.getenv("WAREHOUSE_DB_HOST", "localhost"),
    "port": int(os.getenv("WAREHOUSE_DB_PORT", "5432")),
    "database": os.getenv("WAREHOUSE_DB_NAME", "retail_dw"),
    "username": os.getenv("WAREHOUSE_DB_USER"),
    "password": os.getenv("WAREHOUSE_DB_PASSWORD"),
}

SOURCE_SCHEMA = "shop"
STAGING_SCHEMA = "staging"
CHUNK_SIZE = 5000
RETRY_ATTEMPTS = 3
RETRY_WAIT_SECONDS = 5

# mode: "full" = truncate + reload, "incremental" = upsert rows changed since watermark
TABLES = {
    "categories":  {"pk": ["category_id"],   "mode": "full"},
    "products":    {"pk": ["product_id"],    "mode": "full"},
    "customers":   {"pk": ["customer_id"],   "mode": "incremental"},
    "addresses":   {"pk": ["address_id"],    "mode": "incremental"},
    "orders":      {"pk": ["order_id"],      "mode": "incremental"},
    "order_items": {"pk": ["order_item_id"], "mode": "incremental"},
    "payments":    {"pk": ["payment_id"],    "mode": "incremental"},
}
