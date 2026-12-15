# Telecom churn: who is worth paying to keep?

**All data here is simulated.** It describes 5,000 customers of a fictional UAE telecom company, "Rimal Telecom", in 2025. The findings show the method. They are not facts about a real company or the UAE market. This is a personal project.

## The finding

**Do not spend the AED 20,000 retention budget yet. Test the offer first.**

- The budget reaches 333 customers at AED 60 each. Spent on the best list, it pays for itself only if the offer keeps 26 of every 100 customers who would have left. I assumed 20, so the campaign would lose about AED 4,833.
- How you pick customers matters a lot. Ranking by risk alone would need 44 of every 100, and picking at random would need 57.
- At 20% success, the offer would have to cost AED 45 or less to break even.

![Success rate needed to break even for three ways of choosing customers](docs/images/break_even.png)

## Results

Decision date: 30 September 2025. Checked against who really left from October to December. Offer success is assumed at 20%.

| How customers are chosen | Contacted | Leavers reached | Net value (AED) | If success is 10% | If success is 30% |
|---|---:|---:|---:|---:|---:|
| By value, stop at break-even | 76 | 4 | -3,126 | -60 | 3,221 |
| By value, spend full budget | 333 | 31 | -4,833 | -12,406 | 2,741 |
| By risk alone | 333 | 38 | -10,963 | -15,471 | -6,454 |
| At random (average) | 333 | 24 | -13,029 | -16,504 | -9,553 |

"Value" means the expected margin saved minus the offer cost. The first row plans again for each success rate, so it contacts 1 customer at 10% and 325 at 30%.

With both lists at 333 customers, value beats risk alone by AED 6,130 (95% range 1,320 to 11,732).

**The churn model is modest.** It scores 0.61 on ROC AUC, where 0.5 is guessing. Of the 333 customers it ranks riskiest, 11.4% left, against 7.1% for random contact. A simple rule using contract type and time as a customer does just as well (11.6%). Most of the gain comes from adding the customer's fee to the ranking, not from machine learning.

## Dashboard

Three pages in Power BI: [powerbi/telecom_churn.pbix](powerbi/telecom_churn.pbix). All data is simulated. How to use it: [dashboard guide](powerbi/dashboard-guide.md).

**Revenue.** Did new customers replace the revenue that left? Pick one or more quarters.

![Revenue page](docs/images/powerbi_page1.png)

**Who leaves.** Which customers leave most often. Filter by contract, payment and emirate.

![Who leaves page](docs/images/powerbi_page2.png)

**Call planner.** Does a retention offer pay for itself? Pick how many customers to call and how often the offer works. The call list changes with it.

![Call planner page](docs/images/powerbi_page3.png)

## Assumptions

I set these before seeing any result and did not change them afterwards.

| Assumption | Value | Why it matters |
|---|---|---|
| Budget | AED 20,000 | Sets how many customers we can reach |
| Offer cost | AED 60 | AED 50 bill credit plus AED 10 for the call, paid for everyone contacted |
| Offer success rate | 20%, shown from 10% to 30% | The least certain number. Past offers cannot answer it, because they went mostly to people who complained |
| Margin on the monthly fee | 60% | Turns revenue into value |
| A saved customer stays | 12 months | Longer makes every offer worth more |

## How it works

```mermaid
flowchart LR
    A[Simulated raw files] --> B[dbt: clean]
    B --> C[dbt: customer-month table]
    C --> D[Revenue and retention]
    C --> E[Churn model]
    E --> F[Rank by value]
    F --> G[Excel what-if]
    D --> H[Power BI files]
    F --> H
```

1. **Simulate.** A seeded script writes seven raw files with realistic faults: duplicates, missing bills and impossible dates.
2. **Clean and model.** dbt, a tool that runs and tests SQL in order, builds the tables in DuckDB, a small local database.
3. **Test.** Opening revenue plus new, upgrades, downgrades and lost must equal closing revenue to the dirham, every month.
4. **Predict.** The model learns from March to June and is tested once on September. It sees nothing dated after the decision day.
5. **Decide.** Customers are ranked by expected value saved minus offer cost, within the budget.

## Run it

You need Python 3.12. On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run_all.py
```

On Mac or Linux, use `.venv/bin/python`. The last command simulates the data, builds and tests the tables, trains the model, and redraws the workbook and charts.

## Where to look

| File | What it is |
|---|---|
| [docs/project-manual.md](docs/project-manual.md) | The project in pictures. Start here |
| [docs/business-summary.md](docs/business-summary.md) | One page for a manager |
| [outputs/retention_budget_what_if.xlsx](outputs/retention_budget_what_if.xlsx) | Change the budget, cost or success rate and see the result |
| [powerbi/dashboard-guide.md](powerbi/dashboard-guide.md) | How to use and refresh the dashboard |
| [snowflake/setup-guide.md](snowflake/setup-guide.md) | How to run the SQL on Snowflake. Not yet run there |

## Limits

- The patterns are ones I simulated, so they cannot show what drives churn in real life.
- The offer's effect is assumed, not measured. The back-test only checks who left, not who could have been saved.
- There is one test month. The ranges cover chance in which customers left, not how the result might differ in another season.
- Some customers received past offers, which slightly lowers the number who left.

## Data credit

No outside data. Everything is created by [src/generate_data.py](src/generate_data.py).
