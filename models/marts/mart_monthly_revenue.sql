-- Revenue movements by month. Opening and closing are measured from fct_customer_month,
-- not from the movements, so the tie-out test compares two separate calculations.
with balances as (
    select
        month_start,
        count(*) as closing_customers,
        sum(mrr_aed) as closing_mrr_aed
    from {{ ref('fct_customer_month') }}
    group by month_start
),

with_opening as (
    select
        *,
        lag(closing_customers) over (order by month_start) as opening_customers,
        lag(closing_mrr_aed) over (order by month_start) as opening_mrr_aed
    from balances
),

movements as (
    select
        month_start,
        sum(case when movement_type = 'New' then 1 else 0 end) as new_customers,
        sum(case when movement_type = 'Lost' then 1 else 0 end) as lost_customers,
        sum(case when movement_type = 'New' then change_aed else 0 end) as new_mrr_aed,
        sum(case when movement_type = 'Upgrade' then change_aed else 0 end) as upgrade_mrr_aed,
        sum(case when movement_type = 'Downgrade' then change_aed else 0 end) as downgrade_mrr_aed,
        sum(case when movement_type = 'Lost' then change_aed else 0 end) as lost_mrr_aed
    from {{ ref('fct_mrr_movement') }}
    group by month_start
)

select
    o.month_start,
    o.opening_customers,
    m.new_customers,
    m.lost_customers,
    o.closing_customers,
    o.opening_mrr_aed,
    m.new_mrr_aed,
    m.upgrade_mrr_aed,
    m.downgrade_mrr_aed,
    m.lost_mrr_aed,
    o.closing_mrr_aed,
    m.lost_customers / cast(o.opening_customers as double precision) as customer_churn_rate,
    -m.lost_mrr_aed / cast(o.opening_mrr_aed as double precision) as revenue_churn_rate
from with_opening as o
left join movements as m on o.month_start = m.month_start
