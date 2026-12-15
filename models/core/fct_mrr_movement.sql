-- Compares each customer's recurring revenue with the month before.
-- January 2025 is the opening balance, so movements start in February.
with this_month as (
    select customer_id, month_start, mrr_aed
    from {{ ref('fct_customer_month') }}
),

last_month as (
    select
        t.customer_id,
        cast({{ dbt.dateadd('month', 1, 't.month_start') }} as date) as month_start,
        t.mrr_aed
    from this_month as t
),

compared as (
    select
        coalesce(t.customer_id, l.customer_id) as customer_id,
        coalesce(t.month_start, l.month_start) as month_start,
        coalesce(l.mrr_aed, 0) as mrr_before_aed,
        coalesce(t.mrr_aed, 0) as mrr_after_aed
    from this_month as t
    full outer join last_month as l
        on t.customer_id = l.customer_id and t.month_start = l.month_start
)

select
    compared.customer_id,
    compared.month_start,
    mrr_before_aed,
    mrr_after_aed,
    mrr_after_aed - mrr_before_aed as change_aed,
    case
        when mrr_before_aed = 0 then 'New'
        when mrr_after_aed = 0 then 'Lost'
        when mrr_after_aed > mrr_before_aed then 'Upgrade'
        when mrr_after_aed < mrr_before_aed then 'Downgrade'
        else 'No change'
    end as movement_type
from compared
-- drops the first month (nothing to compare) and the month after the data ends
inner join {{ ref('dim_month') }} as m on compared.month_start = m.month_start
where compared.month_start > (select min(month_start) from {{ ref('dim_month') }})
