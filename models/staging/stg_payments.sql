select distinct
    bill_id,
    cast(paid_date as date) as paid_date,
    cast(amount_aed as decimal(10, 2)) as amount_aed
from {{ source('raw', 'payments') }}
