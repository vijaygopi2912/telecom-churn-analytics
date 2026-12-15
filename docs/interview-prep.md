# Interview questions and answers

*The data is simulated for a fictional company. Say so first.*

## The one-minute version

> "I built a personal project on simulated telecom data: 5,000 customers over a year. The question was who to pay to keep, with AED 20,000. I cleaned and modelled the data in dbt, predicted who would leave, and ranked customers by the value we might save, minus the offer cost. The honest answer was don't spend it yet. The offer has to keep 26 of every 100 would-be leavers to pay for itself, and nobody has measured that. So I recommended a test first."

## The business

**Why not just contact the riskiest customers?**
Many of them pay little. The riskiest customer pays AED 99 a month. The top customer on the value list is less risky but pays AED 449, so the expected saving is three times as large. Ranking by value reached fewer leavers (31 against 38) but lost AED 6,130 less.

**Your campaign loses money. Isn't that a failed project?**
No. It stops a loss and says exactly what would change the answer: a success rate of 26%, or a cost of AED 45.

**Why not use the past offers to find the success rate?**
They went mostly to customers who had complained, and complaints are linked to leaving. Comparing them with everyone else would mix the offer's effect with the complaint's. Only a random test separates the two.

**How big would the test be?**
About 1,930 customers in each group to detect a 26% effect, with the usual 80% power and 5% significance. Few customers leave in any three months, so small tests cannot tell.

## The model

**How do you define churn?**
A customer has left if they cancel in the three months after the snapshot day.

**How did you avoid leakage, where the model sees the future?**
I split by time. Training uses the March to June snapshots, whose outcomes were known by 30 September. Testing uses 30 September. Every input looks backwards, and a dbt test recounts complaints from the raw dates to confirm it.

**Why not a random split?**
The same customer appears in several months. A random split would put a customer's future in training and their past in testing.

**How good is the model?**
Modest. ROC AUC is 0.61, where 0.5 is guessing. Among the 333 customers the budget reaches, 11.4% left, against 7.1% on average.

**Did it beat the baseline?**
Not at the budget cut-off. A rule based on contract and time as a customer found 11.6%. The model is slightly better across the whole list (0.61 against 0.59). Used in the value ranking, the simple rule loses AED 5,907 and the model AED 4,833, a small gap. In a real job I might start with the rule, because it is easier to run and explain.

**Why logistic regression?**
I compared it with boosted trees on training months only. It had the lower error (log loss 0.246 against 0.251), and it is easier to explain.

**What is calibration, and why does it matter here?**
It asks whether "10% risk" means 10 in 100 really leave. I multiply risk by money, so the number itself must be right, not only the order. Overall it was close: 7.2% predicted, 7.1% left. At the top it was too high: 13.9% predicted, 11.3% left.

**Your short list of 76 had only 4 leavers. Why?**
The model expected about 10. Some of that is chance in a small group, and some is the model being too confident at the top. It is one more reason to test before spending.

## The data work

**What is dbt?**
A tool that runs SQL files in the right order and tests the results. Each file is one table. If a test fails, the tables that depend on it are not built.

**Which test are you proudest of?**
The tie-out. Opening revenue plus new, upgrades, downgrades and lost must equal closing revenue every month. The two sides are calculated separately, so a missing customer would break it.

**Did a test ever catch something?**
Yes. Three customer-months had no revenue, because the only bill in their active months was missing. The "no empty revenue" test failed, and the fix was to use their final bill to find the plan.

**How did you handle missing bills?**
A missing bill does not mean the customer stopped paying for a plan. I carried forward the last known plan and flagged 253 rows.

**Have you used Snowflake?**
Answer for yourself. For this project: the SQL is written to be portable and a setup guide is included, but it has only been run on DuckDB.

## Weak points to admit first

- The data is simulated, so it proves the method, not a fact about customers.
- The success rate, margin and months kept are assumptions.
- There was one test period.
