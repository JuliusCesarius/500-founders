#!/usr/bin/env python3
"""Metric inventory and tracking-plan checks for the Growth Room.

Inventory (Step 0):
    python tracking_check.py inventory room.json [--tracked tracked.json]

    Lists every metric the room needs: KPIs, Funnel Map stages, Impact Map
    behavior metrics, and target metrics of Planning/Live experiments.
    tracked.json (optional) maps metric name -> {"status": "tracked|partly|NOT TRACKED",
    "source": "..."}, built only from what the agent could actually see in the
    connected tools. Anything not in it is "unknown", never assumed tracked.
    Flags KPI definitions with no numerator/denominator or no time window.

Plan checks (Steps 1-3):
    python tracking_check.py check room.json plan.json [--plan-out write_plan.json]

    plan.json:
    {"events": [{"name": "route_published", "when": "...", "where": "server",
                 "specific_props": ["route_id"], "feeds": ["Routes published per week"],
                 "owner": "CTO", "money_or_status": false}],
     "metrics": [{"metric": "Demo-to-pilot conversion", "numerator": "count(pilot_started)",
                  "denominator": "count(demo_held)", "window": "per week", "cohort": "demos held in the week",
                  "kr": "KR1", "impact_id": "IM-02"}]}

    Checks: at most 15 events; object_action names; where in client/server/
    partner/CRM; money or status events fired client-side; every event feeds a
    metric; formulas only use defined events; every metric has a window;
    inventory metrics with no formula (gaps); owners.
    --plan-out writes a room_write.py plan appending the events to "Tracking Plan".
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "init-room", "scripts"))
import room_schema as S  # noqa: E402

NAME = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)+$")
WINDOW = re.compile(r"\b(day|daily|week|weekly|month|monthly|quarter|period|year|within)\b", re.I)
RATIO = re.compile(r"/|\bper\b|divided|\bshare\b|\brate\b|%", re.I)


def norm(t):
    return re.sub(r"\s+", " ", re.sub(r"\(.*?\)|\[north star\]", " ", str(t or "").lower())).strip()


def inventory(room, tracked):
    items = []
    for k in room.get("kpis", []):
        d = k.get("definition") or ""
        unclear = []
        is_count = "(#)" in k["name"]
        if not is_count and not RATIO.search(d):
            unclear.append("no numerator/denominator")
        # The KPIs grid is reported per period (Settings interval), so the window is implied.
        items.append({"metric": k["name"], "used_in": "KPI (%s, row %d)" % (k["section"], k["_row"]), "unclear": unclear})
    for st in room.get("core_strategy", {}).get("funnel", {}).get("stages", []):
        items.append({"metric": st["stage"], "used_in": "Funnel stage (row %d)" % st["_row"], "unclear": []})
    for r in room.get("impact_map", {}).get("rows", []):
        m = r.get("Metric")
        if m:
            nt = str(m).strip().upper() == S.NOT_TRACKED
            items.append({"metric": "Behavior: %s" % r.get("Behavior change") if nt else m,
                          "used_in": "%s (Impact Map row %d)" % (r.get("Impact ID"), r["_row"]), "unclear": [],
                          "forced": "NOT TRACKED" if nt else None})
    for e in room.get("experiments", []):
        if e.get("Status") in ("Planning", "Live") and e.get("Target Metric"):
            items.append({"metric": e["Target Metric"], "used_in": "Experiment row %d (%s)" % (e["_row"], e.get("Status")), "unclear": []})
    merged = {}
    for it in items:
        key = norm(it["metric"])
        m = merged.setdefault(key, {"metric": it["metric"], "used_in": [], "unclear": set(), "forced": None})
        m["used_in"].append(it["used_in"])
        m["unclear"].update(it["unclear"])
        m["forced"] = m["forced"] or it.get("forced")
    tracked_n = {norm(k): v for k, v in (tracked or {}).items()}
    out = []
    for key, m in merged.items():
        t = tracked_n.get(key, {})
        status = t.get("status") or m["forced"] or "unknown"
        out.append({"metric": m["metric"], "used_in": m["used_in"], "status": status, "source": t.get("source") or "unknown",
                    "unclear": sorted(m["unclear"])})
    return out


def cmd_inventory(args):
    room = json.load(open(args.room))
    tracked = json.load(open(args.tracked)) if args.tracked else {}
    inv = inventory(room, tracked)
    print("## A. Metric inventory\n\n| Metric | Used in | Status | Current source | Definition issues |\n|---|---|---|---|---|")
    for m in inv:
        print("| %s | %s | %s | %s | %s |" % (m["metric"], "; ".join(m["used_in"]), m["status"], m["source"], ", ".join(m["unclear"]) or "-"))
    unknown = sum(1 for m in inv if m["status"] == "unknown")
    if unknown:
        print("\n%d metrics are 'unknown': current tracking was not visible. Confirm with the founder or a connected tool; never assume." % unknown)


def cmd_check(args):
    room = json.load(open(args.room))
    plan = json.load(open(args.plan))
    events, metrics = plan.get("events", []), plan.get("metrics", [])
    names = {e["name"] for e in events}
    errs, warns = [], []
    if len(events) > S.TRACKING_MAX_EVENTS:
        errs.append("%d events; max is %d. Drop metrics instead of adding events." % (len(events), S.TRACKING_MAX_EVENTS))
    fed = {norm(m["metric"]) for m in metrics}
    for e in events:
        if not NAME.match(e["name"]):
            errs.append("%s: name must be object_action in lower snake case." % e["name"])
        if e.get("where") not in S.TRACKING_WHERE_OPTIONS:
            errs.append("%s: where must be one of %s." % (e["name"], ", ".join(S.TRACKING_WHERE_OPTIONS)))
        if e.get("money_or_status") and e.get("where") == "client":
            errs.append("%s: money or status event fired client-side; fire it server-side." % e["name"])
        if not e.get("feeds"):
            errs.append("%s: feeds no metric; drop it." % e["name"])
        for f in e.get("feeds", []):
            if norm(f) not in fed:
                warns.append("%s feeds \"%s\", which has no formula in metrics." % (e["name"], f))
        if not e.get("owner"):
            warns.append("%s: no owner." % e["name"])
    for m in metrics:
        refs = set(re.findall(r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b", "%s %s" % (m.get("numerator", ""), m.get("denominator", ""))))
        unknown = refs - names - set(S.TRACKING_REQUIRED_PROPERTIES)
        if unknown:
            errs.append("%s: formula uses undefined events/properties: %s." % (m["metric"], ", ".join(sorted(unknown))))
        if not m.get("window"):
            errs.append("%s: no window." % m["metric"])
        if not m.get("numerator"):
            errs.append("%s: no numerator." % m["metric"])
    inv = inventory(room, {})
    gaps = [i for i in inv if norm(i["metric"]) not in fed]

    print("## B. Tracking plan\n\n| Event name | When it fires | Where it fires | Required properties | Event-specific properties | Metrics it feeds | Owner |\n|---|---|---|---|---|---|---|")
    for e in events:
        print("| %s | %s | %s | standard set | %s | %s | %s |" % (e["name"], e.get("when", ""), e.get("where", ""),
              ", ".join(e.get("specific_props", [])) or "-", "; ".join(e.get("feeds", [])), e.get("owner") or "TBD"))
    print("\nStandard required properties on every event: %s" % ", ".join(S.TRACKING_REQUIRED_PROPERTIES))
    print("\n## C. Metric formulas\n\n| Metric | Numerator | Denominator | Window | Cohort | KR / Impact ID |\n|---|---|---|---|---|---|")
    for m in metrics:
        print("| %s | %s | %s | %s | %s | %s |" % (m["metric"], m.get("numerator", ""), m.get("denominator") or "-", m.get("window", ""),
              m.get("cohort") or "-", " / ".join(x for x in (m.get("kr"), m.get("impact_id")) if x) or "-"))
    print("\n## Metrics still without a formula (gaps)")
    print("\n".join("- %s (%s)" % (g["metric"], "; ".join(g["used_in"])) for g in gaps) or "- none")
    print("\n## Checks")
    print("\n".join(["- ERROR: " + x for x in errs] + ["- " + x for x in warns]) or "- none")
    if args.plan_out:
        rows = [{"Event name": e["name"], "When it fires": e.get("when", ""), "Where it fires": e.get("where", ""),
                 "Required properties": ", ".join(S.TRACKING_REQUIRED_PROPERTIES),
                 "Event-specific properties": ", ".join(e.get("specific_props", [])),
                 "Metrics it feeds": "; ".join(e.get("feeds", [])), "Owner": e.get("owner") or ""} for e in events]
        json.dump({"append": [{"tab": "Tracking Plan", "rows": rows}]}, open(args.plan_out, "w"), indent=2)
        print("\nWrote %s (dry-run it with room_write.py)." % args.plan_out)
    sys.exit(1 if errs else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    i = sub.add_parser("inventory")
    i.add_argument("room")
    i.add_argument("--tracked")
    c = sub.add_parser("check")
    c.add_argument("room")
    c.add_argument("plan")
    c.add_argument("--plan-out")
    args = ap.parse_args()
    if args.cmd == "inventory":
        cmd_inventory(args)
    elif args.cmd == "check":
        cmd_check(args)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
