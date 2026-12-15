-- distinct removes exact duplicate rows from files that were loaded twice
select distinct
    bill_id,
    customer_id,
    cast(bill_month as date) as bill_month,
    plan_id,
    cast(amount_aed as decimal(10, 2)) as amount_aed,
    cast(due_date as date) as due_date
from {{ source('raw', 'bills') }}
