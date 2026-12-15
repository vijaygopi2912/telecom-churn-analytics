-- Opening + new + upgrades + downgrades + lost must equal closing, to the dirham, every month.
-- The same must hold for customer counts. Any row returned is a failure.
select *
from {{ ref('mart_monthly_revenue') }}
where opening_mrr_aed is not null
    and (
        opening_mrr_aed + new_mrr_aed + upgrade_mrr_aed + downgrade_mrr_aed + lost_mrr_aed <> closing_mrr_aed
        or opening_customers + new_customers - lost_customers <> closing_customers
        or new_mrr_aed is null
    )
