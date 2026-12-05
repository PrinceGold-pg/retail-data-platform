select
  count(*)                                                        as total_products,
  count(*) - count(distinct sku)                                  as duplicate_skus,
  count(*) filter (where unit_price is null or unit_price <= 0)   as bad_price,
  count(*) filter (where cost_price > unit_price)                 as cost_above_price,
  count(*) filter (where product_name is null or trim(product_name) = '') as missing_name,
  count(*) filter (where category_id is null)                     as missing_category
from staging.products