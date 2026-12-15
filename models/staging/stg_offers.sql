select distinct
    offer_id,
    customer_id,
    cast(offer_date as date) as offer_date,
    offer_type,
    cast(credit_aed as decimal(10, 2)) as credit_aed,
    cast(accepted as boolean) as accepted
from {{ source('raw', 'offers') }}
