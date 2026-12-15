-- What we knew about each active customer at a month end, and whether they left in the next three months.
-- Every feature looks back only: windows end at the current row.
{% set last_3_months = 'partition by customer_id order by month_start rows between 2 preceding and current row' %}

with history as (
    select
        f.*,
        sum(complaints) over ({{ last_3_months }}) as complaints_3m,
        sum(paid_late) over ({{ last_3_months }}) as late_bills_3m,
        sum(outage_minutes) over ({{ last_3_months }}) as outage_minutes_3m,
        max(offer_accepted) over ({{ last_3_months }}) as offer_accepted_3m,
        avg(data_gb) over (
            partition by customer_id order by month_start rows between 2 preceding and 1 preceding
        ) as data_gb_before
    from {{ ref('fct_customer_month') }} as f
),

last_day as (
    select max(month_start) as last_month from {{ ref('dim_month') }}
)

select
    h.customer_id,
    h.month_start as snapshot_month,
    h.plan_name,
    h.product,
    h.mrr_aed,
    h.contract_type,
    h.payment_method,
    h.tenure_months,
    -- 12-month contracts renew every 12 months; 1 = the next renewal falls in the next three months
    case
        when h.contract_type = '12-month' and mod(h.tenure_months, 12) >= 9 then 1 else 0
    end as renewal_next_3m,
    h.complaints_3m,
    h.late_bills_3m,
    h.outage_minutes_3m,
    h.offer_accepted_3m,
    -- 0 means no change, or no earlier month to compare with
    coalesce(h.data_gb / nullif(h.data_gb_before, 0) - 1, 0) as data_use_change,
    case
        -- unknown when the three months after the snapshot are not all in the data
        when {{ dbt.dateadd('month', 3, 'h.month_start') }} > l.last_month then null
        when c.cancel_month <= {{ dbt.dateadd('month', 3, 'h.month_start') }} then 1
        else 0
    end as left_next_3m
from history as h
inner join {{ ref('dim_customer') }} as c on h.customer_id = c.customer_id
cross join last_day as l
