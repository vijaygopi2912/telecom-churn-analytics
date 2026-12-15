# Metric definitions

Each metric is defined once, here, and built in one place.

| Metric | Plain meaning | Built in |
|---|---|---|
| Active customer | Has joined and not cancelled by the last day of the month | `fct_customer_month` |
| Monthly recurring revenue (MRR) | The plan's monthly fee for each active customer. Leaves out one-off extras. Uses the last known plan if a bill is missing | `fct_customer_month` |
| New, upgrade, downgrade, lost | Why a customer's MRR changed since the month before | `fct_mrr_movement` |
| Customer churn rate | Customers lost in the month ÷ customers active at its start | `mart_monthly_revenue` |
| Revenue churn rate | MRR lost to leavers in the month ÷ MRR at its start | `mart_monthly_revenue` |
| Retention rate | Share of a joining month's customers still active n months later | `mart_cohort_retention` |
| Left in the next three months | Cancelled in the three months after the snapshot day. This is what the model predicts | `fct_churn_snapshot` |
| Value if saved | Monthly fee × 60% margin × 12 months | `src/policy.py` |
| Expected net value | Risk × success rate × value if saved − offer cost | `src/policy.py` |
| Precision at the budget | Share of the 333 customers reached who really left | `src/churn_model.py` |
| Break-even success rate | Share of would-be leavers the offer must keep to cover its cost | `src/churn_model.py` |

A customer who joins and cancels in the same month never counts as active, so they appear in neither "new" nor "lost". They do count in the retention table.
