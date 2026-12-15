"""Create the raw files of a fictional UAE telecom company, "Rimal Telecom".

Everything here is simulated. The chance of leaving depends on things we also record
(complaints, contract, outages) and on a hidden "satisfaction" score that we do not,
so a model can find a signal but can never be perfect.

Extract rule: customers active on 31 Jan 2025, plus everyone who joined later in 2025.
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2025
N_OPENING = 3_900
N_JOINERS = 1_100
RAW = Path("data/raw")
MONTHS = pd.date_range("2025-01-01", periods=12, freq="MS")

PLANS = pd.DataFrame(
    [
        ("P1", "Mobile Basic", "Mobile", 99, 10),
        ("P2", "Mobile Plus", "Mobile", 149, 30),
        ("P3", "Mobile Max", "Mobile", 249, 100),
        ("P4", "Home Fibre 250", "Home", 299, 800),
        ("P5", "Home Fibre 1G", "Home", 449, 1500),
    ],
    columns=["plan_id", "plan_name", "product", "monthly_fee_aed", "typical_data_gb"],
)
FEE = PLANS.monthly_fee_aed.to_numpy()
DATA_GB = PLANS.typical_data_gb.to_numpy()
# A plan change stays inside the same product: Basic <-> Plus <-> Max, 250 <-> 1G.
UPGRADE = np.array([1, 2, 2, 4, 4])
DOWNGRADE = np.array([0, 0, 1, 3, 3])


def simulate(rng):
    """Walk every customer through the year, one month at a time."""
    n = N_OPENING + N_JOINERS
    opening = np.arange(n) < N_OPENING
    tenure_days = np.minimum(rng.exponential(900, n), 3650).astype(int)
    signup = np.where(
        opening,
        np.datetime64("2025-01-31") - tenure_days.astype("timedelta64[D]"),
        np.datetime64("2025-02-01") + rng.integers(0, 334, n).astype("timedelta64[D]"),
    )
    signup_month = signup.astype("datetime64[M]")
    plan = rng.choice(5, n, p=[0.30, 0.28, 0.15, 0.18, 0.09])
    annual = rng.random(n) < np.where(plan >= 3, 0.75, 0.45)
    autopay = rng.random(n) < 0.55
    satisfaction = rng.normal(0, 1, n)  # hidden: never written to a file
    area_quality = rng.choice([0.6, 1.0, 1.8], n, p=[0.4, 0.4, 0.2])

    cancel = np.full(n, np.datetime64("NaT", "D"))
    offer_until = np.full(n, -1)
    complaints_prev = np.zeros(n)
    bills, payments, usage, complaints, offers = [], [], [], [], []

    for m, month in enumerate(MONTHS):
        month_d = np.datetime64(month, "D")
        days = month.days_in_month
        ids = np.flatnonzero((signup_month <= np.datetime64(month, "M")) & np.isnat(cancel))
        k = len(ids)
        satisfaction[ids] += rng.normal(0, 0.35, k)

        # Plan changes happen before the bill is issued.
        r = rng.random(k)
        if m:
            plan[ids] = np.where(r < 0.012, UPGRADE[plan[ids]], np.where(r > 0.990, DOWNGRADE[plan[ids]], plan[ids]))

        outage = np.round(rng.gamma(0.5, 60 * area_quality[ids])).astype(int)
        gb = DATA_GB[plan[ids]] * 0.6 * np.exp(0.12 * satisfaction[ids] + rng.normal(0, 0.25, k))
        minutes = np.where(plan[ids] < 3, rng.gamma(4, 60, k) * np.exp(0.08 * satisfaction[ids]), 0)
        usage.append(pd.DataFrame({"customer_id": ids, "usage_month": month, "data_gb": gb.round(1),
                                   "voice_minutes": minutes.round().astype(int), "outage_minutes": outage}))

        bills.append(pd.DataFrame({"customer_id": ids, "bill_month": month, "plan_id": PLANS.plan_id.to_numpy()[plan[ids]],
                                   "amount_aed": FEE[plan[ids]] + np.round(rng.exponential(6, k), 2)}))
        late = rng.random(k) < np.where(autopay[ids], 0.03, 0.14) * np.exp(-0.3 * satisfaction[ids])
        paid_day = np.where(late, rng.integers(16, 45, k), rng.integers(2, 15, k))
        payments.append(pd.DataFrame({"customer_id": ids, "bill_month": month,
                                      "paid_date": month_d + paid_day.astype("timedelta64[D]")}))

        n_complaints = rng.poisson(0.05 * np.exp(-0.35 * satisfaction[ids] + outage / 150))
        n_complaints = np.minimum(n_complaints, 3)
        who = np.repeat(ids, n_complaints)
        opened = month_d + rng.integers(0, days, len(who)).astype("timedelta64[D]")
        opened = np.maximum(opened, signup[who])
        complaints.append(pd.DataFrame({
            "customer_id": who, "opened_date": opened,
            "resolved_date": opened + np.ceil(rng.exponential(6, len(who))).astype("timedelta64[D]"),
            "category": rng.choice(["Network", "Billing", "Service"], len(who), p=[0.45, 0.35, 0.20]),
        }))

        # Past offers went mostly to people who complained, so they are NOT a fair test of the offer.
        sent = rng.random(k) < np.where(n_complaints > 0, 0.25, 0.01)
        to = ids[sent]
        accepted = rng.random(len(to)) < 0.45
        offers.append(pd.DataFrame({"customer_id": to, "offer_date": month_d + np.timedelta64(days - 1, "D"),
                                    "offer_type": "Bill credit", "credit_aed": 50, "accepted": accepted}))
        offer_until[to[accepted]] = m + 3

        # Nobody leaves in January: the extract starts with customers active on 31 January.
        if m:
            months_in = ((np.datetime64(month, "M") - signup_month[ids]).astype(int))
            renewal = annual[ids] & (months_in > 0) & (months_in % 12 == 0)
            logit = (
                -4.45
                - 0.55 * satisfaction[ids]
                + 0.75 * ~annual[ids]
                + 1.10 * renewal
                + 0.45 * (months_in < 6)
                - 0.45 * (months_in > 36)
                + 0.60 * np.minimum(n_complaints + complaints_prev[ids], 3)
                + 0.30 * (outage > 120)
                + 0.35 * late
                - 0.60 * (offer_until[ids] >= m)
            )
            leaves = rng.random(k) < 1 / (1 + np.exp(-logit))
            gone = ids[leaves]
            first = np.maximum(signup[gone], month_d)
            room = ((month_d + np.timedelta64(days - 1, "D")) - first).astype(int)
            cancel[gone] = first + np.floor(rng.random(len(gone)) * (room + 1)).astype("timedelta64[D]")
        complaints_prev[ids] = n_complaints

    customers = pd.DataFrame({
        "customer_id": np.arange(n), "signup_date": signup, "cancel_date": cancel,
        "emirate": rng.choice(["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Ras Al Khaimah"], n, p=[0.38, 0.30, 0.18, 0.08, 0.06]),
        "contract_type": np.where(annual, "12-month", "Monthly"),
        "payment_method": np.where(autopay, "Autopay", "Manual"),
    })
    tables = {"customers": customers, "plans": PLANS.copy()}
    for name, parts in dict(bills=bills, payments=payments, usage=usage, complaints=complaints, offers=offers).items():
        tables[name] = pd.concat(parts, ignore_index=True)
    return tables


def finish(tables):
    """Turn row numbers into the IDs a real system would export."""
    for name, table in tables.items():
        if "customer_id" in table:
            table["customer_id"] = "C" + (table.customer_id + 10_001).astype(str)
    for name, prefix in dict(bills="B", complaints="T", offers="O").items():
        tables[name].insert(0, name[:-1] + "_id", prefix + (tables[name].index + 100_001).astype(str))
    bills = tables["bills"]
    bills["due_date"] = bills.bill_month + pd.Timedelta(days=14)
    pay = tables["payments"].merge(bills[["customer_id", "bill_month", "bill_id", "amount_aed"]])
    # The extract was taken on 31 Dec 2025, so later events are not in it.
    end = pd.Timestamp("2025-12-31")
    tables["payments"] = pay.loc[pay.paid_date <= end, ["bill_id", "paid_date", "amount_aed"]].reset_index(drop=True)
    resolved = tables["complaints"]["resolved_date"]
    tables["complaints"]["resolved_date"] = resolved.where(resolved <= end)
    return tables


def add_defects(tables, rng):
    """Damage a few rows on purpose, in the ways real exports are damaged."""
    customers = tables["customers"]
    leavers = customers.index[customers.cancel_date.notna()]
    bad_cancel = rng.choice(leavers, 12, replace=False)  # year typed wrong: cancelled before joining
    customers.loc[bad_cancel, "cancel_date"] = customers.loc[bad_cancel, "signup_date"] - pd.Timedelta(days=200)
    stayers = customers.index[customers.cancel_date.isna()]
    bad_signup = rng.choice(stayers, 10, replace=False)  # sign-up in the future
    customers.loc[bad_signup, "signup_date"] += pd.DateOffset(years=20)
    messy = rng.choice(customers.index, 350, replace=False)
    customers.loc[messy[:200], "emirate"] = customers.loc[messy[:200], "emirate"].str.upper()
    customers.loc[messy[200:], "emirate"] = " " + customers.loc[messy[200:], "emirate"].str.lower() + " "

    complaints = tables["complaints"]
    bad = rng.choice(complaints.index[complaints.resolved_date.notna()], 20, replace=False)
    complaints.loc[bad, "resolved_date"] = complaints.loc[bad, "opened_date"] - pd.Timedelta(days=30)

    # Missing bills, but not for customers whose dates we repair from their bills.
    damaged = customers.customer_id[np.r_[bad_cancel, bad_signup]]
    bills = tables["bills"]
    ok = bills.index[~bills.customer_id.isin(damaged)]
    missing = rng.choice(ok, 260, replace=False)
    gone = bills.loc[missing, "bill_id"]
    tables["bills"] = bills.drop(missing)
    tables["payments"] = tables["payments"].loc[~tables["payments"].bill_id.isin(gone)]

    # Exact duplicate rows, as if a file had been loaded twice.
    for name, copies in dict(customers=60, bills=300, payments=200, usage=250, complaints=40).items():
        table = tables[name]
        dup = table.sample(copies, random_state=rng.integers(1_000_000))
        tables[name] = pd.concat([table, dup]).sort_values(list(table.columns[:2]), kind="stable")
    return tables


def main():
    rng = np.random.default_rng(SEED)
    tables = add_defects(finish(simulate(rng)), rng)
    RAW.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(RAW / f"{name}.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
        print(f"{name:<11}{len(table):>7,} rows")


if __name__ == "__main__":
    main()
