# Project manual, in pictures

**All data is simulated**, for a fictional UAE telecom company called Rimal Telecom. The findings show the method, not a real company.

## 1. The whole project

```mermaid
flowchart LR
    A[Raw files] --> B[Clean]
    B --> C[One row per<br/>customer per month]
    C --> D[What happened?<br/>Revenue]
    C --> E[Who may leave?<br/>Model]
    E --> F[Who is worth<br/>an offer?]
    F --> G[Decision]
```

Read it left to right. Everything depends on one clean table in the middle.

## 2. The raw data

```mermaid
erDiagram
    CUSTOMERS ||--o{ BILLS : "gets"
    PLANS ||--o{ BILLS : "sets the fee of"
    BILLS ||--o| PAYMENTS : "is paid by"
    CUSTOMERS ||--o{ USAGE : "has"
    CUSTOMERS ||--o{ COMPLAINTS : "makes"
    CUSTOMERS ||--o{ OFFERS : "receives"
```

Seven files. The customer is at the centre. The line ends show "one" or "many": one customer gets many bills.

## 3. Cleaning

![Table of data problems before and after cleaning](images/before_after.png)

Copies were removed and impossible dates were repaired from the bills. Repaired rows are flagged, so nothing is hidden.

## 4. A repair, step by step

```mermaid
flowchart LR
    A["May bill:<br/>Mobile Plus"] --> B["June bill:<br/>missing"]
    B --> C["July bill:<br/>Mobile Plus"]
    B -. "carry May forward" .-> D["June revenue:<br/>AED 149, flagged"]
```

A missing bill does not mean the customer left. We use the last plan we know. (This example shows the rule, not a specific customer.)

## 5. The clean tables

```mermaid
erDiagram
    dim_customer ||--o{ fct_customer_month : "one row per month"
    dim_month ||--o{ fct_customer_month : "has"
    fct_customer_month ||--o{ fct_mrr_movement : "compared with last month"
    fct_customer_month ||--|| fct_churn_snapshot : "adds history"
    dim_customer {
        string customer_id
        date signup_date
        date cancel_date
    }
    fct_customer_month {
        string customer_id
        date month_start
        decimal mrr_aed
    }
    fct_churn_snapshot {
        string customer_id
        date snapshot_month
        int left_next_3m
    }
```

"dim" tables describe things. "fct" tables record what happened. This shape is called a star schema, and Power BI likes it.

## 6. How dbt builds them

```mermaid
flowchart TD
    A["staging<br/>fix types, remove copies"] --> T1{Tests pass?}
    T1 -- yes --> B["core<br/>customer-month table"]
    T1 -- no --> X[Stop]
    B --> T2{Tests pass?}
    T2 -- yes --> C["marts<br/>ready for Power BI"]
    T2 -- no --> X
```

dbt runs SQL files in order and tests each one. If a test fails, the tables that depend on it are not built.

## 7. Revenue over the year

![Waterfall from January to December monthly revenue](images/revenue_movement.png)

Monthly recurring revenue is the sum of every active customer's plan fee. Customers who left took away slightly more than new customers brought in.

The test: start + every movement = end, to the dirham.

## 8. New customers over time

![Heat map of retention by joining month](images/cohort_retention.png)

Each row is a group who joined in the same month. Read across to see how many are still here. Paler means fewer.

## 9. One customer's journey

```mermaid
flowchart LR
    A["Joins on a<br/>monthly plan"] --> B["Network outage,<br/>then a complaint"]
    B --> C["Decision day<br/>We score the risk"]
    C --> D{"Worth<br/>an offer?"}
    D -- yes --> E["Gets an offer"]
    D -- no --> F["Left alone"]
    E --> G["Stays or cancels<br/>in 3 months"]
    F --> G
```

This is an illustration, not a specific customer. We must choose on decision day, before we know the ending.

## 10. Who leaves?

![Share who left by contract, complaints and time as a customer](images/who_leaves.png)

Leaving is **linked to** monthly contracts, complaints and being new. We say "linked to", not "caused by", because nothing here was an experiment.

## 11. No peeking at the future

```mermaid
flowchart LR
    A["Learn from<br/>March to June"] --> B["Outcomes known<br/>by 30 September"]
    B --> C["Decide on<br/>30 September"]
    C --> D["Check what happened<br/>October to December"]
```

The model is tested on a later time than it learned from. That is how it would be used in real life.

## 12. Is the model any good?

![Share of contacted customers who left: model, simple rule and random](images/precision_at_budget.png)

It beats random. It only matches a simple rule based on contract and time as a customer. This is the honest result, and worth saying aloud.

## 13. Can we trust the percentages?

![Predicted risk against actual share who left](images/calibration.png)

Each dot is a tenth of the customers. On the dashed line, the prediction is exactly right. The riskiest group's dot is below the line, so its risk was overstated.

## 14. Risk is not the same as value

```mermaid
flowchart TD
    A["Riskiest customer<br/>28.6% risk, AED 99 a month"] --> A2["Expected saving<br/>AED 41"]
    B["Top value customer<br/>18.6% risk, AED 449 a month"] --> B2["Expected saving<br/>AED 120"]
    A2 --> A3["Offer costs AED 60<br/>Skip"]
    B2 --> B3["Offer costs AED 60<br/>Contact"]
```

Expected saving = risk × 20% success × fee × 60% margin × 12 months. The less risky customer is worth three times as much.

## 15. Four ways to spend the budget

![Net value by strategy with ranges](images/strategy_net_value.png)

The dot is our best guess. The band shows what happens if the offer works less or better than assumed. Right of the zero line is profit.

The top band has no left side. When success is low, that plan contacts almost nobody, so it loses almost nothing.

## 16. When does it pay?

![Success rate needed to break even](images/break_even.png)

The red line is what we assumed. Every bar passes it, so no list pays for itself yet. The value list is closest.

## 17. How the decision was reached

```mermaid
flowchart TD
    A{"Does the offer keep<br/>26 of 100 leavers?"} -- "Don't know" --> B["Run a fair test"]
    B --> C{"Result?"}
    C -- "26 or more" --> D["Spend the budget<br/>on the value list"]
    C -- "Fewer" --> E{"Can it cost<br/>AED 45 or less?"}
    E -- "Yes, and still keeps 20" --> D
    E -- No --> F["Do not run it"]
```

The answer is not "never". It is "find out one number first".

## 18. Try it yourself

Open [the Excel workbook](../outputs/retention_budget_what_if.xlsx). Change a yellow cell, such as the success rate from 20% to 30%, and watch the results turn positive.

## One-page recap

![Recap of the four main results](images/recap.png)

1. Customers who left cancelled out the growth from new ones.
2. The model is modest and no better than a simple rule at the budget cut-off.
3. Ranking by value loses least.
4. The offer must keep 26 of 100 would-be leavers. Nobody has measured that, so test first.
