#!/usr/bin/env python3
"""Add rows or fill empty cells in a Growth Room, without ever overwriting data.

Usage:
    python room_write.py plan.json "<Company>_Growth Room.xlsx"            # dry run: print exact cells
    python room_write.py plan.json "<Company>_Growth Room.xlsx" --apply    # write (after founder OK)

plan.json:
    {
      "append": [
        {"tab": "Impact Map", "rows": [{"Goal (KR#)": "KR2", "Impact ID": "IM-01", ...}]},
        {"tab": "Experiments Engine", "rows": [{"Experiment Name": "...", "Hypothesis": "...", ...}]}
      ],
      "fill": [
        {"tab": "Experiments Engine", "row": 3, "values": {"KR #": "KR2", "Impact ID": "IM-01"}}
      ],
      "update": [
        {"tab": "Experiments Engine", "row": 3, "values": {"Impact": 6, "Confidence": 3, "Ease": 8},
         "reason": "P6 rescoring"}
      ]
    }

Rules enforced here, not left to the agent:
- append uses the first unused rows of the tab (pre-formatted slots first).
- fill only writes cells that are empty; a non-empty cell is reported as a
  conflict and left untouched.
- formula columns (ICE Score, Priority Tier, ...) are never written with values;
  appended rows get the formula if the slot has none.
- update overwrites named cells only, shows old -> new for each, and is only
  for cells a skill's brief explicitly says to change (ICE inputs, Status,
  Decision, Next Step, Last Check-in, Solved?, Impact Map Status/Current value).
  Every update block needs a "reason". It never touches formula columns.
- values must match the tab's dropdown options; unknown headers are errors.

Dry run also prints "sheets_updates": A1 ranges and values ready for a Google
Sheets connector, so the same plan can be applied to a live sheet.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from openpyxl import load_workbook
    from openpyxl.styles import PatternFill
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("openpyxl is required: pip install openpyxl")

import room_schema as S

INPUT_FILL = PatternFill("solid", fgColor="FFF9C4")


def s(v):
    return "" if v is None else str(v).strip()


def empty(v):
    return s(v) == ""


def coerce(header, value):
    """Numbers stay numbers; dates as YYYY-MM-DD stay strings (Sheets parses them)."""
    if header in ("Impact", "Confidence", "Ease") and isinstance(value, str) and value.isdigit():
        return int(value)
    return value


class Writer(object):
    def __init__(self, path):
        self.path = path
        self.wb = load_workbook(path)
        self.cells = []      # (tab, coord, old, new)
        self.conflicts = []  # (tab, coord, existing, wanted)
        self.errors = []
        self.created = []   # optional tabs created by this plan
        self.paste = {}      # tab -> (ordered headers, [row dicts]) for copy-paste output

    def headers(self, ws, header_row):
        return {s(c.value): c.column for c in ws[header_row] if s(c.value)}

    def check_value(self, tab, header, value):
        opts = S.DROPDOWNS.get(tab, {}).get(header)
        if opts and not empty(value) and s(value) not in opts:
            self.errors.append('%s / %s: "%s" is not a dropdown option (%s).' % (tab, header, value, ", ".join(opts)))
        if header in S.FORMULA_HEADERS.get(tab, ()):
            self.errors.append("%s / %s is a formula column; leave it out of the plan." % (tab, header))

    def used(self, ws, r, cols):
        return any(not empty(ws.cell(row=r, column=c).value) for c in cols)

    def set(self, ws, r, c, value):
        cell = ws.cell(row=r, column=c)
        self.cells.append((ws.title, cell.coordinate, cell.value, value))

    def append(self, tab, rows):
        if tab not in S.WRITABLE_TABS:
            self.errors.append("Tab %s does not accept appended rows." % tab)
            return
        if tab not in self.wb.sheetnames:
            if tab not in S.OPTIONAL_TABS:
                self.errors.append("Tab %s is missing; run growth:init-room Mode B first." % tab)
                return
            from build_growth_room import build_optional_tab, standalone_dropdown
            build_optional_tab(self.wb.create_sheet(tab), standalone_dropdown)
            self.created.append(tab)
        ws = self.wb[tab]
        header_row, first, keys = S.WRITABLE_TABS[tab]
        hdr = self.headers(ws, header_row)
        key_cols = [hdr[k] for k in keys if k in hdr]
        uniq = S.UNIQUE_HEADERS.get(tab)
        seen = set()
        if uniq in hdr:
            for rr in range(first, ws.max_row + 1):
                v = s(ws.cell(row=rr, column=hdr[uniq]).value).lower()
                if v:
                    seen.add(v)
        ordered = [h for h, _ in sorted(hdr.items(), key=lambda x: x[1])]
        self.paste.setdefault(tab, (ordered, []))
        r = first
        for row in rows:
            if uniq and s(row.get(uniq)).lower() in seen:
                self.conflicts.append((tab, uniq, row.get(uniq), "row skipped: %s already exists" % uniq))
                continue
            if uniq and s(row.get(uniq)):
                seen.add(s(row.get(uniq)).lower())
            for h in row:
                if h not in hdr:
                    self.errors.append('%s: unknown column "%s".' % (tab, h))
            for h, v in row.items():
                self.check_value(tab, h, v)
            while self.used(ws, r, key_cols):
                r += 1
            self.paste[tab][1].append(dict(row, **{"#": row.get("#") or s(ws.cell(row=r, column=hdr["#"]).value) or r - first + 1}) if "#" in hdr else row)
            for h, v in row.items():
                if h not in hdr or empty(v) or h in S.FORMULA_HEADERS.get(tab, ()):
                    continue
                c = hdr[h]
                existing = ws.cell(row=r, column=c).value
                if not empty(existing) and h != "#":
                    self.conflicts.append((tab, ws.cell(row=r, column=c).coordinate, existing, v))
                    continue
                if h == "#" and not empty(existing):
                    continue
                self.set(ws, r, c, coerce(h, v))
            if tab == "Experiments Engine":
                if "#" in hdr and empty(ws.cell(row=r, column=hdr["#"]).value):
                    self.set(ws, r, hdr["#"], r - first + 1)
                for h, formula in S.experiment_formulas(r).items():
                    if h in hdr and empty(ws.cell(row=r, column=hdr[h]).value):
                        self.set(ws, r, hdr[h], formula)
            r += 1

    def fill(self, tab, r, values):
        if tab not in self.wb.sheetnames:
            self.errors.append("Tab %s is missing." % tab)
            return
        ws = self.wb[tab]
        header_row = S.WRITABLE_TABS.get(tab, (1, 2, ()))[0]
        hdr = self.headers(ws, header_row)
        for h, v in values.items():
            if h not in hdr:
                self.errors.append('%s: unknown column "%s".' % (tab, h))
                continue
            self.check_value(tab, h, v)
            cell = ws.cell(row=r, column=hdr[h])
            if not empty(cell.value):
                if s(cell.value) != s(v):
                    self.conflicts.append((tab, cell.coordinate, cell.value, v))
                continue
            self.set(ws, r, hdr[h], coerce(h, v))

    def update(self, tab, r, values, reason):
        if not reason:
            self.errors.append("%s row %d: update blocks need a reason." % (tab, r))
            return
        if tab not in self.wb.sheetnames:
            self.errors.append("Tab %s is missing." % tab)
            return
        ws = self.wb[tab]
        header_row = S.WRITABLE_TABS.get(tab, (1, 2, ()))[0]
        hdr = self.headers(ws, header_row)
        for h, v in values.items():
            if h not in hdr:
                self.errors.append('%s: unknown column "%s".' % (tab, h))
                continue
            self.check_value(tab, h, v)
            cell = ws.cell(row=r, column=hdr[h])
            if s(cell.value) == s(v):
                continue
            self.set(ws, r, hdr[h], coerce(h, v))

    def apply(self):
        for tab, coord, _, new in self.cells:
            cell = self.wb[tab][coord]
            cell.value = new
            if not (isinstance(new, str) and new.startswith("=")):
                cell.fill = INPUT_FILL
        self.wb.save(self.path)

    def sheets_updates(self):
        """Group planned cells into one range per tab row for a Sheets connector."""
        by_row = {}
        for tab, coord, _, new in self.cells:
            col = "".join(ch for ch in coord if ch.isalpha())
            row = int("".join(ch for ch in coord if ch.isdigit()))
            by_row.setdefault((tab, row), {})[col] = new
        out = []
        for (tab, row), cols in sorted(by_row.items()):
            idx = sorted(cols, key=lambda c: (len(c), c))
            first, last = idx[0], idx[-1]
            n1, n2 = col_num(first), col_num(last)
            values = []
            for n in range(n1, n2 + 1):
                values.append(cols.get(get_column_letter(n), None))
            out.append({"range": "'%s'!%s%d:%s%d" % (tab, first, row, last, row), "values": [values],
                        "note": "None = leave the cell as it is (do not send an empty string)"})
        return out


def col_num(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("xlsx")
    ap.add_argument("--apply", action="store_true", help="Write the cells. Only after the founder approved the dry run.")
    args = ap.parse_args()
    with open(args.plan) as f:
        plan = json.load(f)
    w = Writer(args.xlsx)
    for block in plan.get("append", []):
        w.append(block["tab"], block.get("rows", []))
    for block in plan.get("fill", []):
        w.fill(block["tab"], int(block["row"]), block.get("values", {}))
    for block in plan.get("update", []):
        w.update(block["tab"], int(block["row"]), block.get("values", {}), block.get("reason"))

    for tab in w.created:
        print("## New tab: %s (optional tab missing from this room; it will be created with its header)." % tab)
        print("   For a live Google Sheet: add a tab named \"%s\" with this header row first: %s\n" % (
            tab, " | ".join(S.OPTIONAL_TAB_COLUMNS[tab])))
    print("## Planned cells (%d)" % len(w.cells))
    for tab, coord, old, new in w.cells:
        print("- %s!%s: %s -> %s" % (tab, coord, "(empty)" if empty(old) else s(old), s(new)))
    if w.conflicts:
        print("\n## Conflicts: not written, cell already has data (%d)" % len(w.conflicts))
        for tab, coord, old, new in w.conflicts:
            print("- %s!%s has \"%s\"; plan wanted \"%s\"" % (tab, coord, s(old), s(new)))
    if w.errors:
        print("\n## Errors (%d): fix the plan, nothing was written" % len(w.errors))
        for e in w.errors:
            print("- " + e)
        sys.exit(1)
    for tab, (headers, rows) in w.paste.items():
        if not rows:
            continue
        print("\n## Paste-ready rows for %s (tab-separated, every column in sheet order)" % tab)
        print("\t".join(headers))
        for row in rows:
            print("\t".join("" if h in S.FORMULA_HEADERS.get(tab, ()) else s(row.get(h)).replace("\t", " ").replace("\n", " ")
                            for h in headers))
    if args.apply:
        w.apply()
        print("\nApplied %d cells to %s" % (len(w.cells), args.xlsx))
    else:
        print("\n## sheets_updates (for a Google Sheets connector)")
        print(json.dumps(w.sheets_updates(), indent=2, default=str))
        print("\nDry run only. Re-run with --apply after the founder says OK.")


if __name__ == "__main__":
    main()
