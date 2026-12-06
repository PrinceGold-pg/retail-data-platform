# Warehouse ERD (star schema)

## Grain

`fact_order_items`: one row per valid order line item (one product on one order).
`fact_payments`: one row per payment attempt.

## Diagram

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_ORDER_ITEMS : "customer_key"
    DIM_PRODUCT ||--o{ FACT_ORDER_ITEMS : "product_key"
    DIM_DATE ||--o{ FACT_ORDER_ITEMS : "order_date_key"
    DIM_CUSTOMER ||--o{ FACT_PAYMENTS : "customer_key"
    DIM_PAYMENT_METHOD ||--o{ FACT_PAYMENTS : "payment_method_key"
    DIM_DATE ||--o{ FACT_PAYMENTS : "order_date_key"

    FACT_ORDER_ITEMS {
        bigint order_item_id PK
        bigint order_id
        text customer_key FK
        text product_key FK
        int order_date_key FK
        text order_status
        int quantity
        numeric unit_price
        numeric discount_pct
        numeric line_total
        numeric line_cost
        timestamptz updated_at
    }

    FACT_PAYMENTS {
        bigint payment_id PK
        bigint order_id
        text customer_key FK
        text payment_method_key FK
        int order_date_key FK
        text payment_status
        numeric amount
        timestamptz paid_at
        boolean is_successful
    }

    DIM_CUSTOMER {
        text customer_key PK
        bigint customer_id
        text full_name
        text email
        text phone
        date signup_date
        boolean is_active
    }

    DIM_PRODUCT {
        text product_key PK
        bigint product_id
        text sku
        text product_name
        text category_name
        numeric list_price
        numeric cost_price
        boolean is_active
    }

    DIM_DATE {
        int date_key PK
        date full_date
        int calendar_year
        int calendar_quarter
        int calendar_month
        text month_name
        text day_name
        boolean is_weekend
    }

    DIM_PAYMENT_METHOD {
        text payment_method_key PK
        text payment_method
        text display_name
        text method_group
    }
```

## Layers

- `staging`: raw copies of the 7 source tables, loaded by the Python pipeline.
- `staging_models`: dbt views that clean each table (`stg_*`).
- `analytics`: the star schema above, built by dbt, plus the `payment_methods` seed.

## Design decisions

1. **Duplicate customers are merged.** Each duplicate pair shares one surviving `customer_key`, so a customer's lifetime value is not split across two records.
2. **Hashed surrogate keys.** Dimension keys are `md5` hashes of the business key, which are stable across rebuilds.
3. **Incremental fact table.** `fact_order_items` loads only rows where the item or its parent order changed (`greatest` of both `updated_at` values, capped at the current time), so an order status change is not missed.
4. **Bad rows are excluded from facts, not deleted.** They remain in staging and are documented in `docs/data_quality.md`.
