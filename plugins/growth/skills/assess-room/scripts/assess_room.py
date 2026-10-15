#!/usr/bin/env python3
"""Strategic assessment of a Growth Room: maturity per area, where the founder
is in the weekly loop, and the next skill to run.

Usage:
    python assess_room.py "<Company>_Growth Room.xlsx" [--today YYYY-MM-DD] [--json]

Builds on the init-room validator (structure and completeness) and adds:
- maturity per area: Missing, Draft, Working or Compounding, each with the
  evidence that set it and what moves it up one level
- the loop position: which step of the weekly loop is due
- a ranked list of next skills, each with the reason taken from the sheet
Every rule is mechanical and listed in references/maturity.md; the agent
adds judgment only where the output says "judgment".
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

LEVELS = ["Missing", "Draft", "Working", "Compounding"]


def filled(v):
    return v not in (None, "") and str(v).strip().upper() != S.TBD


def area(name, level, evidence, next_step):
    return {"area": name, "level": level, "score": LEVELS.index(level), "evidence": evidence, "to_level_up": next_step}


def assess(room, xlsx, today):
    week = room["bottlenecks"]["current_week"]
    last = (week - 1) if week else None
    cs = room["core_strategy"]
    krs = room["krs"]
    kpis = room["kpis"]
    exps = room["experiments"]
    impacts = room["impact_map"]["rows"]
    fb = room.get("feedback_log", {}).get("rows", [])
    tp = room.get("tracking_plan", {}).get("rows", [])
    b_rows = room["bottlenecks"]["rows"]
    areas = []

    # Strategy
    pos = cs.get("positioning", {})
    icps = cs.get("icps", [])
    val = [v for v in cs.get("icp_validation", []) if filled(v.get("Customer / Partner"))]
    matches = [v for v in val if str(v.get("Matches ICP?") or "").startswith("YES")]
    stages = cs.get("funnel", {}).get("stages", [])
    targets = [s for s in stages if is_num(s.get("target"))]
    if not filled(pos.get("one_liner")) or not icps or not filled(icps[0].get("icp")):
        areas.append(area("Strategy", "Missing", "No one-liner or no ICP A.", "Fill positioning and ICP A (init-room)."))
    elif not val:
        areas.append(area("Strategy", "Draft", "ICP is a hypothesis; no real customer or pilot in the validation table.",
                          "Add real customers or pilots to the ICP Validation Table."))
    elif len(matches) < 3 or not targets:
        areas.append(area("Strategy", "Working", "%d validation rows, %d matching an ICP; %d funnel stages with targets." % (
            len(val), len(matches), len(targets)), "Reach 3 ICP-matching customers and set funnel Target %."))
    else:
        areas.append(area("Strategy", "Compounding", "%d ICP-matching customers and a funnel with targets." % len(matches), "Keep validating new segments."))

    # Goals
    if not krs:
        areas.append(area("Goals", "Missing", "No KRs in Founder Console.", "Write 3-6 outcome KRs (init-room)."))
    else:
        bad = [k for k in krs if not is_num(k.get("Target Outcome (W12)")) or not filled(k.get("Owner"))]
        tbd = [k for k in krs if k.get("baseline_status") != "number"]
        if bad:
            areas.append(area("Goals", "Draft", "%d of %d KRs lack a numeric target or owner." % (len(bad), len(krs)),
                              "Give every KR a number and an owner."))
        elif tbd:
            areas.append(area("Goals", "Working", "All KRs have targets and owners; %d baselines are TBD." % len(tbd),
                              "Set the W0 baselines."))
        else:
            areas.append(area("Goals", "Compounding", "Every KR has baseline, target and owner.", "Run the W6 mid-program review on time."))

    # Measurement
    top = [k for k in kpis if k["section"] == "top"]
    why = [k for k in kpis if k["section"] == "why"]
    def has(k, p):
        return str(p) in (k.get("actuals") or {})
    if not kpis:
        areas.append(area("Measurement", "Missing", "No metrics on the KPIs tab.", "Pick top, why and action metrics (init-room, plan-tracking)."))
    elif not last or not any(has(k, last) for k in top):
        areas.append(area("Measurement", "Draft", "Metrics defined but no top-level actual for last week.",
                          "Log last week's actuals; define events for untracked metrics (plan-tracking)."))
    else:
        streak = all(all(has(k, p) for k in top + why) for p in range(max(1, last - 3), last + 1))
        if streak and last >= 4 and tp:
            areas.append(area("Measurement", "Compounding", "Top and why metrics logged 4 weeks in a row; tracking plan exists.", "Keep the weekly count checks."))
        else:
            areas.append(area("Measurement", "Working", "Top-level actuals logged for last week.",
                              "Log top and why metrics 4 weeks in a row and write the tracking plan."))

    # Focus
    def wk(b):
        m = re.search(r"\d+", str(b.get("Week")))
        return int(m.group()) if m else None
    logged = [b for b in b_rows if filled(b.get("Biggest Bottleneck"))]
    now = [b for b in logged if wk(b) == week]
    assessed = [b for b in logged if wk(b) and week and wk(b) < week and b.get("Solved?") not in (None, "", "Not assessed")]
    if not logged:
        areas.append(area("Focus", "Missing", "No bottleneck logged in any week.", "Find this week's bottleneck (find-bottleneck)."))
    elif not now or ":" not in str(now[0].get("Action (owner: action)") or ""):
        areas.append(area("Focus", "Draft", "No bottleneck with an owned action for this week (week %s)." % week,
                          "Log this week's bottleneck with \"owner: action\"."))
    elif len(assessed) < 2:
        areas.append(area("Focus", "Working", "This week's bottleneck has an owner; %d past weeks assessed." % len(assessed),
                          "Mark Solved? on past weeks so repeats are visible."))
    else:
        areas.append(area("Focus", "Compounding", "Weekly bottlenecks with owners and %d assessed outcomes." % len(assessed), "Keep one bottleneck per week."))

    # Experiments
    named = [e for e in exps if filled(e.get("Experiment Name"))]
    done = [e for e in named if e.get("Status") == "Done" and e.get("Result")]
    live = [e for e in named if e.get("Status") == "Live"]
    if not named:
        areas.append(area("Experiments", "Missing", "No experiments.", "Generate ideas for the bottleneck (generate-ideas)."))
    elif not live and not done:
        areas.append(area("Experiments", "Draft", "%d experiments, none Live or Done." % len(named), "Shape, score and launch the top one."))
    elif len(done) < 2:
        areas.append(area("Experiments", "Working", "%d Live, %d Done with a Result." % (len(live), len(done)), "Read out and log at least 2 results."))
    else:
        areas.append(area("Experiments", "Compounding", "%d experiments closed with a Result." % len(done), "Reuse learnings before new ideas."))

    # Learning loop
    active = [i for i in impacts if i.get("Status") == "Active"]
    linked_exps = [e for e in named if filled(e.get("Impact ID"))]
    linked_fb = [f for f in fb if filled(f.get("Impact ID")) and str(f.get("Impact ID")).lower() != "none"]
    if not impacts:
        areas.append(area("Learning loop", "Missing", "Impact Map is empty.", "Map the KR with the biggest gap (map-impact)."))
    elif not active or not linked_exps:
        areas.append(area("Learning loop", "Draft", "%d impacts, %d Active, %d experiments linked to an Impact ID." % (
            len(impacts), len(active), len(linked_exps)), "Set baselines (Active) and link experiments to impacts."))
    elif not linked_fb:
        areas.append(area("Learning loop", "Working", "Experiments linked to Active impacts; no tagged feedback yet.",
                          "Tag customer feedback against Impact IDs (tag-feedback)."))
    else:
        areas.append(area("Learning loop", "Compounding", "Impacts, experiments and feedback are linked.", "Retire disproved behaviors."))

    # Cash
    from openpyxl import load_workbook
    ws = load_workbook(xlsx, data_only=True)["Financial Control"]
    hr = S.FINANCE_HEADER_ROW
    months = [m for m in range(12) if is_num(ws.cell(row=hr + 2, column=2 + m).value) and is_num(ws.cell(row=hr + 3, column=2 + m).value)]
    last_closed = (dt.date(today.year, today.month, 1) - dt.timedelta(days=1)).month - 1
    if not months:
        areas.append(area("Cash", "Missing", "No monthly cash data.", "Add cash in and out per month (init-room)."))
    elif last_closed not in months:
        areas.append(area("Cash", "Draft", "Cash data stops before the last closed month (%s)." % S.MONTHS[last_closed], "Close the last month."))
    else:
        areas.append(area("Cash", "Working", "Cash is current through %s." % S.MONTHS[last_closed], "Keep closing each month within a week."))

    # Next skills, in gate order.
    nxt = []
    def add(skill, why, prio):
        nxt.append({"skill": "growth:" + skill, "why": why, "priority": prio})
    lvl = {a["area"]: a["level"] for a in areas}
    if lvl["Strategy"] == "Missing" or lvl["Goals"] in ("Missing", "Draft"):
        add("init-room", "Strategy or goals are incomplete: " + next(a["evidence"] for a in areas if a["area"] in ("Strategy", "Goals") and a["level"] in ("Missing", "Draft")), 1)
    if krs and not impacts:
        add("map-impact", "No Impact Map yet; start with the KR with the biggest gap.", 2)
    if lvl["Measurement"] in ("Missing", "Draft") or any(str(i.get("Metric") or "").upper() == S.NOT_TRACKED for i in impacts):
        add("plan-tracking", "Metrics without recent actuals or behaviors marked NOT TRACKED.", 3)
    if lvl["Focus"] in ("Missing", "Draft"):
        add("find-bottleneck", "No owned bottleneck for this week.", 4)
    planning = [e for e in named if e.get("Status") == "Planning"]
    if lvl["Focus"] not in ("Missing",) and not planning and not live:
        add("generate-ideas", "There is a bottleneck but no experiment in Planning or Live.", 5)
    no_num = [e for e in planning if not re.search(r"\d", str(e.get("Hypothesis") or ""))]
    if no_num:
        add("shape-hypothesis", "%d Planning experiments have no testable hypothesis (e.g. row %s)." % (len(no_num), no_num[0]["_row"]), 6)
    unscored = [e for e in planning if not (is_num(e.get("Impact")) and is_num(e.get("Confidence")) and is_num(e.get("Ease")))]
    if unscored and len(no_num) < len(planning):
        add("score-experiments", "%d Planning experiments are not scored." % len(unscored), 7)
    due = [e for e in live if S.readout_date(e.get("Notes / Learnings / Decision")) and S.readout_date(e.get("Notes / Learnings / Decision")) <= today]
    if due:
        add("read-results", "%d Live experiments passed their read-out date (e.g. row %s)." % (len(due), due[0]["_row"]), 2)
    stale = [e for e in live if not to_date(e.get("Last Check-in")) or (today - to_date(e.get("Last Check-in"))).days > 7]
    if stale:
        add("prep-weekly-review", "%d Live experiments have no check-in in the last 7 days." % len(stale), 8)
    elif week and week > 1:
        add("prep-weekly-review", "Weekly cadence: review week %d before planning the next one." % (week - 1), 8)
    recent_fb = [f for f in fb if to_date(f.get("Date")) and (today - to_date(f.get("Date"))).days <= 30]
    if lvl["Learning loop"] in ("Working",) or (named and not recent_fb):
        add("tag-feedback", "No feedback tagged in the last 30 days.", 9)
    nxt.sort(key=lambda x: x["priority"])
    seen, ranked = set(), []
    for n in nxt:
        if n["skill"] not in seen:
            seen.add(n["skill"])
            ranked.append(n)

    loop = ["prep-weekly-review", "find-bottleneck", "generate-ideas", "shape-hypothesis", "score-experiments", "build-asset or design-concierge", "read-results"]
    phase = {"init-room": "Setup", "map-impact": "Foundations", "plan-tracking": "Foundations",
             "tag-feedback": "Feeders", "productize-delivery": "Feeders"}
    if not ranked:
        position = "Weekly loop: on track"
    else:
        first = ranked[0]["skill"].split(":")[1]
        position = "%s: %s" % (phase.get(first, "Weekly loop"), first)
    return {"program_week": week, "areas": areas, "loop_position": position, "loop": loop, "next_skills": ranked[:5],
            "overall": round(sum(a["score"] for a in areas) / (3.0 * len(areas)) * 100)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx")
    ap.add_argument("--today")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    today = to_date(args.today) if args.today else dt.date.today()
    room = Reader(args.xlsx, today).run()
    if room["structure_problems"]:
        out = {"structure_problems": room["structure_problems"], "next_skills": [
            {"skill": "growth:init-room", "why": "The sheet does not match the Growth Room schema: Mode A to build it, Mode B to fix it.", "priority": 0}]}
        print(json.dumps(out, indent=2, default=str) if args.json else
              "Structure problems: the sheet does not match the schema. Next: growth:init-room (Mode A to build it, Mode B to fix it).\n" +
              "\n".join("- %s %s: %s" % (p["tab"], p["cell"], p["problem"]) for p in room["structure_problems"]))
        return
    res = assess(room, args.xlsx, today)
    if args.json:
        print(json.dumps(res, indent=2, default=str))
        return
    md = ["# Growth Room assessment (program week %s), maturity %d%%" % (res["program_week"], res["overall"]), "",
          "| Area | Level | Evidence | To level up |", "|---|---|---|---|"]
    md += ["| %s | %s | %s | %s |" % (a["area"], a["level"], a["evidence"], a["to_level_up"]) for a in res["areas"]]
    md += ["", "Loop position: %s" % res["loop_position"], "", "## Next skills"]
    md += ["%d. %s: %s" % (i + 1, n["skill"], n["why"]) for i, n in enumerate(res["next_skills"])] or ["None: the room is current."]
    print("\n".join(md))


if __name__ == "__main__":
    main()
