select
    customer_id,
    signup_date,
    cast(date_trunc('month', signup_date) as date) as signup_month,
    cancel_date,
    cast(date_trunc('month', cancel_date) as date) as cancel_month,
    emirate,
    contract_type,
    payment_method,
    signup_date_repaired or cancel_date_repaired as date_repaired
from {{ ref('stg_customers') }}
