select
    order_item_id, order_id, product_id, quantity, unit_price, discount_pct,
    created_at, updated_at,
    (quantity is null or quantity <= 0) as is_invalid_quantity,
    round(quantity * unit_price * (1 - discount_pct / 100.0), 2) as line_total
from {{ source('staging', 'order_items') }}
