#!/usr/bin/env python3
"""Enforce the skeptic ICE rules, compute ICE, check the portfolio, and
propose what runs next.

Usage:
    python score_check.py room.json scores.json [--plan plan.json]

room.json: output of init-room/scripts/read_room.py.
scores.json: the agent's rescoring, one object per row:
    [{"row": 3, "impact": 7, "confidence": 4, "ease": 8,
      "evidence": "KPIs row 21; Experiments Engine row 5 (Supported)",
      "reason": "one line on why the score changed"}]

Rules enforced (a broken rule is an error, not a warning):
- scores are integers 1-10
- Confidence above 3 needs evidence (tab + row)
- any score above 7 needs evidence
- Product Work Required? Yes or Unsure caps Ease at 6
Portfolio checks: identical-score clusters, same target metric running at the
same time, KRs with no experiment in the top 5, read-out outside the 12-week
program, and a run-next pick with max one new experiment per owner.
--plan writes a room_write.py plan with "update" blocks for Impact,
Confidence and Ease only (never the ICE formula columns).
"""

import argparse
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "init-room", "scripts"))
import room_schema as S  # noqa: E402

STOP = {"the", "a", "of", "per", "to", "and", "or", "in", "rate", "number", "week", "weekly", "count"}


def words(t):
    return {w for w in re.findall(r"[a-z0-9]+", str(t or "").lower()) if w not in STOP and len(w) > 1}


def same_metric(a, b):
    wa, wb = words(a), words(b)
    return bool(wa and wb) and len(wa & wb) / float(min(len(wa), len(wb))) >= 0.5


def kr_id(t):
    m = re.match(r"\s*(KR\s*\d+)", str(t or ""), re.I)
    return m.group(1).replace(" ", "").upper() if m else None


def tier(ice):
    return "High" if ice >= 8 else ("Medium" if ice >= 6 else "Low")


def num(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("room")
    ap.add_argument("scores")
    ap.add_argument("--plan")
    args = ap.parse_args()
    room = json.load(open(args.room))
    scores = json.load(open(args.scores))
    exps = {e["_row"]: e for e in room.get("experiments", [])}
    start = room.get("settings", {}).get("start_date")
    program_end = (dt.datetime.strptime(start, "%Y-%m-%d").date() + dt.timedelta(days=S.PROGRAM_DAYS)) if start else None

    errors, rows = [], []
    for sc in scores:
        e = exps.get(sc.get("row"))
        if e is None:
            errors.append("Row %s is not an experiment row in the sheet." % sc.get("row"))
            continue
        i, c, ea = num(sc.get("impact")), num(sc.get("confidence")), num(sc.get("ease"))
        ev = str(sc.get("evidence") or "").strip()
        has_ev = bool(ev) and ev.upper() not in ("NONE", "HYPOTHESIS", S.TBD)
        label = "Row %s (%s)" % (sc["row"], e.get("Experiment Name"))
        for name, v in (("Impact", i), ("Confidence", c), ("Ease", ea)):
            if v is None or not 1 <= v <= 10:
                errors.append("%s: %s must be 1-10." % (label, name))
        if c and c > 3 and not has_ev:
            errors.append("%s: Confidence %d without evidence; cite tab + row or score 3 or lower." % (label, c))
        for name, v in (("Impact", i), ("Confidence", c), ("Ease", ea)):
            if v and v > 7 and not has_ev:
                errors.append("%s: %s %d is above 7 without evidence." % (label, name, v))
        pw = str(e.get("Product Work Required?") or "").strip()
        if pw in ("Yes", "Unsure") and ea and ea > 6:
            errors.append("%s: Product Work Required? is %s, so Ease cannot be above 6 (got %d)." % (label, pw, ea))
        if None in (i, c, ea):
            continue
        ice = round((i + c + ea) / 3.0, 1)
        rows.append({
            "row": sc["row"], "#": e.get("#"), "name": e.get("Experiment Name"),
            "ours": (e.get("Impact"), e.get("Confidence"), e.get("Ease")), "new": (i, c, ea),
            "ice": ice, "tier": tier(ice), "reason": sc.get("reason"), "evidence": ev or "none",
            "status": e.get("Status"), "owner": e.get("Owner"), "kr": kr_id(e.get("KR #")),
            "target": e.get("Target Metric"), "readout": S.readout_date(e.get("Notes / Learnings / Decision")),
        })
    if errors:
        print("## Rule violations: fix the scores and re-run\n")
        print("\n".join("- " + x for x in errors))
        sys.exit(1)

    rows.sort(key=lambda r: -r["ice"])
    flags = []
    # Clusters in the founder's original scores, and in the new ones.
    for which in ("ours", "new"):
        seen = {}
        for r in rows:
            key = tuple(r[which])
            if all(v not in (None, "") for v in key):
                seen.setdefault(key, []).append(str(r["row"]))
        for key, rs in seen.items():
            if len(rs) >= 3 or (which == "ours" and len(rs) >= 2):
                flags.append("Cluster (%s scores %s): rows %s; identical scores usually mean nobody scored them." % (
                    "your" if which == "ours" else "new", "/".join(str(v) for v in key), ", ".join(rs)))
    # Same target metric at the same time (Live + anything being scored, or two in the top 5).
    live = [e for e in room.get("experiments", []) if e.get("Status") == "Live"]
    top5 = rows[:5]
    for a_i, a in enumerate(top5):
        for b in top5[a_i + 1:]:
            if same_metric(a["target"], b["target"]):
                flags.append("Conflict: rows %s and %s both target \"%s\"; running them together contaminates both." % (a["row"], b["row"], a["target"]))
        for e in live:
            if e["_row"] != a["row"] and same_metric(a["target"], e.get("Target Metric")):
                flags.append("Conflict: row %s targets \"%s\", same as Live row %s (%s)." % (a["row"], a["target"], e["_row"], e.get("Experiment Name")))
    # Coverage.
    krs = [k["kr_id"] for k in room.get("krs", []) if k.get("kr_id")]
    covered = {r["kr"] for r in top5}
    for k in krs:
        if k not in covered:
            flags.append("Uncovered: %s has no experiment in the top 5." % k)
    bn = room.get("bottlenecks", {})
    week = bn.get("current_week")
    now = [b for b in bn.get("rows", []) if str(b.get("Week", "")).lower() == "week %s" % week]
    if now:
        flags.append("Bottleneck week %s: \"%s\". Check (judgment) that a top-5 row attacks it." % (week, now[0].get("Biggest Bottleneck")))
    else:
        flags.append("No bottleneck logged for the current week (%s)." % week)
    # Read-out inside the program.
    for r in rows:
        if r["readout"] is None:
            flags.append("Row %s: no \"Read-out: YYYY-MM-DD\" in Notes; cannot confirm it reads out inside the program." % r["row"])
        elif program_end and r["readout"] > program_end:
            flags.append("Row %s: read-out %s is after week 12 (%s)." % (r["row"], r["readout"], program_end))

    # Run next: highest ICE, one new experiment per owner, skip owners already running a Live test.
    busy = {str(e.get("Owner") or "").strip().lower() for e in live if e.get("Owner")}
    picked, skipped, used = [], [], set()
    for r in rows:
        if r["status"] not in ("Planning", None, ""):
            continue
        owner = str(r["owner"] or "").strip()
        if not owner:
            skipped.append("Row %s: no owner." % r["row"])
            continue
        if owner.lower() in busy:
            skipped.append("Row %s: %s already runs a Live experiment." % (r["row"], owner))
            continue
        if owner.lower() in used:
            skipped.append("Row %s: %s already picked for another new experiment." % (r["row"], owner))
            continue
        if any(same_metric(r["target"], p["target"]) for p in picked) or any(same_metric(r["target"], e.get("Target Metric")) for e in live):
            skipped.append("Row %s: target metric already being tested." % r["row"])
            continue
        if program_end and r["readout"] and r["readout"] > program_end:
            skipped.append("Row %s: reads out after week 12." % r["row"])
            continue
        picked.append(r)
        used.add(owner.lower())
        if len(picked) == 3:
            break

    out = ["## A. Scoring table", "",
           "| Row # | Experiment Name | Our I, C, E | Your I, C, E | ICE | Priority Tier | Main reason for the change | Evidence |",
           "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ours = ", ".join("" if v is None else str(v) for v in r["ours"]) or "-"
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["row"], r["name"], ours if ours.strip(", ") else "not scored", ", ".join(str(v) for v in r["new"]),
            r["ice"], r["tier"], r["reason"] or "-", r["evidence"]))
    out += ["", "## B. Portfolio flags", ""] + ["- " + f for f in flags] or ["None."]
    out += ["", "## C. Run next (mechanical pick; confirm capacity with the founder)", ""]
    out += ["- Row %s %s (owner %s, ICE %s)" % (r["row"], r["name"], r["owner"], r["ice"]) for r in picked] or ["- None qualifies."]
    if skipped:
        out += ["", "Skipped:"] + ["- " + x for x in skipped]
    print("\n".join(out))

    if args.plan:
        plan = {"update": [{"tab": "Experiments Engine", "row": r["row"], "reason": "growth:score-experiments rescoring",
                            "values": {"Impact": r["new"][0], "Confidence": r["new"][1], "Ease": r["new"][2]}} for r in rows]}
        json.dump(plan, open(args.plan, "w"), indent=2)
        print("\nWrote %s (dry-run it with room_write.py before applying)." % args.plan)


if __name__ == "__main__":
    main()
