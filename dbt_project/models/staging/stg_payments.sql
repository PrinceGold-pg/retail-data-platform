select
    payment_id, order_id,
    lower(trim(payment_method)) as payment_method,
    lower(trim(payment_status)) as payment_status,
    amount, transaction_ref, paid_at, created_at, updated_at
from {{ source('staging', 'payments') }}
