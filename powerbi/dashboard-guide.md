# Subscriber Pulse: dashboard guide

Three pages on who leaves and who is worth calling. All data is simulated.

## Use it

1. Download [telecom_churn.pbix](telecom_churn.pbix) and open it in Power BI Desktop (free, Windows). The data is already inside.
2. Change pages with the menu at the top right. In Power BI Desktop, hold **Ctrl** while you click a menu or clear button. Option boxes need only a plain click.
3. Click several options in a box to combine them. Click one again to remove it. **Show all quarters** or **Clear all choices** resets the page.

## Pages

| Page | Question it answers | What you can click |
|---|---|---|
| Revenue | Did new customers replace the revenue that left? | Pick one or more quarters |
| Who leaves | Which customers leave most often | Filter by contract, payment and emirate |
| Call planner | Does a retention offer pay for itself? | Pick how many customers to call and how often the offer works. The call list changes with it |

## Check your numbers

With nothing chosen, you should see:

| Number | Should show |
|---|---|
| Monthly revenue at the end, AED | 793,325 |
| Customers leaving each month | 2.6% |
| Revenue from new customers, AED | 215,084 |
| Revenue lost, AED | -217,259 |
| 76 calls at 20%: expected, AED | 912 |
| 76 calls at 20%: when tested, AED | -3,126 |
| Four ways to choose who to call, AED | -3,126 / -4,833 / -10,963 / -13,029 |

## Refresh it on another computer

Choose **Transform data > Edit parameters**, set `DataFolder` to your own copy of `powerbi\data`, then press **Refresh**.

## How it is built

```mermaid
flowchart LR
    C[dim_customer] -- customer_id --> F[mart_customer_month]
    M[dim_month] -- month_start --> F
    M -- month_start --> R[mart_monthly_revenue]
    C -- customer_id --> T[retention_targets]
```

- "Expected" uses the model's risk score. "When tested" uses who really left in the test month.
- All measures are in [measures.dax](measures.dax). The list sizes and success rates are small tables stored inside the dashboard file.
