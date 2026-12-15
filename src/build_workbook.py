"""Budget what-if in Excel. All results are live formulas: change a yellow cell and everything updates."""

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName

import policy

BOLD, HEAD = Font(bold=True), PatternFill("solid", fgColor="CCE3FD")
INPUT = PatternFill("solid", fgColor="FFF2CC")
AED, PCT = '#,##0;[Red]-#,##0', "0%"


def header(ws, row, values):
    for col, value in enumerate(values, 1):
        cell = ws.cell(row, col, value)
        cell.font, cell.fill, cell.alignment = BOLD, HEAD, Alignment(wrap_text=True, vertical="top")


def main():
    data = pd.read_csv("powerbi/data/retention_targets.csv")  # already sorted by value_rank
    last = len(data) + 1
    wb = Workbook()
    ws, cust = wb.active, wb.create_sheet("Customers")
    ws.title = "What-if"

    # Customers: one row each. The value order is risk x fee, so it does not change with the inputs.
    header(cust, 1, ["Customer", "Plan", "Monthly fee (AED)", "Risk of leaving in 3 months", "Value rank", "Risk rank",
                     "Really left Oct-Dec", "Value if saved (AED)", "Risk x value (AED)", "Expected net value (AED)",
                     "Contact? (value, stop at break-even)"])
    for i, row in enumerate(data.itertuples(), 2):
        cust.append([row.customer_id, row.plan_name, row.mrr_aed, row.risk, row.value_rank, row.risk_rank, row.left_oct_dec,
                     f"=C{i}*Margin*MonthsKept", f"=D{i}*H{i}", f"=I{i}*SuccessRate-OfferCost",
                     f'=IF(AND(J{i}>0,E{i}<=Reach),"Yes","No")'])
        cust.cell(i, 4).number_format = "0.0%"
        for col in (8, 9, 10):
            cust.cell(i, col).number_format = AED
    cust.freeze_panes, cust.auto_filter.ref = "B2", f"A1:K{last}"
    for col in "ABCDEFGHIJK":
        cust.column_dimensions[col].width = 16

    def rng(col):
        return f"Customers!${col}$2:${col}${last}"

    ws["A1"], ws["A1"].font = "Retention budget what-if", Font(bold=True, size=14)
    ws["A2"] = "Simulated data for a fictional company. Decision date 30 Sep 2025. Change the yellow cells."
    header(ws, 4, ["Input", "Value", "Meaning"])
    inputs = [
        ("Budget (AED)", policy.BUDGET_AED, AED, "Budget", "Most we may spend"),
        ("Offer cost per customer (AED)", policy.OFFER_COST_AED, AED, "OfferCost", "Bill credit plus call, paid for everyone contacted"),
        ("Offer success rate", policy.SUCCESS_RATE, PCT, "SuccessRate", "Of those who would leave, the share the offer keeps. ASSUMED"),
        ("Margin on monthly fee", policy.MARGIN, PCT, "Margin", "Share of the fee left after the cost of service. ASSUMED"),
        ("Months a saved customer stays", policy.MONTHS_KEPT, "0", "MonthsKept", "ASSUMED"),
    ]
    for r, (label, value, fmt, name, note) in enumerate(inputs, 5):
        ws.cell(r, 1, label), ws.cell(r, 3, note)
        cell = ws.cell(r, 2, value)
        cell.fill, cell.number_format = INPUT, fmt
        wb.defined_names[name] = DefinedName(name, attr_text=f"'What-if'!$B${r}")
    ws["A10"], ws["B10"], ws["C10"] = "Customers the budget can reach", f"=MIN(INT(Budget/OfferCost),{len(data)})", "Calculated"
    wb.defined_names["Reach"] = DefinedName("Reach", attr_text="'What-if'!$B$10")

    def formulas(strategy, s):
        """Contacted, expected net and back-test net for a strategy at success rate cell s."""
        if strategy == "Random":
            return ("=Reach", f"=Reach*(AVERAGE({rng('I')})*{s}-OfferCost)",
                    f"=Reach*(SUMIFS({rng('H')},{rng('G')},1)/{len(data)}*{s}-OfferCost)")
        n = f'MIN(Reach,COUNTIF({rng("I")},">"&OfferCost/{s}))' if "stop" in strategy else "Reach"
        rank = rng("F") if strategy == "Risk alone" else rng("E")
        return (f"={n}", f'=SUMIFS({rng("I")},{rank},"<="&{n})*{s}-{n}*OfferCost',
                f'=SUMIFS({rng("H")},{rng("G")},1,{rank},"<="&{n})*{s}-{n}*OfferCost')

    strategies = ["Value, stop at break-even", "Value, spend full budget", "Risk alone", "Random"]
    header(ws, 12, ["How customers are chosen", "Customers contacted", "Spend (AED)", "Net value the model expected (AED)",
                    "Net value in the Oct-Dec back-test (AED)"])
    for r, name in enumerate(strategies, 13):
        n, expected, actual = formulas(name, "SuccessRate")
        for col, value in enumerate([name, n, f"=B{r}*OfferCost", expected, actual], 1):
            ws.cell(r, col, value).number_format = AED

    header(ws, 19, ["Back-test net value (AED) by success rate", *strategies])
    for r, rate in enumerate([0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40], 20):
        ws.cell(r, 1, rate).number_format = PCT
        for col, name in enumerate(strategies, 2):
            ws.cell(r, col, formulas(name, f"$A{r}")[2]).number_format = AED
    ws["A28"] = "The back-test assumes the offer keeps the stated share of the customers who really left. It is not a measured effect."

    chart = LineChart()
    chart.title, chart.height, chart.width = "Back-test net value (AED) by offer success rate", 9, 20
    chart.add_data(Reference(ws, min_col=2, max_col=5, min_row=19, max_row=26), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=20, max_row=26))
    chart.x_axis.delete = chart.y_axis.delete = False
    chart.x_axis.tickLblPos, chart.legend.position, chart.title.overlay = "low", "b", False
    chart.legend.overlay = False
    for line in chart.series:
        line.smooth = False
    ws.add_chart(chart, "A30")
    for col, width in dict(A=40, B=20, C=22, D=24, E=26).items():
        ws.column_dimensions[col].width = width
    wb.calculation.fullCalcOnLoad = True
    wb.save("outputs/retention_budget_what_if.xlsx")


if __name__ == "__main__":
    main()
