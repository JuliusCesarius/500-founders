#!/usr/bin/env python3
"""Read an experiment result from per-unit data: effect, uncertainty, and the
mechanical validity checks.

Usage:
    python readout_stats.py results.csv --treatment B --control A \
        [--roles "Demo booked=target,Pilot started=outcome,Operator minutes=guardrail"] \
        [--by segment] [--design control|before-after]

results.csv columns:
    unit_id, group, value            required (value: 0/1 for yes/no, or a number)
    metric                           optional (several metrics in one file)
    segment, channel, amount         optional
For a before/after design, use group values like "before" and "after" and pass
--control before --treatment after.

For each metric: n, rate or mean per group, absolute and relative change, a
95% interval (normal approximation) and a two-sided p-value. Read strength:
- anecdotal:   fewer than 30 units in either group
- confident:   p < 0.05
- directional: p < 0.20
- inconclusive otherwise
Checks: one unit driving the result, segment mix differences between groups,
and the effect per segment (--by). Never call anecdotal or before/after
results proof.
"""

import argparse
import csv
import math
import sys
from collections import defaultdict


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def summarize(vals):
    n = len(vals)
    if n == 0:
        return None
    mean = sum(vals) / float(n)
    binary = all(v in (0.0, 1.0) for v in vals)
    var = mean * (1 - mean) if binary else (sum((v - mean) ** 2 for v in vals) / (n - 1) if n > 1 else 0.0)
    return {"n": n, "mean": mean, "var": var, "binary": binary, "sum": sum(vals)}


def compare(t, c):
    if not t or not c:
        return None
    diff = t["mean"] - c["mean"]
    se = math.sqrt(t["var"] / t["n"] + c["var"] / c["n"]) if t["n"] and c["n"] else 0
    if se == 0:
        p = 1.0 if diff == 0 else 0.0
    else:
        p = 2 * (1 - phi(abs(diff) / se))
    lo, hi = diff - 1.96 * se, diff + 1.96 * se
    rel = diff / c["mean"] if c["mean"] else None
    if min(t["n"], c["n"]) < 30:
        strength = "anecdotal"
    elif p < 0.05:
        strength = "confident"
    elif p < 0.20:
        strength = "directional"
    else:
        strength = "inconclusive"
    return {"diff": diff, "rel": rel, "ci": (lo, hi), "p": p, "strength": strength}


def fmt(x, binary):
    if x is None:
        return "TBD"
    return "%.1f%%" % (x * 100) if binary else ("%.2f" % x)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--treatment", required=True)
    ap.add_argument("--control", required=True)
    ap.add_argument("--roles", default="")
    ap.add_argument("--by")
    ap.add_argument("--design", choices=["control", "before-after"], default="control")
    args = ap.parse_args()

    roles = {}
    for part in args.roles.split(","):
        if "=" in part:
            k, v = part.rsplit("=", 1)
            roles[k.strip()] = v.strip()
    data = defaultdict(lambda: defaultdict(list))   # metric -> group -> [(unit, value, row)]
    groups_seen = set()
    with open(args.csv, newline="") as f:
        for r in csv.DictReader(f):
            g = (r.get("group") or "").strip()
            groups_seen.add(g)
            try:
                v = float(r["value"])
            except (KeyError, ValueError):
                continue
            data[(r.get("metric") or "value").strip()][g].append((r.get("unit_id"), v, r))
    missing = [g for g in (args.treatment, args.control) if g not in groups_seen]
    if missing:
        sys.exit("No rows for group(s) %s. The comparison group is required; ask for it before reading the result." % ", ".join(missing))

    print("## A. Results")
    print("| Metric | Role | %s (n) | %s (n) | Change | 95%% interval | p | Read |" % (args.control, args.treatment))
    print("|---|---|---|---|---|---|---|---|")
    checks, seg_lines, mix_done = [], [], set()
    for metric, groups in data.items():
        t_rows, c_rows = groups.get(args.treatment, []), groups.get(args.control, [])
        t, c = summarize([v for _, v, _ in t_rows]), summarize([v for _, v, _ in c_rows])
        cmp_ = compare(t, c)
        if cmp_ is None:
            continue
        b = t["binary"] and c["binary"]
        change = ("%+.1f pp" % (cmp_["diff"] * 100)) if b else ("%+.2f" % cmp_["diff"])
        if cmp_["rel"] is not None:
            change += " (%+.0f%%)" % (cmp_["rel"] * 100)
        ci = ("%+.1f to %+.1f pp" % (cmp_["ci"][0] * 100, cmp_["ci"][1] * 100)) if b else ("%+.2f to %+.2f" % cmp_["ci"])
        print("| %s | %s | %s (%d) | %s (%d) | %s | %s | %.3f | %s |" % (
            metric, roles.get(metric, "-"), fmt(c["mean"], b), c["n"], fmt(t["mean"], b), t["n"], change, ci, cmp_["p"], cmp_["strength"]))

        # One unit driving the result.
        for label, rows in ((args.treatment, t_rows), (args.control, c_rows)):
            weights = [(u, float(r.get("amount") or 0) or v) for u, v, r in rows]
            total = sum(w for _, w in weights)
            if total > 0 and len(weights) > 1:
                u, w = max(weights, key=lambda x: x[1])
                if w / total > 0.3:
                    rest = [v for uu, v, _ in rows if uu != u]
                    s = summarize(rest)
                    checks.append("%s / %s: unit %s holds %.0f%% of the total; without it the %s mean is %s." % (
                        metric, label, u, 100 * w / total, label, fmt(s["mean"], b) if s else "TBD"))
        # Mix between groups.
        for col in ("segment", "channel"):
            if col in mix_done:
                continue  # same units in every metric: report the mix once
            shares = {}
            for label, rows in ((args.treatment, t_rows), (args.control, c_rows)):
                counts = defaultdict(int)
                for _, _, r in rows:
                    if r.get(col):
                        counts[r[col].strip()] += 1
                n = sum(counts.values())
                shares[label] = {k: v / float(n) for k, v in counts.items()} if n else {}
            keys = set(shares[args.treatment]) | set(shares[args.control])
            for k in keys:
                d = shares[args.treatment].get(k, 0) - shares[args.control].get(k, 0)
                if abs(d) >= 0.2 and d > 0:
                    mix_done.add(col)
                    checks.append("%s %s is %+.0f pp more of %s than of %s; groups are not comparable on %s. Read the per-%s split." % (
                        col.capitalize(), k, d * 100, args.treatment, args.control, col, col))
        if args.by:
            seg_lines.append("By %s, %s:" % (args.by, metric))
            segs = sorted({(r.get(args.by) or "").strip() for _, _, r in t_rows + c_rows} - {""})
            for sgm in segs:
                ts = summarize([v for _, v, r in t_rows if (r.get(args.by) or "").strip() == sgm])
                cs = summarize([v for _, v, r in c_rows if (r.get(args.by) or "").strip() == sgm])
                cm = compare(ts, cs)
                if cm:
                    seg_lines.append("- %s: %s (n=%d) vs %s (n=%d), %s" % (sgm, fmt(cs["mean"], b), cs["n"], fmt(ts["mean"], b), ts["n"], cm["strength"]))

    if seg_lines:
        print("\n## Split")
        print("\n".join(seg_lines))
    print("\n## B. Mechanical validity checks")
    if args.design == "before-after":
        checks.append("Before/after design: anything else that changed between the periods also moved the result. List those changes; the read is directional at best.")
    for c in checks or ["No mechanical issue found (still check tracking changes, timing and other changes by judgment)."]:
        print("- " + c)


if __name__ == "__main__":
    main()
