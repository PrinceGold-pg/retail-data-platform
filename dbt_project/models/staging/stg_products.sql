select
    product_id, category_id, trim(sku) as sku, trim(product_name) as product_name,
    unit_price, cost_price, is_active, created_at, updated_at
from {{ source('staging', 'products') }}
