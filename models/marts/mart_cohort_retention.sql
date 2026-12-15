-- Customers grouped by the month they joined, and the share still active n months later.
-- Uses 2025 joiners only: earlier joiners who had already left are not in the extract.
with joiners as (
    select customer_id, signup_month, cancel_month
    from {{ ref('dim_customer') }}
    where signup_month > (select min(month_start) from {{ ref('dim_month') }})
),

grid as (
    select
        j.customer_id,
        j.signup_month,
        {{ dbt.datediff('j.signup_month', 'm.month_start', 'month') }} as months_since_joining,
        case when j.cancel_month is null or j.cancel_month > m.month_start then 1 else 0 end as is_active
    from joiners as j
    inner join {{ ref('dim_month') }} as m on j.signup_month <= m.month_start
)

select
    signup_month,
    months_since_joining,
    count(*) as cohort_customers,
    sum(is_active) as active_customers,
    sum(is_active) / cast(count(*) as double precision) as retention_rate
from grid
group by signup_month, months_since_joining
