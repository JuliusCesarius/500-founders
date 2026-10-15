#!/usr/bin/env python3
"""Capacity, automation ranking and the operator log workbook for a
Wizard of Oz or Concierge test.

Usage:
    python concierge_log.py backstage.json [--log-out "Operator log.xlsx"]

backstage.json:
    {"experiment": "Row 7: Weekly readiness email for pilot compliance managers",
     "behavior_metric": "Accounts uploading weekly",
     "operator_hours_per_week": 6,
     "steps": [
       {"step": "Pull last week's uploads", "done_by": "AI + review", "minutes_person": 5,
        "minutes_ai": 2, "rule_based": true, "source": "ESTIMATE"},
       {"step": "Write the readiness score email", "done_by": "AI + review", "minutes_person": 10,
        "minutes_ai": 3, "rule_based": true, "source": "ESTIMATE"},
       {"step": "Call accounts that dropped", "done_by": "person", "minutes_person": 20,
        "rule_based": false, "source": "ESTIMATE"}
     ]}
done_by: "AI", "person" or "AI + review". minutes_person counts a person's
time per customer (for "AI + review", the review time). Times stay ESTIMATE
until the log has real ones.

Prints capacity (customers per week before the operator runs out of time,
with a 20% buffer for quality) and the automation ranking (operator minutes x
rule-based). --log-out writes an .xlsx log the operator fills per customer per
week, with a Summary tab of averages by formula.
"""

import argparse
import json
import math
import sys

LOG_COLUMNS = [
    "Week", "Customer", "Step", "Done by", "Operator minutes", "AI minutes",
    "Errors caught in review", "Turnaround (hours)", "Promised turnaround (hours)",
    "Behavior metric value", "Customer reaction / asked to pay?", "Notes",
]
BUFFER = 0.8  # use 80% of operator time; quality drops when the queue is full


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("backstage")
    ap.add_argument("--log-out")
    args = ap.parse_args()
    cfg = json.load(open(args.backstage))
    steps = cfg.get("steps", [])
    per_customer = sum(float(s.get("minutes_person") or 0) for s in steps)
    ai = sum(float(s.get("minutes_ai") or 0) for s in steps)
    est = any(str(s.get("source", "ESTIMATE")).upper() == "ESTIMATE" for s in steps)
    hours = cfg.get("operator_hours_per_week")

    print("## Capacity%s" % (" (ESTIMATE until logged)" if est else ""))
    print("- Person minutes per customer per cycle: %g; AI minutes: %g." % (per_customer, ai))
    if hours and per_customer:
        cap = int(math.floor(hours * 60 * BUFFER / per_customer))
        print("- With %g operator hours/week at 80%% load: %d customers per week." % (hours, cap))
    else:
        print("- Customers per week: TBD (operator hours per week or step minutes missing).")

    print("\n## Automate first (operator minutes, rule-based steps first)")
    ranked = sorted(steps, key=lambda s: (not s.get("rule_based"), -float(s.get("minutes_person") or 0)))
    for i, s in enumerate(ranked, 1):
        print("%d. %s: %g person-min/customer, %s, done by %s." % (
            i, s["step"], float(s.get("minutes_person") or 0),
            "rule-based" if s.get("rule_based") else "judgment-heavy (keep human for now)", s.get("done_by")))

    if args.log_out:
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill
            from openpyxl.worksheet.datavalidation import DataValidation
        except ImportError:
            sys.exit("openpyxl is required for --log-out: pip install openpyxl")
        wb = Workbook()
        ws = wb.active
        ws.title = "Log"
        ws.append(LOG_COLUMNS)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F3864")
        yellow = PatternFill("solid", fgColor="FFF9C4")
        for r in range(2, 202):
            for c in range(1, len(LOG_COLUMNS) + 1):
                ws.cell(row=r, column=c).fill = yellow
        dv = DataValidation(type="list", formula1='"AI,person,AI + review"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add("D2:D201")
        for i, w in enumerate([8, 22, 30, 13, 10, 10, 10, 12, 12, 14, 30, 30]):
            ws.column_dimensions[chr(65 + i)].width = w
        ws.freeze_panes = "A2"
        sm = wb.create_sheet("Summary")
        sm.append(["Experiment", cfg.get("experiment", "TBD")])
        sm.append(["Behavior metric", cfg.get("behavior_metric", "TBD")])
        rows = [
            ("Customers logged", '=SUMPRODUCT((Log!B2:B201<>"")/COUNTIF(Log!B2:B201,Log!B2:B201&""))'),
            ("Avg operator minutes per log row", '=IFERROR(AVERAGE(Log!E2:E201),"")'),
            ("Avg AI minutes per log row", '=IFERROR(AVERAGE(Log!F2:F201),"")'),
            ("Errors caught in review (total)", "=SUM(Log!G2:G201)"),
            ("Avg turnaround (hours)", '=IFERROR(AVERAGE(Log!H2:H201),"")'),
            ("Rows over promised turnaround", '=SUMPRODUCT((Log!H2:H201<>"")*(Log!I2:I201<>"")*(Log!H2:H201>Log!I2:I201))'),
        ]
        for label, f in rows:
            sm.append([label, f])
        for r in range(1, sm.max_row + 1):
            sm.cell(row=r, column=1).font = Font(bold=True)
        sm.column_dimensions["A"].width = 36
        sm.column_dimensions["B"].width = 50
        wb.save(args.log_out)
        print("\nWrote %s" % args.log_out)


if __name__ == "__main__":
    main()
