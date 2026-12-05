with orders as (
    select * from {{ source('staging', 'orders') }}
),

items as (
    select distinct order_id from {{ source('staging', 'order_items') }}
),

cleaned as (
    select
        o.order_id,
        o.customer_id,
        o.shipping_address_id,
        o.order_date,
        case lower(trim(o.status))
            when 'complete' then 'completed'
            else lower(trim(o.status))
        end                                  as status,
        o.total_amount,
        o.created_at,
        o.updated_at,
        (o.order_date > now())               as is_future_dated,
        (i.order_id is null)                 as is_empty_order
    from orders o
    left join items i on i.order_id = o.order_id
)

select
    *,
    not (is_future_dated or is_empty_order)  as is_valid_order
from cleaned