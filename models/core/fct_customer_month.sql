-- One row per customer per month in which they were still active on the last day.
with active as (
    select
        c.customer_id,
        c.signup_month,
        c.contract_type,
        c.payment_method,
        m.month_start,
        m.month_end
    from {{ ref('dim_customer') }} as c
    inner join {{ ref('dim_month') }} as m
        on c.signup_date <= m.month_end
        and (c.cancel_date is null or c.cancel_date > m.month_end)
),

billed as (
    select
        a.*,
        b.plan_id as billed_plan_id,
        b.bill_id is null as bill_missing,
        case
            when b.bill_id is not null and (p.paid_date is null or p.paid_date > b.due_date) then 1
            else 0
        end as paid_late
    from active as a
    left join {{ ref('stg_bills') }} as b
        on a.customer_id = b.customer_id and a.month_start = b.bill_month
    left join {{ ref('stg_payments') }} as p on b.bill_id = p.bill_id
),

-- A missing bill does not mean missing revenue: carry the last known plan forward,
-- or use the first known plan when the gap is at the start.
numbered as (
    select
        *,
        count(billed_plan_id) over (
            partition by customer_id order by month_start
            rows between unbounded preceding and current row
        ) as known_so_far
    from billed
),

first_bill as (
    select customer_id, plan_id as first_plan_id
    from {{ ref('stg_bills') }}
    qualify row_number() over (partition by customer_id order by bill_month) = 1
),

filled as (
    select
        n.*,
        coalesce(
            max(n.billed_plan_id) over (partition by n.customer_id, n.known_so_far),
            fb.first_plan_id
        ) as plan_id
    from numbered as n
    left join first_bill as fb on n.customer_id = fb.customer_id
),

complaints as (
    select
        customer_id,
        cast(date_trunc('month', opened_date) as date) as month_start,
        count(*) as complaints
    from {{ ref('stg_complaints') }}
    group by 1, 2
),

offers as (
    select
        customer_id,
        cast(date_trunc('month', offer_date) as date) as month_start,
        max(case when accepted then 1 else 0 end) as offer_accepted
    from {{ ref('stg_offers') }}
    group by 1, 2
)

select
    f.customer_id,
    f.month_start,
    f.month_end,
    f.plan_id,
    pl.plan_name,
    pl.product,
    pl.monthly_fee_aed as mrr_aed,
    f.bill_missing,
    f.contract_type,
    f.payment_method,
    {{ dbt.datediff('f.signup_month', 'f.month_start', 'month') }} as tenure_months,
    f.paid_late,
    u.data_gb,
    u.voice_minutes,
    u.outage_minutes,
    coalesce(c.complaints, 0) as complaints,
    coalesce(o.offer_accepted, 0) as offer_accepted
from filled as f
left join {{ ref('stg_plans') }} as pl on f.plan_id = pl.plan_id
left join {{ ref('stg_usage') }} as u
    on f.customer_id = u.customer_id and f.month_start = u.usage_month
left join complaints as c on f.customer_id = c.customer_id and f.month_start = c.month_start
left join offers as o on f.customer_id = o.customer_id and f.month_start = o.month_start
