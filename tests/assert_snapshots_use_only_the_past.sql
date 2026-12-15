-- Recounts complaints straight from staging, using only those opened on or before the snapshot date.
-- A difference would mean the model input has seen the future (leakage).
select s.customer_id, s.snapshot_month, s.complaints_3m, count(c.complaint_id) as recounted
from {{ ref('fct_churn_snapshot') }} as s
left join {{ ref('stg_complaints') }} as c
    on s.customer_id = c.customer_id
    and c.opened_date <= {{ dbt.last_day('s.snapshot_month', 'month') }}
    and c.opened_date >= {{ dbt.dateadd('month', -2, 's.snapshot_month') }}
group by s.customer_id, s.snapshot_month, s.complaints_3m
having s.complaints_3m <> count(c.complaint_id)
