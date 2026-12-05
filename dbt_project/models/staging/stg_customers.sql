with source as (
    select * from {{ source('staging', 'customers') }}
),

cleaned as (
    select
        customer_id,
        initcap(trim(first_name))      as first_name,
        initcap(trim(last_name))       as last_name,
        nullif(lower(trim(email)), '') as email,
        nullif(trim(phone), '')        as phone,
        signup_date,
        is_active,
        created_at,
        updated_at
    from source
)

select
    *,
    -- duplicates share an email: keep the lowest customer_id as the surviving record
    case
        when email is null then customer_id
        else min(customer_id) over (partition by email)
    end as surviving_customer_id
from cleaned