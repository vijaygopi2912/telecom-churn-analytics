# Build the Power BI dashboard

The finished dashboard is [telecom_churn.pbix](telecom_churn.pbix). To refresh it on another computer, choose **Transform data > Edit parameters** and set `DataFolder` to your own copy of `powerbi\data`. The steps below rebuild it by hand. They use the CSV files in `powerbi\data`, which running the project creates, and the measures in [measures.dax](measures.dax). All data is simulated.

## 1. Load the files

1. Open Power BI Desktop. Choose **Get data > Text/CSV**.
2. Load these six files from `powerbi\data`: `dim_customer`, `dim_month`, `mart_customer_month`, `mart_monthly_revenue`, `mart_cohort_retention`, `retention_targets`.
3. Load `strategy_results` as well, for page 2.
4. Check that `month_start` is a Date and that money columns are numbers.

## 2. Connect the tables

In **Model view**, remove any links Power BI guessed, then drag these:

```mermaid
flowchart LR
    C[dim_customer] -- customer_id --> F[mart_customer_month]
    M[dim_month] -- month_start --> F
    M -- month_start --> R[mart_monthly_revenue]
    C -- customer_id --> T[retention_targets]
```

`mart_cohort_retention` and `strategy_results` stay unconnected.

## 3. Add the measures

Choose **Home > Enter data**, name the empty table `KeyMeasures`, and load it. Power BI does not allow a table called `Measures`. Then add each block from `measures.dax` with **New measure**. Format rates as percentages.

## 4. Page 1: What happened to revenue?

| Visual | Fields | Check against |
|---|---|---|
| Card | `Closing MRR AED` | 793,325 |
| Card | `Monthly Churn Rate` | 2.6% |
| Card | `New MRR AED` | 215,084 |
| Card | `Lost MRR AED` | -217,259 |
| Line chart | `dim_month[month_start]` by `MRR AED` | Ends at 793,325 |
| Clustered column | `month_start` by `New MRR AED` and `Lost MRR AED` | |
| Matrix | Rows `signup_month`, columns `months_since_joining`, values `Retention Rate`, with background colour | [Retention picture](../docs/images/cohort_retention.png) |
| Bar chart | `contract_type` by `Left Next Month Rate` | Monthly is higher |

Title: **New customers almost replaced the revenue lost**

## 5. Page 2: Who should we contact?

| Visual | Fields | Check against |
|---|---|---|
| Slicer | `strategy_results[success_rate]`, single select, set to 0.2 | |
| Bar chart | `strategy` by `Net Value AED` | -3,126, -4,833, -10,963, -13,029 |
| Card | `Customers To Contact` | 76 |
| Card | `Contact List Expected Net AED` | 912 |
| Table | `customer_id`, `plan_name`, `mrr_aed`, `risk`, `expected_net_aed`, filtered to `contact = 1`, sorted by `expected_net_aed` | 76 rows |

Title: **At 20% offer success, no contact list pays for itself**

The table shows the plan for 20% success. The slicer changes the bar chart only, so say so in a small note.

## 6. Finish

- Put "Simulated data, fictional company" on both pages.
- Use blue for the value list and grey for the rest.
- Save as `powerbi\telecom_churn.pbix`, then take screenshots from the finished report.
