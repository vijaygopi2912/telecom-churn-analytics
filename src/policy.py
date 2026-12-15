"""The retention offer assumptions and the rule that picks who to contact.

These numbers are assumptions, set before any result was seen. They are not findings.
"""

import numpy as np

BUDGET_AED = 20_000
OFFER_COST_AED = 60  # 50 bill credit + 10 for the call, paid for everyone we contact
SUCCESS_RATE = 0.20  # share of would-be leavers who stay because of the offer
SUCCESS_RANGE = (0.10, 0.20, 0.30)
MARGIN = 0.60  # share of the monthly fee left after the cost of service
MONTHS_KEPT = 12  # how long a saved customer stays


def value_if_saved(monthly_fee):
    return np.asarray(monthly_fee, dtype=float) * MARGIN * MONTHS_KEPT


def expected_net_value(risk, monthly_fee, success_rate=SUCCESS_RATE):
    """Expected AED saved by contacting a customer, minus the cost of the offer."""
    return np.asarray(risk) * success_rate * value_if_saved(monthly_fee) - OFFER_COST_AED


def choose(score, budget=BUDGET_AED, stop_at_zero=False):
    """Indexes of the highest scores the budget can reach. Optionally skip scores of zero or less."""
    score = np.asarray(score)
    best = np.argsort(-score, kind="stable")[: int(budget // OFFER_COST_AED)]
    return best[score[best] > 0] if stop_at_zero else best


def backtest_net_value(chosen, left, monthly_fee, success_rate=SUCCESS_RATE):
    """Net AED if the offer works at success_rate on the chosen customers who really did leave."""
    saved = (np.asarray(left)[chosen] * value_if_saved(monthly_fee)[chosen]).sum() * success_rate
    return saved - len(chosen) * OFFER_COST_AED
