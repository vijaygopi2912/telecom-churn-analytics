-- Raw against clean: how many rows each cleaning rule touched.
with duplicates as (
    {% for t, m in [('customers', 'stg_customers'), ('bills', 'stg_bills'), ('payments', 'stg_payments'), ('usage', 'stg_usage'), ('complaints', 'stg_complaints')] %}
    select
        'Duplicate rows: {{ t }}' as issue,
        (select count(*) from {{ source('raw', t) }}) - (select count(*) from {{ ref(m) }}) as rows_affected,
        'Removed' as action_taken
    {% if not loop.last %}union all{% endif %}
    {% endfor %}
)

select * from duplicates
union all
select 'Cancelled before joining', count(*), 'Used last bill month, flagged'
from {{ ref('stg_customers') }} where cancel_date_repaired
union all
select 'Joined in the future', count(*), 'Used first bill month, flagged'
from {{ ref('stg_customers') }} where signup_date_repaired
union all
select 'Complaint resolved before opened', count(distinct complaint_id), 'Resolved date set to unknown'
from {{ source('raw', 'complaints') }} where cast(resolved_date as date) < cast(opened_date as date)
union all
select 'Missing bills', count(*), 'Used last known plan, flagged'
from {{ ref('fct_customer_month') }} where bill_missing
union all
select 'Emirate spelled inconsistently', count(distinct customer_id), 'Standardised'
from {{ source('raw', 'customers') }}
where emirate not in ('Dubai', 'Abu Dhabi', 'Sharjah', 'Ajman', 'Ras Al Khaimah')
