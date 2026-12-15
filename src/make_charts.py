"""Draw every picture used in the docs from the project's own output files."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

import duckdb

IMG = Path("docs/images")
PBI = Path("powerbi/data")
BLUE, GREY, RED, GREEN, INK, MUTED = "#257de0", "#b4b4b4", "#dc3c3d", "#008a17", "#191919", "#666666"
BLUES = LinearSegmentedColormap.from_list("blues", ["#0e3d7e", "#257de0", "#cce3fd"][::-1])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#d0d0d0", "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.titlepad": 14, "figure.dpi": 130, "svg.hashsalt": "x",
})


def save(fig, name, note="Simulated data, fictional company."):
    fig.text(0.01, 0.005, note, fontsize=8.5, color=MUTED, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(IMG / f"{name}.png", metadata={"Software": None})
    plt.close(fig)


def hbars(ax, labels, values, texts, colors):
    ax.barh(labels, values, color=colors, height=0.55)
    ax.invert_yaxis()
    ax.tick_params(length=0)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.set_xticks([])
    pad = max(abs(np.asarray(values))) * 0.015
    for i, (v, t) in enumerate(zip(values, texts)):
        ax.text(max(v, 0) + pad, i, t, va="center", fontweight="bold")


def break_even(m, ax):
    be = m["break_even_success_rate"]
    values = [100 * be[k] for k in ("value_full", "risk", "random")]
    hbars(ax, ["Rank by value", "Rank by risk alone", "Pick at random"], values, [f"{v:.0f} of 100" for v in values], [BLUE, GREY, GREY])
    ax.axvline(20, color=RED, lw=2, ls="--")
    ax.text(20.6, -0.48, "Assumed: 20", color=INK, fontsize=10, va="center")
    ax.set_ylim(2.5, -0.75)
    ax.set_xlim(0, 70)


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    m = json.loads(Path("outputs/metrics.json").read_text())
    strategies = pd.read_csv(PBI / "strategy_results.csv")

    # 1. Headline
    fig, ax = plt.subplots(figsize=(9, 3.9))
    break_even(m, ax)
    fig.suptitle(f"The offer must keep {100 * m['break_even_success_rate']['value_full']:.0f} of every 100 would-be leavers to pay for itself",
                 x=0.01, ha="left", fontweight="bold", fontsize=14)
    save(fig, "break_even", "Success rate needed when 333 customers are contacted at AED 60 each. Simulated data, fictional company.")

    # 2. Net value by strategy, with the range for the assumed success rate
    wide = strategies.pivot(index="strategy", columns="success_rate", values="backtest_net_aed")
    order = ["Value, stop at break-even", "Value, spend full budget", "Risk alone", "Random"]
    wide = wide.loc[order]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    y = np.arange(4)
    ax.axvline(0, color=INK, lw=1)
    ax.hlines(y, wide.min(axis=1), wide.max(axis=1), color="#9dc8f7", lw=9)
    ax.plot(wide[0.2], y, "o", ms=12, color=BLUE, mec="white", mew=2)
    for i, name in enumerate(order):
        ax.text(wide[0.2].iloc[i], i - 0.23, f"{wide[0.2].iloc[i]:,.0f}", ha="center", va="bottom", fontweight="bold")
    ax.set_yticks(y, [f"{n}\n({c:.0f} contacted)" for n, c in
                      strategies[strategies.success_rate == 0.2].set_index("strategy").customers_contacted.loc[order].items()])
    ax.set_ylim(3.5, -0.7)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.set_xlabel("Net AED in the Oct-Dec back-test. Dot: 20% offer success. Band: 10% to 30%.")
    fig.suptitle("Ranking by value loses least, but at 20% success it still loses", x=0.01, ha="left", fontweight="bold", fontsize=14)
    save(fig, "strategy_net_value")

    # 3. Recurring revenue from January to December
    rev = pd.read_csv(PBI / "mart_monthly_revenue.csv")
    steps = [("31 Jan", rev.closing_mrr_aed.iloc[0]), *[(label, rev[f"{c}_mrr_aed"].sum()) for label, c in
             [("New", "new"), ("Upgrades", "upgrade"), ("Downgrades", "downgrade"), ("Lost", "lost")]], ("31 Dec", rev.closing_mrr_aed.iloc[-1])]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    level = 0
    for i, (label, v) in enumerate(steps):
        total = i in (0, 5)
        bottom = 0 if total else level
        ax.bar(i, v / 1000, bottom=bottom / 1000, color="#8a8a8a" if total else GREEN if v > 0 else RED, width=0.6)
        level = v if total else level + v
        ax.text(i, (max(bottom, bottom + v)) / 1000 + 8, f"{v / 1000:,.1f}" if total else f"{v / 1000:+,.1f}", ha="center", fontweight="bold")
    ax.set_xticks(range(6), [s[0] for s in steps])
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_title("New customers almost replaced the revenue lost. Upgrades made the growth.")
    ax.set_ylim(0, 1150)
    save(fig, "revenue_movement", "Monthly recurring revenue, AED thousand, 2025. Simulated data, fictional company.")

    # 4. Cohort retention
    coh = pd.read_csv(PBI / "mart_cohort_retention.csv")
    grid = coh.pivot(index="signup_month", columns="months_since_joining", values="retention_rate")
    size = coh.groupby("signup_month").cohort_customers.first()
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.imshow(grid, cmap=BLUES, vmin=0.6, vmax=1, aspect="auto")
    for (r, c), v in np.ndenumerate(grid.to_numpy()):
        if not np.isnan(v):
            ax.text(c, r, f"{100 * v:.0f}", ha="center", va="center", color="white" if v > 0.78 else INK, fontsize=10)
    ax.set_yticks(range(len(grid)), [f"{pd.Timestamp(d):%b} ({size[d]})" for d in grid.index])
    ax.set_xticks(range(grid.shape[1]))
    ax.set_xlabel("Months since joining")
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    six = coh[coh.months_since_joining == 6]
    ax.set_title(f"After six months, {100 * six.active_customers.sum() / six.cohort_customers.sum():.0f} of every 100 new customers were still here")
    save(fig, "cohort_retention", "% still active, by joining month (number who joined). Simulated data, fictional company.")

    # 5. What leaving is linked to, in the training months
    with duckdb.connect("data/telecom.duckdb", read_only=True) as con:
        rates = con.sql("""
            with s as (select * from fct_churn_snapshot where snapshot_month between '2025-03-01' and '2025-06-01')
            select 1 as g, contract_type as label, 100 * avg(left_next_3m) as rate from s group by 2
            union all select 2, case complaints_3m when 0 then 'No complaints' when 1 then '1 complaint' else '2 or more' end, 100 * avg(left_next_3m) from s group by 2
            union all select 3, case when tenure_months < 6 then 'Under 6 months' when tenure_months <= 36 then '6 to 36 months' else 'Over 36 months' end, 100 * avg(left_next_3m) from s group by 2
        """).df()
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.6), sharex=True)
    for ax, g, title in zip(axes, (1, 2, 3), ("Contract", "Complaints, last 3 months", "Time as a customer")):
        part = rates[rates.g == g].sort_values("rate", ascending=False)
        hbars(ax, part.label, part.rate, [f"{v:.1f}%" for v in part.rate], BLUE)
        ax.set_title(title, fontsize=11, pad=6)
        ax.set_xlim(0, rates.rate.max() * 1.45)
    fig.suptitle("Leaving is linked to monthly contracts, complaints and being new", x=0.01, ha="left", fontweight="bold", fontsize=14)
    save(fig, "who_leaves", "% who left in the next three months, March to June snapshots. Simulated data, fictional company.")

    # 6. Calibration
    cal = pd.read_csv("outputs/calibration.csv")
    fig, ax = plt.subplots(figsize=(7.5, 5))
    ax.plot([0, 16], [0, 16], color=GREY, lw=1.5, ls="--")
    ax.text(14.6, 15.4, "perfect", color=MUTED, fontsize=10, ha="right")
    ax.plot(100 * cal.predicted, 100 * cal.actual, "o", ms=10, color=BLUE, mec="white", mew=1.5)
    for i in (0, 9):
        ax.annotate(f"{100 * cal.predicted[i]:.1f}% predicted,\n{100 * cal.actual[i]:.1f}% left", (100 * cal.predicted[i], 100 * cal.actual[i]),
                    textcoords="offset points", xytext=(0, 12 if i == 0 else -36), ha="center", fontsize=9.5)
    ax.set(xlim=(0, 17), ylim=(0, 17), xlabel="Predicted risk, % (ten equal groups of customers)", ylabel="Really left Oct-Dec, %")
    ax.set_title("Predicted risk is roughly right, but too high at the top")
    save(fig, "calibration")

    # 7. Precision among the customers the budget reaches
    p = m["precision_at_budget"]
    values = [100 * p[k] for k in ("model", "baseline", "random")]
    fig, ax = plt.subplots(figsize=(9, 3.4))
    hbars(ax, ["Churn model", "Simple rule\n(contract + time)", "Random"], values, [f"{v:.1f}%" for v in values], [BLUE, GREY, GREY])
    ax.set_xlim(0, 15)
    ax.set_title("The model beats random, but only matches a simple rule")
    save(fig, "precision_at_budget", f"% of the {m['budget_customers']} customers reached who really left Oct-Dec. Simulated data, fictional company.")

    # 8. Cleaning: raw rows against clean rows, and the dates repaired
    dq = pd.read_csv(PBI / "mart_data_quality.csv").set_index("issue").rows_affected
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.axis("off")
    table = [(k, f"{v:,}", "0") for k, v in dq.sort_values(ascending=False).items()]
    table = [(a, b, "Filled, flagged" if a == "Missing bills" else "Repaired, flagged" if a in ("Cancelled before joining", "Joined in the future") else c) for a, b, c in table]
    t = ax.table(table, colLabels=["Problem", "Before (raw)", "After (clean)"], loc="center", cellLoc="left", colWidths=[0.5, 0.2, 0.26])
    t.auto_set_font_size(False), t.set_fontsize(11), t.scale(1, 1.75)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#d0d0d0")
        cell.set_facecolor("#cce3fd" if r == 0 else "#fdeaea" if c == 1 else "#e9f6ea" if c == 2 else "white")
        if r == 0:
            cell.set_text_props(fontweight="bold")
    ax.set_title(f"Cleaning handled {dq.sum():,} problem records before any analysis")
    save(fig, "before_after")

    # 9. One-page recap
    best = m["strategies_at_assumed_success"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.6))
    ax = axes[0, 0]
    first, last = rev.closing_mrr_aed.iloc[[0, -1]] / 1000
    hbars(ax, ["31 Jan", "31 Dec"], [first, last], [f"AED {first:,.0f}k", f"AED {last:,.0f}k"], [GREY, BLUE])
    ax.set_xlim(0, last * 1.3)
    ax.set_title("1. Monthly revenue barely grew", fontsize=12)
    ax = axes[0, 1]
    hbars(ax, ["Model", "Simple rule", "Random"], values, [f"{v:.1f}%" for v in values], [BLUE, GREY, GREY])
    ax.set_xlim(0, 15)
    ax.set_title("2. Leavers among the 333 we can reach", fontsize=12)
    ax = axes[1, 0]
    loss = [-best[n]["backtest_net_aed"] for n in order[1:]]
    hbars(ax, ["By value", "By risk", "Random"], loss, [f"AED {v:,.0f}" for v in loss], [BLUE, GREY, GREY])
    ax.set_xlim(0, max(loss) * 1.3)
    ax.set_title("3. Loss if we spend the full budget (20% success)", fontsize=12)
    break_even(m, axes[1, 1])
    axes[1, 1].set_title("4. Leavers the offer must keep to break even", fontsize=12)
    fig.suptitle("Decision: test the offer before spending the AED 20,000", x=0.01, ha="left", fontweight="bold", fontsize=17)
    save(fig, "recap")


if __name__ == "__main__":
    main()
