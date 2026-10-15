#!/usr/bin/env python3
"""Collect every fact the weekly growth review needs from a Growth Room.

Usage:
    python weekly_review.py "<Company>_Growth Room.xlsx" [--week N] [--today YYYY-MM-DD] [--json]

--week defaults to the last full week (current program week - 1).
Prints: freshness gaps with owners, the KR table with on track / at risk /
off track, the bottleneck, experiments (live, ready to decide, problems,
learnings this week), KPI moves, and runway. Nothing is estimated: missing
data is listed. The agent writes the one-page review and the 3 decisions.

KR status: expected = baseline + (target - baseline) x week / 12.
progress = (latest - baseline) / (expected - baseline).
>= 0.9 on track, >= 0.6 at risk, else off track. TBD if any number is missing.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "init-room", "scripts"))

import room_schema as S  # noqa: E402
from read_room import Reader  # noqa: E402
from validate_growth_room import is_num, to_date  # noqa: E402

STOP = {"the", "a", "of", "per", "to", "and", "or", "in", "rate", "number", "week", "weekly", "count", "kr1", "kr2",
        "kr3", "kr4", "kr5", "kr6", "kr7", "kr8", "kr9", "kr10", "kr11", "kr12", "kr13"}


def words(t):
    return {w for w in re.findall(r"[a-z0-9]+", re.sub(r"\(.*?\)", " ", str(t or "").lower())) if w not in STOP and len(w) > 1}


def overlap(a, b):
    wa, wb = words(a), words(b)
    return len(wa & wb) / float(min(len(wa), len(wb))) if wa and wb else 0.0


def value_at(kpi, week):
    """Latest numeric actual at or before `week`, and the one before it."""
    acts = {int(k): v for k, v in (kpi.get("actuals") or {}).items()}
    upto = sorted(p for p in acts if p <= week)
    if not upto:
        return None, None, None
    last = upto[-1]
    prev = acts.get(upto[-2]) if len(upto) > 1 else None
    return acts[last], last, prev


def finance(xlsx):
    from openpyxl import load_workbook
    wb = load_workbook(xlsx, data_only=True)
    if "Financial Control" not in wb.sheetnames:
        return None
    ws = wb["Financial Control"]
    hr = S.FINANCE_HEADER_ROW
    opening, nets, closings = None, {}, {}
    for m in range(12):
        col = 2 + m
        o, ci, co = (ws.cell(row=hr + k, column=col).value for k in (1, 2, 3))
        if opening is None and is_num(o):
            opening = o
        if opening is not None and is_num(ci) and is_num(co):
            net = ci + co
            nets[m], closings[m] = net, opening + net
            opening = closings[m]
    def runway(m):
        months = sorted(k for k in nets if k <= m)[-3:]
        if not months or m not in closings:
            return None
        avg = sum(nets[k] for k in months) / float(len(months))
        return None if avg >= 0 else round(closings[m] / -avg, 1)
    if not closings:
        return None
    last = max(closings)
    prev = max([k for k in closings if k < last], default=None)
    return {"month": S.MONTHS[last], "closing": closings[last], "runway_net_months": runway(last),
            "previous_month": S.MONTHS[prev] if prev is not None else None,
            "previous_runway": runway(prev) if prev is not None else None}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx")
    ap.add_argument("--week", type=int)
    ap.add_argument("--today")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    today = to_date(args.today) if args.today else dt.date.today()
    room = Reader(args.xlsx, today).run()
    if room["structure_problems"]:
        print("Structure problems: run growth:init-room Mode B first.")
        for p in room["structure_problems"]:
            print("- %s %s: %s" % (p["tab"], p["cell"], p["problem"]))
        sys.exit(1)
    current = room["bottlenecks"]["current_week"]
    week = args.week or ((current - 1) if current else None)
    if not week or week < 1:
        sys.exit("No full program week yet (current week: %s)." % current)

    out = {"week": week, "current_week": current, "missing": [], "krs": [], "bottleneck": {}, "experiments": {}, "kpi_moves": [], "runway": None}
    kpis = room["kpis"]

    # Freshness.
    for k in kpis:
        v = (k.get("actuals") or {}).get(str(week))
        if v is None:
            out["missing"].append("KPIs row %d (%s): no actual for week %d (owner TBD)." % (k["_row"], k["name"], week))
    b_rows = {str(b.get("Week")).lower(): b for b in room["bottlenecks"]["rows"]}
    if "week %s" % current not in b_rows:
        out["missing"].append("Bottlenecks week %s is empty." % current)
    exps = room["experiments"]
    for e in exps:
        if e.get("Status") == "Live":
            ci = to_date(e.get("Last Check-in"))
            if ci is None or (today - ci).days > 7:
                out["missing"].append("Experiments row %s (%s): Live, last check-in %s (owner %s)." % (
                    e["_row"], e.get("Experiment Name"), ci or "never", e.get("Owner") or "TBD"))
    fin = finance(args.xlsx)
    last_closed = dt.date(today.year, today.month, 1) - dt.timedelta(days=1)
    if fin is None or fin["month"] != S.MONTHS[last_closed.month - 1]:
        out["missing"].append("Financial Control: last closed month (%s) has no actuals." % S.MONTHS[last_closed.month - 1])

    # KRs.
    gaps = []
    for kr in room["krs"]:
        base, target = kr.get("Baseline (W0)"), kr.get("Target Outcome (W12)")
        match = max(kpis, key=lambda k: overlap(k["name"], "%s %s" % (kr.get("Metric & Unit"), kr.get("Key Result (KR1, KR2...)"))), default=None)
        if match and overlap(match["name"], "%s %s" % (kr.get("Metric & Unit"), kr.get("Key Result (KR1, KR2...)"))) < 0.5:
            match = None
        latest, at, prev = value_at(match, week) if match else (None, None, None)
        status, progress = "TBD", None
        if is_num(base) and is_num(target) and is_num(latest) and target != base:
            expected = base + (target - base) * min(week, 12) / 12.0
            progress = (latest - base) / (expected - base) if expected != base else None
            if progress is not None:
                status = "On track" if progress >= 0.9 else ("At risk" if progress >= 0.6 else "Off track")
            gaps.append(((target - latest) / float(target - base), kr.get("kr_id")))
        trend = "TBD" if not (is_num(latest) and is_num(prev)) else ("up" if latest > prev else ("down" if latest < prev else "flat"))
        out["krs"].append({
            "kr": kr.get("kr_id") or kr.get("Key Result (KR1, KR2...)"), "owner": kr.get("Owner"),
            "baseline": base, "target": target, "latest": latest, "latest_week": at,
            "source": "KPIs row %d" % match["_row"] if match else "no KPIs row matches this KR (owner %s)" % (kr.get("Owner") or "TBD"),
            "trend": trend, "status": status,
        })
        if match is None:
            out["missing"].append("%s: no KPIs row tracks it, so its latest value is TBD (owner %s)." % (kr.get("kr_id"), kr.get("Owner") or "TBD"))
    out["biggest_gap"] = max(gaps)[1] if gaps else "TBD"

    # Bottleneck.
    now = b_rows.get("week %s" % current)
    last = b_rows.get("week %s" % (current - 1)) if current and current > 1 else None
    out["bottleneck"] = {
        "this_week": now.get("Biggest Bottleneck") if now else None,
        "action": now.get("Action (owner: action)") if now else None,
        "last_week": last.get("Biggest Bottleneck") if last else None,
        "last_week_solved": last.get("Solved?") if last else None,
        "live_experiments_to_check_against_it": [
            "row %s %s (target %s)" % (e["_row"], e.get("Experiment Name"), e.get("Target Metric")) for e in exps if e.get("Status") == "Live"],
    }

    # Experiments.
    live, ready, problems, learnings = [], [], [], []
    week_start = None
    if room["settings"]["start_date"]:
        start = to_date(room["settings"]["start_date"])
        week_start = start + dt.timedelta(days=7 * (week - 1))
    for e in exps:
        st, name, row = e.get("Status"), e.get("Experiment Name"), e["_row"]
        ro = S.readout_date(e.get("Notes / Learnings / Decision"))
        if st == "Live":
            live.append("row %s %s (owner %s, read-out %s)" % (row, name, e.get("Owner") or "TBD",
                        "in %d days" % (ro - today).days if ro else "date not set"))
        if st in ("Live", "Analyzing") and ro and ro <= today:
            ready.append("row %s %s: read-out date %s passed." % (row, name, ro))
        elif e.get("Result") and st != "Done":
            ready.append("row %s %s: Result is %s but Status is %s." % (row, name, e.get("Result"), st))
        if st not in ("Done", "Stopped") and name and not e.get("Owner"):
            problems.append("row %s %s: no owner." % (row, name))
        if st in ("Planning", "Live") and not re.search(r"\d", str(e.get("Hypothesis") or "")):
            problems.append("row %s %s: hypothesis has no number." % (row, name))
        due = to_date(e.get("Date Needed By"))
        if e.get("Product Work Required?") == "Yes" and due and due < today and e.get("Product Status") != "Shipped":
            problems.append("row %s %s: waiting on engineering past %s (Product Status %s)." % (row, name, due, e.get("Product Status") or "blank"))
        ci = to_date(e.get("Last Check-in"))
        if st == "Done" and ci and week_start and week_start <= ci < week_start + dt.timedelta(days=7) and e.get("Notes / Learnings / Decision"):
            learnings.append("row %s %s: %s" % (row, name, str(e["Notes / Learnings / Decision"])[:160]))
    lives = [e for e in exps if e.get("Status") == "Live"]
    for i, a in enumerate(lives):
        for b in lives[i + 1:]:
            if overlap(a.get("Target Metric"), b.get("Target Metric")) >= 0.5:
                problems.append("rows %s and %s are both Live on \"%s\"." % (a["_row"], b["_row"], a.get("Target Metric")))
    out["experiments"] = {"live": live, "ready_to_decide": ready, "problems": problems, "learnings_this_week": learnings}

    # KPI moves.
    for k in kpis:
        acts = k.get("actuals") or {}
        v, p = acts.get(str(week)), acts.get(str(week - 1))
        if k["section"] in ("top", "why") and is_num(v) and is_num(p) and p:
            out["kpi_moves"].append({"metric": k["name"], "row": k["_row"], "prev": p, "now": v, "change": (v - p) / float(p)})
        if k["section"] == "action" and is_num(v):
            prior = [acts[str(w)] for w in range(week - 4, week) if str(w) in acts]
            if len(prior) >= 2 and v < 0.8 * (sum(prior) / len(prior)):
                out["kpi_moves"].append({"metric": k["name"], "row": k["_row"], "now": v,
                                         "usual": round(sum(prior) / len(prior), 1), "below_usual": True})
    out["kpi_moves"].sort(key=lambda m: -abs(m.get("change", 0)))
    out["runway"] = fin

    if args.json:
        print(json.dumps(out, indent=2, default=str))
        return
    md = ["# Facts for the week %d review (program week %s now)" % (week, current), "", "## KR table",
          "| KR | Baseline | Target | Latest | Trend | Status | Source |", "|---|---|---|---|---|---|---|"]
    for k in out["krs"]:
        md.append("| %s | %s | %s | %s | %s | %s | %s |" % (k["kr"], k["baseline"], k["target"],
                  "TBD" if k["latest"] is None else "%s (wk %s)" % (k["latest"], k["latest_week"]), k["trend"], k["status"], k["source"]))
    md.append("\nBiggest gap: %s" % out["biggest_gap"])
    b = out["bottleneck"]
    md += ["", "## Bottleneck", "- This week: %s" % (b["this_week"] or "EMPTY"), "- Action: %s" % (b["action"] or "-"),
           "- Last week: %s; Solved? %s" % (b["last_week"] or "-", b["last_week_solved"] or "-"),
           "- Live experiments to judge against it: %s" % ("; ".join(b["live_experiments_to_check_against_it"]) or "none")]
    ex = out["experiments"]
    for title, key in (("Live", "live"), ("Ready to decide", "ready_to_decide"), ("Problems", "problems"), ("Learnings logged this week", "learnings_this_week")):
        md += ["", "## %s" % title] + (["- " + x for x in ex[key]] or ["- none"])
    md += ["", "## KPI moves"]
    for m in out["kpi_moves"][:6]:
        if m.get("below_usual"):
            md.append("- %s (row %s): %s vs usual %s (below 80%%)" % (m["metric"], m["row"], m["now"], m["usual"]))
        else:
            md.append("- %s (row %s): %s -> %s (%+.0f%%)" % (m["metric"], m["row"], m["prev"], m["now"], m["change"] * 100))
    if not out["kpi_moves"]:
        md.append("- none computable")
    md += ["", "## Runway"]
    if fin:
        md.append("- %s closing %s; runway (net burn) %s months; previous month %s: %s months." % (
            fin["month"], fin["closing"], fin["runway_net_months"] or "n/a (not burning)", fin["previous_month"] or "-",
            fin["previous_runway"] or "-"))
    else:
        md.append("- No Financial Control data.")
    md += ["", "## Missing data and owners"] + (["- " + x for x in out["missing"]] or ["- none"])
    print("\n".join(md))


if __name__ == "__main__":
    main()
