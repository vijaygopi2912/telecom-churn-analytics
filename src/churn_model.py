"""Predict who leaves in the next three months, then decide who is worth an offer.

Time split (the model never sees anything dated after the day it is used):
  choose the model : fit on the 31 Mar snapshot, compare on 30 Jun
  final fit        : 31 Mar to 30 Jun snapshots, whose outcomes are known by 30 Sep
  test, used once  : 30 Sep snapshot, checked against Oct-Dec
"""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

import policy

TRAIN = pd.to_datetime(["2025-03-01", "2025-04-01", "2025-05-01", "2025-06-01"])
TEST = pd.Timestamp("2025-09-01")
PLAIN = ["mrr_aed", "is_monthly", "is_manual_pay", "is_home", "renewal_next_3m", "complaints_3m",
         "late_bills_3m", "offer_accepted_3m", "data_use_change"]
SKEWED = ["tenure_months", "outage_minutes_3m"]
FEATURES = PLAIN + SKEWED
OUT = Path("outputs")
PBI = Path("powerbi/data")


def load_snapshots():
    with duckdb.connect("data/telecom.duckdb", read_only=True) as con:
        df = con.sql("select * from fct_churn_snapshot order by snapshot_month, customer_id").df()
    df["is_monthly"] = (df.contract_type == "Monthly").astype(int)
    df["is_manual_pay"] = (df.payment_method == "Manual").astype(int)
    df["is_home"] = (df["product"] == "Home").astype(int)
    df["tenure_band"] = pd.cut(df.tenure_months, [-1, 5, 36, 999], labels=["0-5", "6-36", "37+"]).astype(str)
    return df


def logistic():
    prepare = make_column_transformer(
        (StandardScaler(), PLAIN),
        (make_pipeline(FunctionTransformer(np.log1p), StandardScaler()), SKEWED),
    )
    return make_pipeline(prepare, LogisticRegression(max_iter=1000))


def boosted_trees():
    return HistGradientBoostingClassifier(learning_rate=0.05, max_iter=100, max_leaf_nodes=8, random_state=0)


def baseline_risk(train, test):
    """Simple rule: the past leaving rate for the customer's contract type and time with us."""
    keys = ["contract_type", "tenure_band"]
    rate = train.groupby(keys).left_next_3m.mean().rename("rate").reset_index()
    return test[keys].merge(rate, how="left", on=keys).rate.to_numpy()


def precision_at(risk, left, k):
    """Share of the top k who really left. Customers tied at the cut-off count at their average."""
    cutoff = np.sort(risk)[-k]
    above, tied = risk > cutoff, risk == cutoff
    return (left[above].sum() + left[tied].mean() * (k - above.sum())) / k


def break_even_success(chosen, left, fee):
    """Share of would-be leavers the offer must keep for the list to pay for itself."""
    return len(chosen) * policy.OFFER_COST_AED / (left[chosen] * policy.value_if_saved(fee)[chosen]).sum()


def customers_needed_per_group(leave_rate, success_rate):
    """Size of each group in a fair test: 80% power, 5% two-sided significance."""
    treated = leave_rate * (1 - success_rate)
    noise = leave_rate * (1 - leave_rate) + treated * (1 - treated)
    return int(np.ceil((1.96 + 0.8416) ** 2 * noise / (leave_rate - treated) ** 2))


def bootstrap(test, left, fee, scores, k, draws=2000):
    """95% ranges from redrawing the test customers with replacement."""
    rng = np.random.default_rng(0)
    rows = []
    for _ in range(draws):
        i = rng.integers(0, len(test), len(test))
        y, f = left[i], fee[i]
        net = {}
        for name, (score, stop) in scores.items():
            net[name] = policy.backtest_net_value(policy.choose(score[i], stop_at_zero=stop), y, f)
        rows.append(net | {
            "value_minus_risk": net["value"] - net["risk"],
            "value_full_minus_risk": net["value_full"] - net["risk"],
            "break_even_value_full": break_even_success(policy.choose(scores["value_full"][0][i]), y, f),
            "precision_model": precision_at(scores["risk"][0][i], y, k),
        })
    return pd.DataFrame(rows).quantile([0.025, 0.975]).round(4)


def main():
    OUT.mkdir(exist_ok=True)
    PBI.mkdir(parents=True, exist_ok=True)
    snaps = load_snapshots()
    train = snaps[snaps.snapshot_month.isin(TRAIN)]
    test = snaps[snaps.snapshot_month == TEST].reset_index(drop=True)
    assert TRAIN.max() + pd.DateOffset(months=3) <= TEST, "training outcomes must be known by the test date"

    # 1. Choose between two models using training months only. Probabilities feed the AED sums, so use log loss.
    fit, check = train[train.snapshot_month == TRAIN[0]], train[train.snapshot_month == TRAIN[-1]]
    candidates = {"Logistic regression": logistic(), "Boosted trees": boosted_trees()}
    validation = {}
    for name, model in candidates.items():
        p = model.fit(fit[FEATURES], fit.left_next_3m).predict_proba(check[FEATURES])[:, 1]
        validation[name] = log_loss(check.left_next_3m, p)
    chosen_model = min(validation, key=validation.get)

    # 2. Refit on all training months, then score the test month once.
    model = candidates[chosen_model].fit(train[FEATURES], train.left_next_3m)
    risk = model.predict_proba(test[FEATURES])[:, 1]
    base = baseline_risk(train, test)
    left = test.left_next_3m.to_numpy().astype(int)
    fee = test.mrr_aed.to_numpy().astype(float)
    k = int(policy.BUDGET_AED // policy.OFFER_COST_AED)

    # 3. Who to contact. "value" stops when the next offer would lose money; the others spend the whole budget.
    net = policy.expected_net_value(risk, fee)
    scores = {"value": (net, True), "value_full": (net, False), "risk": (risk, False)}
    labels = {"value": "Value, stop at break-even", "value_full": "Value, spend full budget",
              "risk": "Risk alone"}
    ranges = bootstrap(test, left, fee, scores, k)
    rows = []
    for name, (score, stop) in scores.items():
        for s in policy.SUCCESS_RANGE:
            # The plan is redone for each success rate, because the break-even point moves with it.
            ranked = policy.expected_net_value(risk, fee, s) if name.startswith("value") else score
            c = policy.choose(ranked, stop_at_zero=stop)
            rows.append({"strategy": labels[name], "success_rate": s, "customers_contacted": len(c),
                         "spend_aed": len(c) * policy.OFFER_COST_AED, "leavers_reached": int(left[c].sum()),
                         "expected_net_aed": policy.expected_net_value(risk, fee, s)[c].sum(),
                         "backtest_net_aed": policy.backtest_net_value(c, left, fee, s)})
    everyone = np.arange(len(test))
    for s in policy.SUCCESS_RANGE:  # random contact: the exact average over all possible draws
        rows.append({"strategy": "Random", "success_rate": s, "customers_contacted": k,
                     "spend_aed": k * policy.OFFER_COST_AED, "leavers_reached": left.mean() * k,
                     "expected_net_aed": policy.expected_net_value(risk, fee, s).mean() * k,
                     "backtest_net_aed": policy.backtest_net_value(everyone, left, fee, s) / len(test) * k})
    strategies = pd.DataFrame(rows).round(2)

    chosen = policy.choose(net, stop_at_zero=True)
    full_list = policy.choose(net)
    break_even = {"value_full": break_even_success(full_list, left, fee),
                  "risk": break_even_success(policy.choose(risk), left, fee),
                  "random": break_even_success(everyone, left, fee)}
    pick = lambda name, s=policy.SUCCESS_RATE: strategies.query("strategy == @name and success_rate == @s").iloc[0].to_dict()
    deciles = pd.DataFrame({"risk": risk, "left": left})
    deciles["group"] = pd.qcut(deciles.risk.rank(method="first"), 10, labels=range(1, 11))
    calibration = deciles.groupby("group", observed=True).agg(
        customers=("left", "size"), predicted=("risk", "mean"), actual=("left", "mean")).reset_index()

    metrics = {
        "validation_log_loss": validation, "chosen_model": chosen_model,
        "train_rows": len(train), "train_leave_rate": train.left_next_3m.mean(),
        "test_customers": len(test), "test_leavers": int(left.sum()), "test_leave_rate": left.mean(),
        "mean_predicted_risk": risk.mean(),
        "roc_auc": {"model": roc_auc_score(left, risk), "baseline": roc_auc_score(left, base)},
        "average_precision": {"model": average_precision_score(left, risk), "baseline": average_precision_score(left, base)},
        "brier": {"model": brier_score_loss(left, risk), "baseline": brier_score_loss(left, base),
                  "same_risk_for_all": brier_score_loss(left, np.full(len(left), train.left_next_3m.mean()))},
        "budget_customers": k,
        "precision_at_budget": {"model": precision_at(risk, left, k), "baseline": precision_at(base, left, k), "random": left.mean()},
        "strategies_at_assumed_success": {n: pick(n) for n in [*labels.values(), "Random"]},
        "break_even_success_rate": break_even,
        "break_even_offer_cost_aed": policy.SUCCESS_RATE * policy.OFFER_COST_AED / break_even["value_full"],
        # Does the gain come from the model or from looking at the fee? Same value ranking, simple-rule risk.
        "simple_rule_value_full_net_aed": policy.backtest_net_value(policy.choose(policy.expected_net_value(base, fee)), left, fee),
        "leavers_model_expected_in_stop_list": risk[chosen].sum(),
        "fair_test_customers_per_group": customers_needed_per_group(left[full_list].mean(), break_even["value_full"]),
        "bootstrap_95": {c: ranges[c].tolist() for c in ranges},
    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2, default=float) + "\n", newline="\n")

    targets = test[["customer_id", "plan_name", "contract_type", "tenure_months", "complaints_3m", "mrr_aed"]].copy()
    targets["risk"] = risk.round(6)
    targets["expected_net_aed"] = net.round(2)
    targets["value_rank"] = targets.expected_net_aed.rank(method="first", ascending=False).astype(int)
    targets["risk_rank"] = targets.risk.rank(method="first", ascending=False).astype(int)
    targets["contact"] = np.isin(np.arange(len(test)), chosen).astype(int)
    targets["left_oct_dec"] = left
    save = lambda df, path: df.round(dict.fromkeys(df.select_dtypes("number"), 6)).convert_dtypes().to_csv(path, index=False, lineterminator="\n")
    save(targets.sort_values("value_rank"), PBI / "retention_targets.csv")
    save(strategies, PBI / "strategy_results.csv")
    save(calibration.round(4), OUT / "calibration.csv")
    if chosen_model == "Logistic regression":
        odds = pd.DataFrame({"feature": FEATURES, "odds_ratio_per_sd": np.exp(model[-1].coef_[0]).round(3)})
        save(odds.sort_values("odds_ratio_per_sd", ascending=False), OUT / "model_weights.csv")

    with duckdb.connect("data/telecom.duckdb", read_only=True) as con:
        for table, order in {"dim_customer": "customer_id", "dim_month": "month_start", "mart_customer_month": "1, 2",
                             "mart_monthly_revenue": "1", "mart_cohort_retention": "1, 2", "mart_data_quality": "issue"}.items():
            save(con.sql(f"select * from {table} order by {order}").df(), PBI / f"{table}.csv")
    print(json.dumps(metrics, indent=2, default=float))


if __name__ == "__main__":
    main()
