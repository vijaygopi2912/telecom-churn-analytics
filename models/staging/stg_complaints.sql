select distinct
    complaint_id,
    customer_id,
    cast(opened_date as date) as opened_date,
    -- a complaint cannot be resolved before it is opened: treat that date as unknown
    case
        when cast(resolved_date as date) >= cast(opened_date as date)
            then cast(resolved_date as date)
    end as resolved_date,
    category
from {{ source('raw', 'complaints') }}
