#!/usr/bin/env python3
"""Totals and mechanical checks for a productization delivery map.

Usage:
    python delivery_totals.py delivery_map.csv [--room room.json] [--json]

The CSV has one row per step and customer (see assets/delivery_map_template.csv):
    Customer, Step, Who (role), Our hours, Calendar days, Customer-side work needed,
    Waiting time (days), Source, Label, Charged separately?, Start day, End day
Label is one of PRODUCT, REPEATABLE SERVICE, CUSTOMER-SIDE, CUSTOM.
Start day / End day (days since the deal was signed) are optional; when present
they give the real signed-to-value time, since steps can overlap.

Numbers that are blank or TBD stay TBD and are never filled in. Any total that
includes a row whose Source is ESTIMATE is marked "(includes ESTIMATE)".
--room takes the output of init-room/scripts/read_room.py to pull Deal Size from the
ICP Validation Table by exact customer name.
"""

import argparse
import csv
import json
import sys

LABELS = ["PRODUCT", "REPEATABLE SERVICE", "CUSTOMER-SIDE", "CUSTOM"]
TBD = "TBD"


def num(v):
    v = (v or "").strip().replace(",", "")
    if not v or v.upper() == TBD:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def fmt(x):
    if x is None:
        return TBD
    return ("%.1f" % x).rstrip("0").rstrip(".")


class Total(object):
    """A sum that remembers missing parts and estimates."""

    def __init__(self):
        self.value = 0.0
        self.missing = 0
        self.estimate = False
        self.count = 0

    def add(self, v, estimate):
        self.count += 1
        if v is None:
            self.missing += 1
        else:
            self.value += v
            self.estimate = self.estimate or estimate

    def text(self):
        if self.count == 0:
            return "0"
        if self.missing == self.count:
            return TBD
        t = fmt(self.value)
        notes = []
        if self.missing:
            notes.append("%d step(s) TBD" % self.missing)
        if self.estimate:
            notes.append("includes ESTIMATE")
        return t + (" (%s)" % ", ".join(notes) if notes else "")


def load(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    errors = []
    for i, r in enumerate(rows, start=2):
        r["_line"] = i
        r["_label"] = (r.get("Label") or "").strip().upper()
        r["_est"] = (r.get("Source") or "").strip().upper() == "ESTIMATE" or not (r.get("Source") or "").strip()
        if r["_label"] not in LABELS:
            errors.append("Line %d (%s / %s): Label must be one of %s." % (i, r.get("Customer"), r.get("Step"), ", ".join(LABELS)))
    return rows, errors


def deal_sizes(room_path):
    if not room_path:
        return {}
    with open(room_path) as f:
        room = json.load(f)
    out = {}
    for x in room.get("core_strategy", {}).get("icp_validation", []):
        out[(x.get("Customer / Partner") or "").strip()] = (x.get("Deal Size"), x.get("_row"))
    return out


def analyze(rows, deals):
    customers = []
    for r in rows:
        c = r["Customer"].strip()
        if c not in customers:
            customers.append(c)

    per_customer = []
    for c in customers:
        rs = [r for r in rows if r["Customer"].strip() == c]
        by_label = {l: Total() for l in LABELS}
        total = Total()
        for r in rs:
            h = num(r.get("Our hours"))
            by_label[r["_label"]].add(h, r["_est"])
            total.add(h, r["_est"])
        ends = [num(r.get("End day")) for r in rs]
        if ends and all(e is not None for e in ends):
            days, basis = max(ends), "from Start/End day"
        else:
            d = Total()
            for r in rs:
                d.add(num(r.get("Calendar days")), r["_est"])
            days, basis = None, "sum of steps, assumes no overlap: " + d.text()
        custom = [r for r in rs if r["_label"] == "CUSTOM"]
        uncharged = Total()
        unknown = False
        for r in custom:
            flag = (r.get("Charged separately?") or "").strip().lower()
            if flag == "yes":
                continue
            if flag != "no":
                unknown = True
            uncharged.add(num(r.get("Our hours")), r["_est"])
        deal = deals.get(c)
        per_customer.append({
            "customer": c,
            "hours_by_label": {l: by_label[l].text() for l in LABELS},
            "hours_total": total.text(),
            "signed_to_value_days": fmt(days) if days is not None else basis,
            "deal_size": ("%s (Core Strategy row %s)" % deal) if deal and deal[0] else TBD,
            "uncharged_custom_hours": "0" if not custom else (TBD if unknown else uncharged.text()),
            "uncharged_note": "some CUSTOM steps have 'Charged separately?' blank or TBD" if unknown else "",
        })

    # Top delays: steps by calendar days (per customer row), and who owns the delay.
    delays = []
    for r in rows:
        d = num(r.get("Calendar days"))
        if d is None:
            continue
        wait = num(r.get("Waiting time (days)")) or 0
        side = (r.get("Customer-side work needed") or "").strip()
        if r["_label"] == "CUSTOMER-SIDE" or (side and wait >= d / 2.0):
            owner = "customer"
        else:
            owner = "ours"
        delays.append({"customer": r["Customer"].strip(), "step": r["Step"].strip(), "calendar_days": d,
                       "waiting_days": wait, "delay_owner": owner, "estimate": r["_est"], "line": r["_line"]})
    delays.sort(key=lambda x: -x["calendar_days"])

    # Mechanical challenges.
    hints = []
    steps = {}
    for r in rows:
        steps.setdefault(r["Step"].strip().lower(), []).append(r)
    for name, rs in steps.items():
        labels = {r["_label"] for r in rs}
        if len(labels) > 1:
            hints.append('Step "%s" has different labels across customers (%s); a step that changes is CUSTOM.' % (rs[0]["Step"], ", ".join(sorted(labels))))
        hours = [num(r.get("Our hours")) for r in rs if num(r.get("Our hours")) is not None]
        if len(hours) >= 2 and labels & {"PRODUCT", "REPEATABLE SERVICE"} and max(hours) > 1.5 * max(min(hours), 0.5):
            hints.append('Step "%s" is labeled %s but hours vary %s-%s across customers; check if it is really CUSTOM.' % (
                rs[0]["Step"], "/".join(sorted(labels)), fmt(min(hours)), fmt(max(hours))))
    for r in rows:
        h = num(r.get("Our hours"))
        if r["_label"] == "PRODUCT" and h:
            hints.append('Line %d: "%s" (%s) is labeled PRODUCT but took %s of our hours; product steps should need no people.' % (
                r["_line"], r["Step"], r["Customer"], fmt(h)))
    only_one = [rs[0]["Step"] for rs in steps.values() if len({r["Customer"] for r in rs}) == 1]
    if len(set(r["Customer"] for r in rows)) > 1 and only_one:
        hints.append("Steps seen for only one customer (likely CUSTOM, or missing for the others): " + "; ".join(only_one[:10]))

    return {"customers": per_customer, "top_delays": delays[:3], "all_delays": delays, "hints": hints}


def to_markdown(res):
    out = ["## Hours and calendar days per customer", "",
           "| Customer | " + " | ".join(LABELS) + " | Total hours | Signed to value (days) | Deal size | Uncharged custom hours |",
           "|---" * (len(LABELS) + 5) + "|"]
    for c in res["customers"]:
        out.append("| %s | %s | %s | %s | %s | %s |" % (
            c["customer"], " | ".join(c["hours_by_label"][l] for l in LABELS), c["hours_total"],
            c["signed_to_value_days"], c["deal_size"],
            c["uncharged_custom_hours"] + (" (%s)" % c["uncharged_note"] if c["uncharged_note"] else "")))
    out += ["", "## Top 3 delays (calendar days)", "", "| Customer | Step | Calendar days | Waiting days | Delay is | Source |", "|---|---|---|---|---|---|"]
    for d in res["top_delays"]:
        out.append("| %s | %s | %s | %s | %s | %s |" % (d["customer"], d["step"], fmt(d["calendar_days"]), fmt(d["waiting_days"]),
                                                     d["delay_owner"], "ESTIMATE" if d["estimate"] else "data"))
    out += ["", "Delay owner rule: customer if the step is CUSTOMER-SIDE, or it needs customer-side work and waiting is at least half its days. Review it.",
            "", "## Mechanical challenges"]
    out += ["- " + h for h in res["hints"]] or ["None found."]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--room", help="room.json from read_room.py, for Deal Size")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    rows, errors = load(args.csv)
    if errors:
        print("Fix the delivery map first:")
        for e in errors:
            print("- " + e)
        sys.exit(1)
    res = analyze(rows, deal_sizes(args.room))
    print(json.dumps(res, indent=2) if args.json else to_markdown(res))


if __name__ == "__main__":
    main()
