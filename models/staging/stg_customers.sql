-- One row per customer, with impossible dates repaired from the bills and flagged.
with customers as (
    select distinct
        customer_id,
        cast(signup_date as date) as signup_date,
        cast(cancel_date as date) as cancel_date,
        lower(trim(emirate)) as emirate,
        contract_type,
        payment_method
    from {{ source('raw', 'customers') }}
),

billed as (
    select
        customer_id,
        min(bill_month) as first_bill_month,
        max(bill_month) as last_bill_month
    from {{ ref('stg_bills') }}
    group by customer_id
),

checked as (
    select
        customers.*,
        billed.first_bill_month,
        billed.last_bill_month,
        -- nobody can join after the month of their first bill
        customers.signup_date > {{ dbt.last_day('billed.first_bill_month', 'month') }} as signup_date_repaired,
        coalesce(customers.cancel_date < customers.signup_date, false) as cancel_date_repaired
    from customers
    left join billed on customers.customer_id = billed.customer_id
)

select
    customer_id,
    case when signup_date_repaired then first_bill_month else signup_date end as signup_date,
    -- the final bill is issued in the month of leaving
    case when cancel_date_repaired then last_bill_month else cancel_date end as cancel_date,
    case emirate
        when 'ras al khaimah' then 'Ras Al Khaimah'
        when 'abu dhabi' then 'Abu Dhabi'
        when 'dubai' then 'Dubai'
        when 'sharjah' then 'Sharjah'
        when 'ajman' then 'Ajman'
    end as emirate,
    contract_type,
    payment_method,
    signup_date_repaired,
    cancel_date_repaired
from checked
