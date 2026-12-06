select
    p.payment_id,
    p.order_id,
    md5(cast(c.surviving_customer_id as text))  as customer_key,
    md5(p.payment_method)                       as payment_method_key,
    to_char(o.order_date, 'YYYYMMDD')::int      as order_date_key,
    p.payment_status,
    p.amount,
    p.paid_at,
    (p.payment_status = 'successful')           as is_successful
from {{ ref('stg_payments') }} p
join {{ ref('stg_orders') }} o on o.order_id = p.order_id
join {{ ref('stg_customers') }} c on c.customer_id = o.customer_id
