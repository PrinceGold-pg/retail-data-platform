select
    md5(payment_method)  as payment_method_key,
    payment_method,
    display_name,
    method_group
from {{ ref('payment_methods') }}
