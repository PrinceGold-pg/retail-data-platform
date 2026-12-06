select
    md5(cast(customer_id as text))          as customer_key,
    customer_id,
    first_name,
    last_name,
    concat_ws(' ', first_name, last_name)   as full_name,
    email,
    phone,
    signup_date,
    is_active
from {{ ref('stg_customers') }}
where customer_id = surviving_customer_id
