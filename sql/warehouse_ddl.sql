-- Staging layer: raw copies of the source tables (same columns, same primary keys).
-- The analytics layer (dims + fact) is built by dbt into the "analytics" schema.
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS staging.categories (
    category_id   int PRIMARY KEY,
    category_name text,
    description   text,
    created_at    timestamptz,
    updated_at    timestamptz
);

CREATE TABLE IF NOT EXISTS staging.customers (
    customer_id bigint PRIMARY KEY,
    first_name  text,
    last_name   text,
    email       text,
    phone       text,
    signup_date date,
    is_active   boolean,
    created_at  timestamptz,
    updated_at  timestamptz
);

CREATE TABLE IF NOT EXISTS staging.addresses (
    address_id   bigint PRIMARY KEY,
    customer_id  bigint,
    address_type text,
    address_line text,
    city         text,
    state        text,
    country      text,
    postal_code  text,
    is_default   boolean,
    created_at   timestamptz,
    updated_at   timestamptz
);

CREATE TABLE IF NOT EXISTS staging.products (
    product_id   bigint PRIMARY KEY,
    category_id  int,
    sku          text,
    product_name text,
    unit_price   numeric,
    cost_price   numeric,
    is_active    boolean,
    created_at   timestamptz,
    updated_at   timestamptz
);

CREATE TABLE IF NOT EXISTS staging.orders (
    order_id            bigint PRIMARY KEY,
    customer_id         bigint,
    shipping_address_id bigint,
    order_date          timestamptz,
    status              text,
    total_amount        numeric,
    created_at          timestamptz,
    updated_at          timestamptz
);

CREATE TABLE IF NOT EXISTS staging.order_items (
    order_item_id bigint PRIMARY KEY,
    order_id      bigint,
    product_id    bigint,
    quantity      int,
    unit_price    numeric,
    discount_pct  numeric,
    created_at    timestamptz,
    updated_at    timestamptz
);

CREATE TABLE IF NOT EXISTS staging.payments (
    payment_id      bigint PRIMARY KEY,
    order_id        bigint,
    payment_method  text,
    payment_status  text,
    amount          numeric,
    transaction_ref text,
    paid_at         timestamptz,
    created_at      timestamptz,
    updated_at      timestamptz
);

CREATE INDEX IF NOT EXISTS ix_orders_updated      ON staging.orders (updated_at);
CREATE INDEX IF NOT EXISTS ix_order_items_updated ON staging.order_items (updated_at);
CREATE INDEX IF NOT EXISTS ix_payments_updated    ON staging.payments (updated_at);

-- Pipeline bookkeeping
CREATE TABLE IF NOT EXISTS staging.etl_watermark (
    table_name      text PRIMARY KEY,
    last_updated_at timestamptz,
    last_run_at     timestamptz
);

CREATE TABLE IF NOT EXISTS staging.pipeline_run_log (
    run_id        bigserial PRIMARY KEY,
    table_name    text,
    mode          text,
    status        text,
    rows_read     int,
    rows_loaded   int,
    started_at    timestamptz,
    finished_at   timestamptz,
    error_message text
);
