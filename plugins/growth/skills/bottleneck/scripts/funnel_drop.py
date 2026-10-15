#!/usr/bin/env python3
"""Find the biggest funnel drop: last N periods vs the prior N, gap to target,
and the mechanical disproof checks (sample size, outlier week or account,
mix, timing, tracking changes).

Two input modes.

1) Growth Room series (weekly KPIs mapped to funnel stages):
    python funnel_drop.py series --room room.json --map stages.json --weeks 4

   stages.json, in funnel order:
    {"stages": [
       {"stage": "Contacted", "kpi_row": 20, "funnel_row": 41},
       {"stage": "Replied",   "kpi_row": 14, "funnel_row": 42},
       ...]}
   kpi_row: the KPIs tab row that counts the stage each week (from room.json kpis[]._row).
   funnel_row: the Funnel Map row that holds the stage's Target % (optional).
   Conversion here is window-based (stage volume / previous stage volume in the
   same weeks), not cohort-based; the output says so.

2) CRM / analytics export (one row per entity reaching a stage):
    python funnel_drop.py records --csv events.csv --stages "Lead,Demo,Pilot,Customer" \
        --end 2026-10-25 --weeks 4 [--by segment] [--targets "Demo=0.3,Pilot=0.25"]

   events.csv columns: entity_id, stage, date (YYYY-MM-DD), and optional
   segment, channel, amount. Conversion is cohort-based: entities that reached
   stage k-1 inside the window, and how many of them reached stage k by --end.

Nothing is estimated: missing weeks or stages are reported as TBD.
"""

import argparse
import csv
import datetime as dt
import json
import statistics
import sys

SMALL_SAMPLE = 30  # denominator below this is too small to trust


def pct(x):
    return "TBD" if x is None else "%.1f%%" % (x * 100)


def pp(x):
    return "TBD" if x is None else "%+.1f pp" % (x * 100)


def ratio(a, b):
    if a is None or b in (None, 0):
        return None
    return float(a) / b


def target_value(v):
    if isinstance(v, (int, float)):
        return float(v) if v <= 1 else v / 100.0
    if isinstance(v, str) and v.strip().rstrip("%").replace(".", "", 1).isdigit():
        x = float(v.strip().rstrip("%"))
        return x / 100.0 if (v.strip().endswith("%") or x > 1) else x
    return None


def rank(pairs):
    by_gap = sorted([p for p in pairs if p["gap"] is not None], key=lambda p: p["gap"])
    by_change = sorted([p for p in pairs if p["change"] is not None], key=lambda p: p["change"])
    for i, p in enumerate(by_gap):
        p["rank_gap"] = i + 1
    for i, p in enumerate(by_change):
        p["rank_change"] = i + 1
    scored = [p for p in pairs if p["gap"] is not None or p["change"] is not None]
    if not scored:
        return None
    # Biggest drop: worst average rank across the two rankings that exist.
    def score(p):
        ranks = [r for r in (p.get("rank_gap"), p.get("rank_change")) if r]
        return sum(ranks) / float(len(ranks))
    return min(scored, key=score)


# ---- mode 1: Growth Room weekly series --------------------------------------

def series_mode(args):
    with open(args.room) as f:
        room = json.load(f)
    with open(args.map) as f:
        mapping = json.load(f)["stages"]
    kpis = {k["_row"]: k for k in room.get("kpis", [])}
    funnel = {s["_row"]: s for s in room.get("core_strategy", {}).get("funnel", {}).get("stages", [])}
    current = room.get("bottlenecks", {}).get("current_week")
    if not current or current < 2:
        sys.exit("Need a program start date and at least one complete week (current week from room.json is %s)." % current)
    last = current - 1
    n = args.weeks
    win = [str(p) for p in range(max(1, last - n + 1), last + 1)]
    prior = [str(p) for p in range(max(1, last - 2 * n + 1), max(1, last - n + 1))]

    stages = []
    for m in mapping:
        k = kpis.get(m.get("kpi_row"))
        f = funnel.get(m.get("funnel_row"))
        st = {"stage": m["stage"], "source": "KPIs row %s" % m.get("kpi_row") if k else "TBD",
              "target": target_value(f.get("target")) if f else None, "notes": []}
        if k is None:
            st.update(volume=None, prior=None, quality="TBD", weekly={})
            st["notes"].append("no KPIs row mapped; volume TBD")
        else:
            acts = k.get("actuals", {})
            have = [p for p in win if p in acts]
            st["weekly"] = {p: acts.get(p) for p in win}
            st["volume"] = sum(acts[p] for p in have) if have else None
            have_prior = [p for p in prior if p in acts]
            st["prior"] = sum(acts[p] for p in have_prior) if len(have_prior) == len(prior) and prior else None
            st["quality"] = "OK" if len(have) == len(win) else ("partial" if have else "TBD")
            if 0 < len(have) < len(win):
                st["notes"].append("missing weeks: %s" % ", ".join(p for p in win if p not in acts))
            if st["volume"] and have:
                top = max(acts[p] for p in have)
                if len(have) > 1 and top > 0.5 * st["volume"]:
                    st["notes"].append("one week holds %.0f%% of the window volume (outlier week?)" % (100.0 * top / st["volume"]))
        stages.append(st)
    pairs = build_pairs(stages)
    return {
        "mode": "series (window-based, not cohort-based)",
        "window_periods": win, "prior_periods": prior or "TBD (not enough history)",
        "stages": stages, "pairs": pairs, "biggest_drop": pick(pairs),
    }


def build_pairs(stages):
    pairs = []
    for a, b in zip(stages, stages[1:]):
        conv = ratio(b.get("volume"), a.get("volume"))
        prior = ratio(b.get("prior"), a.get("prior"))
        p = {
            "from": a["stage"], "to": b["stage"], "denominator": a.get("volume"),
            "conversion": conv, "prior_conversion": prior,
            "change": (conv - prior) if conv is not None and prior is not None else None,
            "target": b.get("target"),
            "gap": (conv - b["target"]) if conv is not None and b.get("target") is not None else None,
            "checks": [],
        }
        if a.get("volume") is not None and a["volume"] < SMALL_SAMPLE:
            p["checks"].append("small sample: based on %s units" % a["volume"])
        for st in (a, b):
            for note in st.get("notes", []):
                p["checks"].append("%s: %s" % (st["stage"], note))
        pairs.append(p)
    return pairs


def pick(pairs):
    best = rank(pairs)
    if best is None:
        return None
    return {"from": best["from"], "to": best["to"], "conversion": pct(best["conversion"]),
            "gap": pp(best["gap"]), "change": pp(best["change"]), "failed_checks": best["checks"],
            "status": "UNCONFIRMED" if best["checks"] else "candidate (run the judgment checks)"}


# ---- mode 2: CRM / analytics records --------------------------------------

def records_mode(args):
    order = [s.strip() for s in args.stages.split(",")]
    targets = {}
    for t in (args.targets or "").split(","):
        if "=" in t:
            k, v = t.split("=", 1)
            targets[k.strip()] = target_value(v.strip())
    end = dt.datetime.strptime(args.end, "%Y-%m-%d").date()
    days = 7 * args.weeks
    win = (end - dt.timedelta(days=days - 1), end)
    prior = (win[0] - dt.timedelta(days=days), win[0] - dt.timedelta(days=1))

    first_reach = {}  # (entity, stage) -> date
    attrs = {}
    unknown_stages = set()
    with open(args.csv, newline="") as f:
        for r in csv.DictReader(f):
            st = (r.get("stage") or "").strip()
            if st not in order:
                unknown_stages.add(st)
                continue
            d = dt.datetime.strptime(r["date"][:10], "%Y-%m-%d").date()
            key = (r["entity_id"].strip(), st)
            if key not in first_reach or d < first_reach[key]:
                first_reach[key] = d
            a = attrs.setdefault(r["entity_id"].strip(), {})
            for col in ("segment", "channel"):
                if r.get(col):
                    a[col] = r[col].strip()
            if r.get("amount"):
                try:
                    a["amount"] = max(a.get("amount", 0), float(r["amount"]))
                except ValueError:
                    pass

    def cohort(stage, lo, hi, group=None):
        ents = [e for (e, s), d in first_reach.items() if s == stage and lo <= d <= hi
                and (group is None or attrs.get(e, {}).get(args.by) == group)]
        return set(ents)

    def converted(ents, stage):
        return {e for e in ents if (e, stage) in first_reach and first_reach[(e, stage)] <= end}

    stages, pairs = [], []
    for i, s in enumerate(order):
        vol = len(cohort(s, *win))
        pv = len(cohort(s, *prior))
        stages.append({"stage": s, "volume": vol, "prior": pv, "quality": "OK" if vol or pv else "TBD",
                       "target": targets.get(s), "notes": []})
        if pv and not vol:
            stages[-1]["notes"].append("no records in the window but some in the prior period (tracking changed?)")
        if vol and not pv:
            stages[-1]["notes"].append("records in the window but none in the prior period (new stage or tracking change?)")
    for a, b in zip(order, order[1:]):
        c_now, c_prior = cohort(a, *win), cohort(a, *prior)
        conv = ratio(len(converted(c_now, b)), len(c_now))
        pconv = ratio(len(converted(c_prior, b)), len(c_prior))
        lags = [(first_reach[(e, b)] - first_reach[(e, a)]).days for e in converted(c_prior | c_now, b)
                if first_reach[(e, b)] >= first_reach[(e, a)]]
        p = {"from": a, "to": b, "denominator": len(c_now), "conversion": conv, "prior_conversion": pconv,
             "change": (conv - pconv) if conv is not None and pconv is not None else None,
             "target": targets.get(b), "gap": (conv - targets[b]) if conv is not None and targets.get(b) is not None else None,
             "median_lag_days": statistics.median(lags) if lags else None, "checks": []}
        if len(c_now) < SMALL_SAMPLE:
            p["checks"].append("small sample: based on %d units" % len(c_now))
        if p["median_lag_days"] is not None and p["median_lag_days"] > days / 2.0:
            p["checks"].append("timing: median %s days from %s to %s vs a %d-day window; the cohort may be too young" % (
                p["median_lag_days"], a, b, days))
        amounts = [attrs.get(e, {}).get("amount", 0) for e in converted(c_now, b)]
        if amounts and sum(amounts) and max(amounts) > 0.3 * sum(amounts):
            p["checks"].append("one account holds %.0f%% of the converted amount" % (100.0 * max(amounts) / sum(amounts)))
        if args.by:
            mix = {}
            for g in sorted({attrs.get(e, {}).get(args.by) for e in c_now | c_prior} - {None}):
                n_now, n_prior = cohort(a, *win, group=g), cohort(a, *prior, group=g)
                mix[g] = {"now": pct(ratio(len(converted(n_now, b)), len(n_now))), "n_now": len(n_now),
                          "prior": pct(ratio(len(converted(n_prior, b)), len(n_prior))), "n_prior": len(n_prior)}
            p["by_" + args.by] = mix
            changes = {}
            for g in mix:
                n_now, n_prior = cohort(a, *win, group=g), cohort(a, *prior, group=g)
                cn, cp = ratio(len(converted(n_now, b)), len(n_now)), ratio(len(converted(n_prior, b)), len(n_prior))
                if cn is not None and cp is not None and len(n_now) >= 10:
                    changes[g] = cn - cp
            if len(changes) >= 2:
                worst = min(changes, key=changes.get)
                others = [abs(v) for g, v in changes.items() if g != worst]
                if changes[worst] < 0 and abs(changes[worst]) >= 2 * max(max(others), 0.01):
                    p["checks"].append("mix: the drop is concentrated in %s=%s (%+.1f pp vs prior); scope the bottleneck to it" % (
                        args.by, worst, changes[worst] * 100))
            shares_now = {g: v["n_now"] for g, v in mix.items()}
            shares_prior = {g: v["n_prior"] for g, v in mix.items()}
            tn, tp = sum(shares_now.values()), sum(shares_prior.values())
            if tn and tp:
                for g in mix:
                    shift = shares_now[g] / float(tn) - shares_prior[g] / float(tp)
                    if abs(shift) >= 0.2:
                        p["checks"].append("mix: %s share of %s moved %+.0f pp vs prior" % (g, a, shift * 100))
        pairs.append(p)
    for st in stages:
        for note in st["notes"]:
            for p in pairs:
                if st["stage"] in (p["from"], p["to"]):
                    p["checks"].append("%s: %s" % (st["stage"], note))
    out = {"mode": "records (cohort-based)", "window": [d.isoformat() for d in win],
           "prior": [d.isoformat() for d in prior], "stages": stages, "pairs": pairs, "biggest_drop": pick(pairs)}
    if unknown_stages:
        out["ignored_stages"] = sorted(unknown_stages)
    return out


def to_markdown(res):
    out = ["Mode: %s" % res["mode"], ""]
    out += ["| Stage | Volume | Conversion % | Target % | Gap | Change vs prior period | Data quality |",
            "|---|---|---|---|---|---|---|"]
    conv = {p["to"]: p for p in res["pairs"]}
    for st in res["stages"]:
        p = conv.get(st["stage"])
        out.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            st["stage"], "TBD" if st.get("volume") is None else st["volume"],
            pct(p["conversion"]) if p else "-", pct(st.get("target")) if st.get("target") is not None else "TBD",
            pp(p["gap"]) if p else "-", pp(p["change"]) if p else "-", st.get("quality", "TBD")))
    out += ["", "## Checks per step"]
    for p in res["pairs"]:
        extra = ""
        if p.get("median_lag_days") is not None:
            extra = " median lag %s days." % p["median_lag_days"]
        out.append("- %s -> %s (n=%s):%s %s" % (p["from"], p["to"], p["denominator"] if p["denominator"] is not None else "TBD",
                                               extra, "; ".join(p["checks"]) or "no mechanical issue"))
        for k, v in p.items():
            if k.startswith("by_"):
                for g, m in v.items():
                    out.append("  - %s: now %s (n=%s), prior %s (n=%s)" % (g, m["now"], m["n_now"], m["prior"], m["n_prior"]))
    b = res["biggest_drop"]
    out += ["", "## Biggest drop"]
    if b:
        out.append("%s -> %s: conversion %s, gap %s, change %s. Status: %s." % (
            b["from"], b["to"], b["conversion"], b["gap"], b["change"], b["status"]))
        for c in b["failed_checks"]:
            out.append("- " + c)
    else:
        out.append("TBD: not enough data to rank any stage.")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode")
    s = sub.add_parser("series")
    s.add_argument("--room", required=True)
    s.add_argument("--map", required=True)
    s.add_argument("--weeks", type=int, default=4)
    r = sub.add_parser("records")
    r.add_argument("--csv", required=True)
    r.add_argument("--stages", required=True)
    r.add_argument("--end", required=True)
    r.add_argument("--weeks", type=int, default=4)
    r.add_argument("--by", choices=["segment", "channel"])
    r.add_argument("--targets")
    for p in (s, r):
        p.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.mode == "series":
        res = series_mode(args)
    elif args.mode == "records":
        res = records_mode(args)
    else:
        ap.print_help()
        sys.exit(1)
    print(json.dumps(res, indent=2, default=str) if args.json else to_markdown(res))


if __name__ == "__main__":
    main()
