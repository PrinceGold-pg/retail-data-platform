# Data Quality Report

The source data (`shop` schema) was explored before any models were built. This report lists every problem found and how it was handled. Raw data is always loaded unchanged into `staging`; all cleaning happens in the dbt layer.

| # | Table | Problem found | How it was handled |
|---|-------|---------------|--------------------|
| 1 | customers | 15 customers have no email | Blank emails converted to NULL in `stg_customers`; customers are kept |
| 2 | customers | 10 customers appear twice (same name and email, different letter case) | Emails lowercased and names standardised. The lowest `customer_id` of each pair is the surviving record; `dim_customer` keeps survivors only and facts point to the survivor |
| 3 | customers | 12 customers have no phone number | Blank phones converted to NULL; no impact on analysis |
| 4 | orders | `status` has three spellings of completed: `completed`, `Completed`, `COMPLETE` | Lowercased and `complete` mapped to `completed` in `stg_orders` (959 completed orders in total) |
| 5 | orders | 6 orders are dated in the future (up to 13 Dec 2026) | Flagged `is_future_dated`; excluded from the fact table |
| 6 | orders | 15 orders have no line items and a total of 0, although most are marked completed or shipped | Flagged `is_empty_order`; excluded from the fact table |
| 7 | orders | 1 order (id 300) has a negative total (-5500) caused by an item with quantity -1 | Resolved by excluding the invalid item (see 8); order has no valid items left |
| 8 | order_items | 5 items have quantity -1 | Flagged `is_invalid_quantity`; excluded from the fact table |
| 9 | order_items | 15 items have a future `updated_at` (13 Dec 2026), which pushed the incremental watermark into the future and would have skipped real updates | Pipeline fixed: a watermark can never move past the current time. The stuck watermark was reset and the table reloaded. The fact model also caps `updated_at` at now |
| 10 | payments | Checked: 5 payment methods and 4 statuses, all consistently spelled | No issues; values used in `accepted_values` tests |
| 11 | products, categories | Checked: no duplicate SKUs, no bad prices, no missing names or categories | No issues |
| 12 | all tables | Checked for orphan records (orders without customer, items without order or product, payments without order) | None found |

## Result

`fact_order_items` holds 3,632 of the 3,651 raw order items. The 19 excluded items are those with invalid quantities and those belonging to future-dated orders. All 32 dbt tests pass.
