{{ config(
    materialized='incremental',
    unique_key='order_item_id'
) }}

with items as (
    select
        oi.order_item_id,
        oi.order_id,
        oi.product_id,
        oi.quantity,
        oi.unit_price,
        oi.discount_pct,
        oi.line_total,
        o.customer_id,
        o.order_date,
        o.status as order_status,
        -- picks up changes to the item OR its order; never later than now
        least(greatest(oi.updated_at, o.updated_at), now()) as updated_at
    from {{ ref('stg_order_items') }} oi
    join {{ ref('stg_orders') }} o on o.order_id = oi.order_id
    where not oi.is_invalid_quantity
      and o.is_valid_order
)

select
    i.order_item_id,
    i.order_id,
    md5(cast(c.surviving_customer_id as text))  as customer_key,
    md5(cast(i.product_id as text))             as product_key,
    to_char(i.order_date, 'YYYYMMDD')::int      as order_date_key,
    i.order_status,
    i.quantity,
    i.unit_price,
    i.discount_pct,
    i.line_total,
    round(i.quantity * p.cost_price, 2)         as line_cost,
    i.updated_at
from items i
join {{ ref('stg_customers') }} c on c.customer_id = i.customer_id
join {{ ref('stg_products') }} p on p.product_id = i.product_id
{% if is_incremental() %}
where i.updated_at > (select max(updated_at) from {{ this }})
{% endif %}
