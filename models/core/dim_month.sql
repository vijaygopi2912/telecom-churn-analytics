select distinct
    bill_month as month_start,
    {{ dbt.last_day('bill_month', 'month') }} as month_end
from {{ ref('stg_bills') }}
