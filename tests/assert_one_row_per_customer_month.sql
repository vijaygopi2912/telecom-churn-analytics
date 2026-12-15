select customer_id, month_start
from {{ ref('fct_customer_month') }}
group by customer_id, month_start
having count(*) > 1
