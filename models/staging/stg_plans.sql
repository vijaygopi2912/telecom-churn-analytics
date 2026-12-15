select
    plan_id,
    plan_name,
    product,
    cast(monthly_fee_aed as decimal(10, 2)) as monthly_fee_aed
from {{ source('raw', 'plans') }}
