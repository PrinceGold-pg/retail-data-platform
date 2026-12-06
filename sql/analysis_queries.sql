-- Online Retail Data Platform: business analysis
-- Revenue = line_total of order items whose order is not cancelled or refunded.
-- All queries read from the analytics (star schema) layer only.

-- Q1. Monthly revenue and comparison with the previous month
with monthly as (
    select make_date(d.calendar_year, d.calendar_month, 1) as month_start,
           round(sum(f.line_total), 2) as revenue
    from analytics.fact_order_items f
    join analytics.dim_date d on d.date_key = f.order_date_key
    where f.order_status not in ('cancelled', 'refunded')
    group by 1
)
select month_start,
       revenue,
       lag(revenue) over (order by month_start) as prev_month_revenue,
       round(100.0 * (revenue - lag(revenue) over (order by month_start))
             / nullif(lag(revenue) over (order by month_start), 0), 1) as pct_change
from monthly
order by month_start;

-- Q2. Top 5 products by revenue within each category
with product_revenue as (
    select p.category_name,
           p.product_name,
           round(sum(f.line_total), 2) as revenue
    from analytics.fact_order_items f
    join analytics.dim_product p on p.product_key = f.product_key
    where f.order_status not in ('cancelled', 'refunded')
    group by p.category_name, p.product_name
),
ranked as (
    select *,
           row_number() over (partition by category_name order by revenue desc) as rank_in_category
    from product_revenue
)
select category_name, rank_in_category, product_name, revenue
from ranked
where rank_in_category <= 5
order by category_name, rank_in_category;

-- Q3. Customer lifetime value and tier (top third = Gold, middle = Silver, bottom = Bronze)
with customer_ltv as (
    select c.customer_key,
           c.full_name,
           count(distinct f.order_id) as orders,
           round(sum(f.line_total), 2) as lifetime_value
    from analytics.fact_order_items f
    join analytics.dim_customer c on c.customer_key = f.customer_key
    where f.order_status not in ('cancelled', 'refunded')
    group by c.customer_key, c.full_name
),
tiled as (
    select *, ntile(3) over (order by lifetime_value desc) as tile
    from customer_ltv
)
select full_name,
       orders,
       lifetime_value,
       case tile when 1 then 'Gold' when 2 then 'Silver' else 'Bronze' end as tier
from tiled
order by lifetime_value desc;

-- Q4. Payment success rate by payment method
select m.display_name as payment_method,
       count(*) as attempts,
       count(*) filter (where p.is_successful) as successful,
       round(100.0 * count(*) filter (where p.is_successful) / count(*), 1) as success_rate_pct
from analytics.fact_payments p
join analytics.dim_payment_method m on m.payment_method_key = p.payment_method_key
group by m.display_name
order by success_rate_pct desc;

-- Q5. New versus returning customers each month
with customer_months as (
    select distinct f.customer_key,
           make_date(d.calendar_year, d.calendar_month, 1) as order_month
    from analytics.fact_order_items f
    join analytics.dim_date d on d.date_key = f.order_date_key
    where f.order_status not in ('cancelled', 'refunded')
),
first_month as (
    select customer_key, min(order_month) as first_order_month
    from customer_months
    group by customer_key
)
select cm.order_month,
       count(*) filter (where cm.order_month = fm.first_order_month) as new_customers,
       count(*) filter (where cm.order_month > fm.first_order_month) as returning_customers
from customer_months cm
join first_month fm on fm.customer_key = cm.customer_key
group by cm.order_month
order by cm.order_month;

-- INTERPRETATIONS
-- Q1: Revenue grew from about 3.4M in February to a peak of about 9.5M in October. The huge February jump (963.9 percent) is only because the data starts on 28 January. November looks down 28 percent but is likely an incomplete month, as the source data appears to stop around 23 November.
-- Q2: Electronics is the biggest category by single product, with Smart Watch leading at about 4.5M. Every category has a clear top 5, so a few hero products drive most of the category revenue.
-- Q3: Customer value is concentrated. The top customer, Halima Salami, has spent about 691K over 10 orders, and the Gold tier (top third by lifetime value) holds the repeat high spenders.
-- Q4: Payment success rates are close, between 75.3 and 79.6 percent. Pay on Delivery (79.6) and Bank Transfer (79.4) succeed most often, and Card (75.3) is lowest, so card failures are worth investigating.
-- Q5: New customer sign-ups peaked in February (51) and have slowed to 13 in November, while returning customers grew to about 97 in October. Growth now depends on repeat buyers, not on acquiring new ones.
