select distinct
    customer_id,
    cast(usage_month as date) as usage_month,
    cast(data_gb as decimal(10, 1)) as data_gb,
    cast(voice_minutes as integer) as voice_minutes,
    cast(outage_minutes as integer) as outage_minutes
from {{ source('raw', 'usage') }}
