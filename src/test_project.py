"""Checks on the decision rule, the simulation and the numbers quoted in the docs."""

import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

import churn_model
import generate_data
import policy

M = json.loads(Path("outputs/metrics.json").read_text())


class Policy(unittest.TestCase):
    def test_worked_example(self):
        # 10% risk x 20% success x (AED 500 x 60% x 12 months) = AED 72 saved, minus AED 60
        self.assertAlmostEqual(policy.expected_net_value([0.10], [500])[0], 12)

    def test_never_overspends_and_skips_losses(self):
        score = np.array([5.0, -1.0, 9.0, 2.0])
        self.assertEqual(policy.choose(score, budget=130).tolist(), [2, 0])
        self.assertEqual(policy.choose(score, budget=600, stop_at_zero=True).tolist(), [2, 0, 3])

    def test_tied_customers_count_at_their_average(self):
        risk, left = np.array([0.9, 0.5, 0.5]), np.array([1, 1, 0])
        self.assertEqual(churn_model.precision_at(risk, left, 2), 0.75)


class Simulation(unittest.TestCase):
    def test_same_seed_gives_same_data(self):
        a, b = (generate_data.simulate(np.random.default_rng(1)) for _ in range(2))
        for name in a:
            pd.testing.assert_frame_equal(a[name], b[name])


class Outputs(unittest.TestCase):
    def test_targets_agree_with_metrics(self):
        t = pd.read_csv("powerbi/data/retention_targets.csv")
        plan = M["strategies_at_assumed_success"]["Value, stop at break-even"]
        self.assertEqual(t.contact.sum(), plan["customers_contacted"])
        self.assertLessEqual(plan["spend_aed"], policy.BUDGET_AED)
        self.assertEqual(t.left_oct_dec.sum(), M["test_leavers"])

    def test_workbook_starts_from_the_same_assumptions(self):
        ws = load_workbook("outputs/retention_budget_what_if.xlsx")["What-if"]
        self.assertEqual([ws[f"B{r}"].value for r in range(5, 10)],
                         [policy.BUDGET_AED, policy.OFFER_COST_AED, policy.SUCCESS_RATE, policy.MARGIN, policy.MONTHS_KEPT])

    def test_docs_quote_current_numbers(self):
        s = pd.read_csv("powerbi/data/strategy_results.csv")
        rev = pd.read_csv("powerbi/data/mart_monthly_revenue.csv")
        be, p, ci = M["break_even_success_rate"], M["precision_at_budget"], M["bootstrap_95"]
        at = {n: v["backtest_net_aed"] for n, v in M["strategies_at_assumed_success"].items()}
        gap = at["Value, spend full budget"] - at["Risk alone"]
        wanted = {
            "README.md": [f"{v:,.0f}" for v in s.backtest_net_aed]
            + [f"{100 * v:.0f}" for v in be.values()]
            + [f"{100 * v:.1f}%" for v in p.values()]
            + [f"{M['roc_auc']['model']:.2f}", f"{gap:,.0f}", f"AED {M['break_even_offer_cost_aed']:.0f}"]
            + [f"{v:,.0f}" for v in ci["value_full_minus_risk"]],
            "docs/business-summary.md": [f"{-at[n]:,.0f}" for n in ("Value, spend full budget", "Risk alone", "Random")]
            + [f"{-rev.lost_mrr_aed.sum():,.0f}", f"{rev.new_mrr_aed.sum():,.0f}", f"{100 * rev.customer_churn_rate.mean():.1f}%",
               f"{M['fair_test_customers_per_group']:,}", f"{gap:,.0f}",
               "between {:.0f} and {:.0f}".format(*(100 * v for v in ci["break_even_value_full"]))],
            "docs/interview-prep.md": [f"{v:.3f}" for v in M["validation_log_loss"].values()]
            + [f"{-M['simple_rule_value_full_net_aed']:,.0f}", f"{100 * M['mean_predicted_risk']:.1f}% predicted",
               f"{100 * M['test_leave_rate']:.1f}% left", f"about {M['leavers_model_expected_in_stop_list']:.0f}"],
            "docs/project-manual.md": [f"{100 * be['value_full']:.0f} of 100"],
            "snowflake/setup-guide.md": [f"{rev.closing_mrr_aed.iloc[-1]:,.0f}"],
            "powerbi/dashboard-guide.md": [f"{v:,.0f}" for v in at.values()] + [f"{rev.closing_mrr_aed.iloc[-1]:,.0f}"],
        }
        for path, numbers in wanted.items():
            text = Path(path).read_text(encoding="utf-8")
            for number in numbers:
                self.assertIn(number, text, f"{path} does not quote {number}")


if __name__ == "__main__":
    unittest.main()
