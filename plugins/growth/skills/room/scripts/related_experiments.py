#!/usr/bin/env python3
"""Find Experiments Engine rows related to a behavior, metric, impact or KR.

Usage:
    python related_experiments.py room.json [--metric "Demos held"] [--impact IM-03] [--kr KR2] [--text "security review"]

room.json is the output of read_room.py. Prints, as JSON:
- related: experiments that match, with why they match, status, result and learnings
- disproved: the related ones whose Result is Disproved (do not repeat without a change)
- live_conflicts: Live experiments whose target metric matches --metric
  (two live tests on one metric cannot be attributed)

Matching is mechanical (same Impact ID, same KR, or metric words overlap);
the calling skill decides whether a match is really the same behavior.
"""

import argparse
import json
import re

STOP = {"the", "a", "an", "of", "per", "to", "and", "or", "in", "on", "for", "rate", "number", "count", "week", "weekly", "month", "monthly"}


def words(text):
    text = re.sub(r"\(.*?\)", " ", str(text or "").lower())
    return {w for w in re.findall(r"[a-z0-9]+", text) if w not in STOP and len(w) > 1}


def overlap(a, b):
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / float(min(len(wa), len(wb)))


def kr_id(text):
    m = re.match(r"\s*(KR\s*\d+)", str(text or ""), re.I)
    return m.group(1).replace(" ", "").upper() if m else str(text or "").strip().upper()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("room")
    ap.add_argument("--metric")
    ap.add_argument("--impact")
    ap.add_argument("--kr")
    ap.add_argument("--text", help="free words describing the behavior or idea")
    args = ap.parse_args()
    with open(args.room) as f:
        room = json.load(f)

    related, live_conflicts = [], []
    for e in room.get("experiments", []):
        why = []
        if args.impact and str(e.get("Impact ID") or "").upper() == args.impact.upper():
            why.append("same Impact ID")
        if args.kr and kr_id(e.get("KR #")) == kr_id(args.kr):
            why.append("same KR")
        metric_fields = " ".join(str(e.get(k) or "") for k in ("Target Metric", "Metric It May Impact"))
        if args.metric and overlap(args.metric, metric_fields) >= 0.5:
            why.append("metric overlaps")
        if args.text:
            body = " ".join(str(e.get(k) or "") for k in ("Experiment Name", "Hypothesis", "Notes / Learnings / Decision"))
            if overlap(args.text, body) >= 0.5:
                why.append("text overlaps")
        if not why:
            continue
        rec = {
            "row": e.get("_row"), "#": e.get("#"), "name": e.get("Experiment Name"),
            "status": e.get("Status"), "result": e.get("Result"), "actual": e.get("Actual"),
            "learnings": e.get("Notes / Learnings / Decision"), "target_metric": e.get("Target Metric"),
            "kr": e.get("KR #"), "impact_id": e.get("Impact ID"), "why": why,
        }
        related.append(rec)
        if args.metric and e.get("Status") == "Live" and overlap(args.metric, e.get("Target Metric")) >= 0.5:
            live_conflicts.append(rec)

    out = {
        "query": {k: getattr(args, k) for k in ("metric", "impact", "kr", "text")},
        "related": related,
        "disproved": [r for r in related if (r["result"] or "") == "Disproved"],
        "live_conflicts": live_conflicts,
    }
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
