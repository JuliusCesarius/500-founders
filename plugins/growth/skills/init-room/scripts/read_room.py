#!/usr/bin/env python3
"""Read a Growth Room workbook (.xlsx) into one JSON document.

Usage:
    python read_room.py "ExampleCo_Growth Room.xlsx" [--today YYYY-MM-DD] [--kr KR2] [--out room.json]

Every growth skill starts here instead of parsing the sheet by hand. Each
record carries its sheet row so answers and writes can cite "Tab row N".
Values are the cached cell values (what Google Sheets or Excel last showed);
a freshly built file has no cached values for formula cells, so derived fields
like funnel conversion are recomputed here.

The output starts with "structure_problems" from the validator. If it is not
empty, the sheet does not match the schema: the calling skill should stop and
ask the founder to run growth:init-room (Mode B) first.

--kr adds a "goal" block for that KR: its row, baseline status and the
Impact Map rows already written for it.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("openpyxl is required: pip install openpyxl")

import room_schema as S
from validate_growth_room import Validator, find_row, is_num, kr_id, program_week, s, to_date


def clean(v):
    if isinstance(v, (dt.datetime, dt.date)):
        return v.isoformat()[:10]
    if isinstance(v, str):
        v = v.strip()
        return v if v else None
    return v


def table(ws, header_row, first_row, key_headers, max_rows=500, stop=None):
    """Rows under header_row where any key header is filled. Stops at a row whose
    column A starts with `stop` (the next section title on Core Strategy)."""
    headers = [s(c.value) for c in ws[header_row]]
    rows = []
    for r in range(first_row, min(ws.max_row, first_row + max_rows) + 1):
        if stop and s(ws.cell(row=r, column=1).value).startswith(stop):
            break
        rec = {h: clean(ws.cell(row=r, column=i + 1).value) for i, h in enumerate(headers) if h}
        if not any(rec.get(k) for k in key_headers):
            continue
        rec["_row"] = r
        rows.append(rec)
    return rows


def baseline_status(v):
    if is_num(v):
        return "number"
    if s(v).upper() in ("", S.TBD):
        return "TBD"
    if "historical" in s(v).lower():
        return "historical reference"
    return "text"


class Reader(object):
    def __init__(self, path, today):
        self.path = path
        self.today = today
        self.wb = load_workbook(path, data_only=True)

    def ws(self, name):
        return self.wb[name] if name in self.wb.sheetnames else None

    def core(self):
        ws = self.ws("Core Strategy")
        out = {"positioning": {}, "icps": [], "icp_validation": [], "channels": [], "funnel": {}}
        if ws is None:
            return out
        r = find_row(ws, S.SECTION_POSITIONING)
        if r:
            for i, (label, key) in enumerate(S.POSITIONING_FIELDS):
                out["positioning"][key] = clean(ws.cell(row=r + 1 + i, column=2).value)
        r = find_row(ws, S.SECTION_ICP)
        if r:
            for j, label in enumerate(S.ICP_LABELS):
                icp = {"label": label, "column": get_column_letter(2 + j)}
                for i, (_, key, _) in enumerate(S.ICP_FIELDS):
                    icp[key] = clean(ws.cell(row=r + 2 + i, column=2 + j).value)
                    icp["_row_" + key] = r + 2 + i
                if icp.get("icp"):
                    out["icps"].append(icp)
        r = find_row(ws, S.SECTION_ICP_VALIDATION)
        if r:
            out["icp_validation"] = table(ws, r + 1, r + 2, ("Customer / Partner",), stop=S.SECTION_GROWTH_ENGINE)
        r = find_row(ws, S.SECTION_GROWTH_ENGINE)
        if r:
            out["channels"] = table(ws, r + 1, r + 2, ("Channel",), stop=S.SECTION_FUNNEL)
        r = find_row(ws, S.SECTION_FUNNEL)
        if r:
            title = s(ws.cell(row=r, column=1).value)
            m = re.search(r"Cohort:\s*(.*?)\s*\|\s*Observation window:\s*(.*)$", title)
            stages = []
            prev = None
            for x in table(ws, r + 1, r + 2, ("Stage (name + definition)",), max_rows=50):
                vol = x.get("Volume")
                conv = None
                if is_num(vol) and is_num(prev) and prev:
                    conv = round(float(vol) / prev, 4)
                stages.append({
                    "_row": x["_row"], "stage": x.get("Stage (name + definition)"), "volume": vol,
                    "conversion": conv, "target": x.get("Target %"), "notes": x.get("Notes (why it is happening)"),
                })
                prev = vol
            out["funnel"] = {"_row": r, "cohort": m.group(1) if m else None,
                             "window": m.group(2) if m else None, "stages": stages}
        return out

    def krs(self):
        ws = self.ws("Founder Console")
        if ws is None:
            return []
        out = []
        for x in table(ws, 2, S.CONSOLE_FIRST_ROW, ("Key Result (KR1, KR2...)",), max_rows=60):
            kr = s(x["Key Result (KR1, KR2...)"])
            obj = s(x.get("Objective (O1, O2...)"))
            mo = re.match(r"\s*(O\s*\d+)", obj, re.I)
            x["kr_id"] = kr_id(kr) if re.match(r"\s*KR\s*\d+", kr, re.I) else None
            x["objective_id"] = mo.group(1).replace(" ", "").upper() if mo else None
            x["baseline_status"] = baseline_status(x.get("Baseline (W0)"))
            out.append(x)
        return out

    def bottlenecks(self, start):
        ws = self.ws("Bottlenecks")
        if ws is None:
            return {"current_week": None, "rows": []}
        week = program_week(start, self.today)
        rows = table(ws, 1, 2, ("Biggest Bottleneck",), max_rows=60)
        return {"current_week": week, "rows": rows}

    def kpis(self):
        ws = self.ws("KPIs")
        if ws is None:
            return []
        labels = {}
        for k in range(S.KPI_PERIODS):
            col = S.KPI_FIRST_PERIOD_COL + k
            labels[col] = {"period": k + 1, "start": clean(ws.cell(row=2, column=col).value),
                           "label": clean(ws.cell(row=6, column=col).value)}
        out = []
        sections = []
        for title, key, limit in S.KPI_SECTIONS:
            r = find_row(ws, title.split(" (")[0])
            if r:
                sections.append((r, key))
        sections.sort()
        bounds = [r for r, _ in sections] + [ws.max_row + 1]
        for i, (r, key) in enumerate(sections):
            for rr in range(r + 1, bounds[i + 1]):
                name = s(ws.cell(row=rr, column=1).value)
                if not name:
                    continue
                definition = s(ws.cell(row=rr, column=2).value)
                hist = None
                if S.HISTORICAL_PREFIX.strip() in definition:
                    hist = definition.split(S.HISTORICAL_PREFIX.strip(), 1)[1].strip(" :")
                last = None
                series = {}
                for col in range(S.KPI_FIRST_PERIOD_COL, S.KPI_FIRST_PERIOD_COL + S.KPI_PERIODS):
                    v = ws.cell(row=rr, column=col).value
                    if is_num(v):
                        series[str(labels[col]["period"])] = v
                        last = dict(labels[col], value=v, cell="%s%d" % (get_column_letter(col), rr))
                out.append({
                    "_row": rr, "section": key, "name": name,
                    "north_star": name.startswith(S.NORTH_STAR_PREFIX.strip()),
                    "definition": definition or None, "historical_reference": hist, "last_actual": last,
                    "actuals": series,
                })
        return out

    def run(self, kr=None):
        start = None
        st = self.ws("Settings")
        if st is not None:
            start = to_date(st["B2"].value)
        rep = Validator(self.path, self.today).run()
        doc = {
            "file": os.path.basename(self.path),
            "read_on": self.today.isoformat(),
            "structure_problems": rep.structure,
            "settings": {"start_date": start.isoformat() if start else None,
                         "interval": clean(st["B3"].value) if st is not None else None},
            "core_strategy": self.core(),
            "krs": self.krs(),
            "bottlenecks": self.bottlenecks(start),
            "kpis": self.kpis(),
        }
        ws = self.ws("KPI Directory")
        doc["kpi_directory"] = [
            {k: x.get(k) for k in ("_row", "Category", "Metric", "Description", "Type")}
            for x in (table(ws, 2, 3, ("Metric",)) if ws is not None else [])
        ]
        ws = self.ws("Experiments Engine")
        doc["experiments"] = table(ws, 2, S.EXPERIMENT_FIRST_ROW, S.EXPERIMENT_KEY_HEADERS) if ws is not None else []
        ws = self.ws("Impact Map")
        im_rows = table(ws, 1, 2, ("Goal (KR#)", "Impact ID")) if ws is not None else []
        nums = [int(m.group(1)) for x in im_rows for m in [re.match(r"IM-(\d+)$", s(x.get("Impact ID")))] if m]
        doc["impact_map"] = {
            "rows": im_rows,
            "next_id": "%s%02d" % (S.IMPACT_ID_PREFIX, (max(nums) if nums else 0) + 1),
        }
        ws = self.ws("Feedback Log")
        fb = table(ws, 1, 2, ("FB ID",)) if ws is not None else []
        fb_nums = [int(m.group(1)) for x in fb for m in [re.match(r"FB-(\d+)$", s(x.get("FB ID")))] if m]
        doc["feedback_log"] = {"present": ws is not None, "rows": fb,
                               "next_id": "%s%03d" % (S.FEEDBACK_ID_PREFIX, (max(fb_nums) if fb_nums else 0) + 1)}
        ws = self.ws("Tracking Plan")
        doc["tracking_plan"] = {"present": ws is not None, "rows": table(ws, 1, 2, ("Event name",)) if ws is not None else []}
        fc = self.ws("Financial Control")
        if fc is not None:
            rt = find_row(fc, S.RUNWAY_TITLE)
            doc["runway"] = {label: clean(fc.cell(row=rt + 1 + i, column=2).value)
                             for i, label in enumerate(S.RUNWAY_ROWS)} if rt else {}
        if kr:
            want = kr_id(kr)
            match = [x for x in doc["krs"] if x["kr_id"] == want]
            doc["goal"] = {
                "requested": kr,
                "found": bool(match),
                "kr": match[0] if match else None,
                "existing_impacts": [x for x in im_rows if kr_id(x.get("Goal (KR#)")) == want],
                "linked_experiments": [x for x in doc["experiments"] if kr_id(x.get("KR #")) == want],
            }
        return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx")
    ap.add_argument("--today")
    ap.add_argument("--kr", help="KR id to focus on, e.g. KR2")
    ap.add_argument("--out", help="Write JSON here instead of stdout")
    args = ap.parse_args()
    today = to_date(args.today) if args.today else dt.date.today()
    doc = Reader(args.xlsx, today).run(kr=args.kr)
    text = json.dumps(doc, indent=2, default=str)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text)
        print("Wrote %s" % args.out)
    else:
        print(text)


if __name__ == "__main__":
    main()
