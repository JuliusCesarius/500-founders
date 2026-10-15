#!/usr/bin/env python3
"""Sample size, test window and read-out date for a conversion experiment.

Usage:
    python sample_size.py --baseline 0.12 --target 0.18 [--weekly-volume 40] \
        [--design control|before-after] [--launch 2026-10-26] [--program-start 2026-10-19]
    python sample_size.py --units 5 --design before-after     # small, per-account tests

--baseline / --target: rates as fractions (0.12) or percents ("12%").
--weekly-volume: units entering the test per week (both arms together for a
control design), taken from the KPIs tab. Omit it if unknown: days stay TBD.

Two reads are reported:
- directional: 80% power, alpha 0.20 (two-sided). Enough to decide whether to iterate.
- confident:   80% power, alpha 0.05 (two-sided). Enough to call it.
For a before/after design the same n is needed in each period, and the read is
weaker (other changes between periods); the output says so. Fewer than 30 units
is never proof: the output labels it anecdotal.
The read-out date must fall inside the 12-week program (program start + 84 days).
"""

import argparse
import datetime as dt
import math

Z = {"0.20": 1.2816, "0.05": 1.96}
Z_POWER = 0.8416


def rate(v):
    if v is None:
        return None
    s = str(v).strip()
    x = float(s.rstrip("%"))
    return x / 100.0 if s.endswith("%") or x > 1 else x


def n_per_group(p1, p2, z_alpha):
    pbar = (p1 + p2) / 2.0
    num = (z_alpha * math.sqrt(2 * pbar * (1 - pbar)) + Z_POWER * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return int(math.ceil(num / (p1 - p2) ** 2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline")
    ap.add_argument("--target")
    ap.add_argument("--weekly-volume", type=float)
    ap.add_argument("--units", type=int, help="fixed number of units available (accounts, pilots)")
    ap.add_argument("--design", choices=["control", "before-after"], default="control")
    ap.add_argument("--launch")
    ap.add_argument("--program-start")
    args = ap.parse_args()

    p1, p2 = rate(args.baseline), rate(args.target)
    lines = []
    reads = {}
    if p1 is None or p2 is None:
        lines.append("Baseline or target is TBD: sample size is TBD. Get the baseline first.")
    elif p1 == p2:
        lines.append("Baseline equals target: nothing to detect.")
    else:
        for name, a in (("directional", "0.20"), ("confident", "0.05")):
            n = n_per_group(p1, p2, Z[a])
            total = n * 2
            days = None
            if args.weekly_volume:
                days = int(math.ceil(total / args.weekly_volume * 7))
            reads[name] = (n, total, days)
            lines.append("%s read: %d per %s (%d total)%s." % (
                name.capitalize(), n, "group" if args.design == "control" else "period", total,
                ", about %d days at %g units/week" % (days, args.weekly_volume) if days else ", days TBD (weekly volume unknown)"))
        lines.append("Detecting %.1f%% -> %.1f%% (%+.1f pp)." % (p1 * 100, p2 * 100, (p2 - p1) * 100))
        if args.design == "before-after":
            lines.append("Before/after: anything else that changed between periods also moves the result. Hold sender, timing, segment and price constant, and log other changes.")
    if args.units is not None:
        if args.units < 30:
            lines.append("Only %d units: any result is anecdotal. Use it as a directional signal plus qualitative evidence, never as proof." % args.units)
        if reads:
            need = reads["directional"][0] * (2 if args.design == "control" else 1)
            if args.units < need:
                lines.append("%d units is below the %d a directional read needs." % (args.units, need))

    if args.launch:
        launch = dt.datetime.strptime(args.launch, "%Y-%m-%d").date()
        end = None
        if args.program_start:
            end = dt.datetime.strptime(args.program_start, "%Y-%m-%d").date() + dt.timedelta(days=84)
        # Prefer the confident read if it ends inside the program, else the directional one.
        days, chosen = None, None
        for name in ("confident", "directional"):
            d = reads.get(name, (None, None, None))[2]
            if d is None:
                continue
            days, chosen = d, name
            if end is None or launch + dt.timedelta(days=d) <= end:
                break
        if days is not None:
            readout = launch + dt.timedelta(days=days)
            lines.append("Read-out (%s): %s." % (chosen, readout.isoformat()))
        else:
            readout = None
            lines.append("Read-out date: TBD until the window is known.")
        if args.program_start:
            start = dt.datetime.strptime(args.program_start, "%Y-%m-%d").date()
            end = start + dt.timedelta(days=84)
            lines.append("Program week 12 ends %s." % end.isoformat())
            if readout and readout > end:
                lines.append("The read-out falls after the program: shrink the scope, raise the volume, or accept a directional read.")
            if launch < start:
                lines.append("Launch is before the program start date.")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
