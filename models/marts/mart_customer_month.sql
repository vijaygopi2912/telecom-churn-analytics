-- Slim customer-month table for Power BI.
select
    f.customer_id,
    f.month_start,
    f.plan_name,
    f.product,
    f.mrr_aed,
    f.tenure_months,
    f.complaints,
    case
        when f.month_start = (select max(month_start) from {{ ref('dim_month') }}) then null
        when c.cancel_month = {{ dbt.dateadd('month', 1, 'f.month_start') }} then 1
        else 0
    end as left_next_month
from {{ ref('fct_customer_month') }} as f
inner join {{ ref('dim_customer') }} as c on f.customer_id = c.customer_id
