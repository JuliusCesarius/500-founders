#!/usr/bin/env python3
"""Check, filter and sort a classified idea list against the idea-generator rules.

Usage:
    python check_ideas.py ideas.json [--related related.json]

ideas.json: a list of ideas, each:
    {"id": 1, "idea": "...", "risk": "demand|value|usability|feasibility|viability",
     "rung": 1-6, "layer": "product|service|pitch", "work": "growth|product",
     "engineering": "nothing" or what must ship,
     "similar": "row 5, Disproved" or "none",
     "different_this_time": "" (required when the similar test was Disproved),
     "targets": "buyer|champion|end user|blocker|customer-side|our team",
     "changes_behavior": true, "weeks_to_read": 3, "target_metric": "Demos held"}
--related: output of init-room/scripts/related_experiments.py --metric <behavior metric>,
used to flag ideas that conflict with a live experiment on the same target metric.

Prints the idea table sorted by rung, the dropped ideas with reasons, flags,
and rule warnings (count, layer spread, blocker coverage, engineering share).
Judgment (which 3 to pick) stays with the agent.
"""

import argparse
import json
import re

RISKS = {"demand", "value", "usability", "feasibility", "viability"}
LAYERS = {"product", "service", "pitch"}
RUNGS = {1: "talk", 2: "by hand", 3: "existing tools", 4: "AI prototype", 5: "limited release", 6: "full build"}
FRICTION = {"blocker", "customer-side"}


def words(t):
    return {w for w in re.findall(r"[a-z0-9]+", str(t or "").lower()) if len(w) > 2}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ideas")
    ap.add_argument("--related")
    args = ap.parse_args()
    with open(args.ideas) as f:
        ideas = json.load(f)
    live = []
    if args.related:
        with open(args.related) as f:
            live = json.load(f).get("live_conflicts", [])

    warnings, kept, dropped = [], [], []
    for i in ideas:
        errs = []
        if str(i.get("risk", "")).lower() not in RISKS:
            errs.append("risk must be one of %s" % ", ".join(sorted(RISKS)))
        if i.get("rung") not in RUNGS:
            errs.append("rung must be 1-6")
        if str(i.get("layer", "")).lower() not in LAYERS:
            errs.append("layer must be product, service or pitch")
        if errs:
            warnings.append("Idea %s: %s." % (i.get("id"), "; ".join(errs)))
        reason = None
        if i.get("changes_behavior") is False:
            reason = "changes no behavior on the map"
        elif isinstance(i.get("weeks_to_read"), (int, float)) and i["weeks_to_read"] > 12:
            reason = "needs %s weeks to read (max 12)" % i["weeks_to_read"]
        elif "disproved" in str(i.get("similar", "")).lower() and not str(i.get("different_this_time", "")).strip():
            reason = "repeats a disproved test (%s) with nothing different" % i["similar"]
        if reason:
            dropped.append((i, reason))
            continue
        i["_flags"] = []
        for e in live:
            if words(i.get("target_metric")) & words(e.get("target_metric")):
                i["_flags"].append("conflicts with Live experiment row %s (%s) on %s" % (e["row"], e["name"], e["target_metric"]))
        kept.append(i)

    n = len(ideas)
    if n != 15:
        warnings.append("%d ideas generated; the brief asks for 15." % n)
    for layer in sorted(LAYERS):
        c = sum(1 for i in ideas if str(i.get("layer", "")).lower() == layer)
        if c < 3:
            warnings.append("Only %d %s-layer ideas; spread across product, service and pitch." % (c, layer))
    fr = sum(1 for i in ideas if str(i.get("targets", "")).lower() in FRICTION)
    if fr < 3:
        warnings.append("Only %d ideas target the blocker or customer-side friction; at least 3 required." % fr)
    eng = sum(1 for i in ideas if str(i.get("engineering", "nothing")).strip().lower() not in ("", "nothing", "no"))
    if n and eng > n / 2.0:
        warnings.append("%d of %d ideas need engineering; favor ideas that run without it." % (eng, n))

    kept.sort(key=lambda i: (i.get("rung") or 9, i.get("weeks_to_read") or 99))
    out = ["## A. Ideas (sorted by rung)", "",
           "| # | Idea | Risk tested | Rung | Layer | Work | Engineering must ship | Similar past experiment | Targets | Flags |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for i in kept:
        out.append("| %s | %s | %s | %s %s | %s | %s | %s | %s | %s | %s |" % (
            i.get("id"), i.get("idea"), i.get("risk"), i.get("rung"), RUNGS.get(i.get("rung"), ""),
            i.get("layer"), i.get("work"), i.get("engineering") or "nothing", i.get("similar") or "none",
            i.get("targets"), "; ".join(i["_flags"]) or "-"))
    out += ["", "## B. Dropped", ""]
    out += ["- #%s %s: %s" % (i.get("id"), i.get("idea"), r) for i, r in dropped] or ["None."]
    out += ["", "## Rule warnings", ""]
    out += ["- " + w for w in warnings] or ["None."]
    print("\n".join(out))


if __name__ == "__main__":
    main()
