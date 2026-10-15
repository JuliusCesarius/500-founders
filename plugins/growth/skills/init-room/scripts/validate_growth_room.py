#!/usr/bin/env python3
"""Deterministic checks for a Growth Room workbook (.xlsx).

Usage:
    python validate_growth_room.py "ExampleCo_Growth Room.xlsx" [--today 2026-10-15] [--json]

Covers what code can decide: structure (tabs, headers, formulas, error values,
dropdowns), completeness per tab, and the mechanical quality checks (metric
limits, historical figures in weekly cells, live experiments sharing a target
metric, stale check-ins). Judgment calls (outputs vs outcomes, whether an
experiment really attacks the bottleneck) stay with the agent; this script
flags candidates for them under "hints".

For a Google Sheet, export it as .xlsx first (Drive download / File > Download).
Read-only: it never writes to the workbook.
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
    from openpyxl.utils import get_column_letter, range_boundaries
except ImportError:
    sys.exit("openpyxl is required: pip install openpyxl")

import room_schema as S

COMPLETE, PARTIAL, EMPTY = "Complete", "Partial", "Empty"


def s(v):
    return "" if v is None else str(v).strip()


def is_blank(v):
    return s(v) == ""


def is_tbd(v):
    return s(v).upper() == S.TBD


def filled(v):
    return not is_blank(v) and not is_tbd(v)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def norm(text):
    text = re.sub(r"\(.*?\)", "", s(text).replace(S.NORTH_STAR_PREFIX.strip(), ""))
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()


def kr_id(text):
    """'KR2. Demos held per week' -> 'KR2'; falls back to the normalized text."""
    m = re.match(r"\s*(KR\s*\d+)", s(text), re.I)
    return m.group(1).replace(" ", "").upper() if m else s(text).upper()


def to_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    try:
        return dt.datetime.strptime(s(v)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


class Report(object):
    def __init__(self):
        self.structure = []   # {tab, cell, problem}
        self.tabs = {}        # tab -> {status, issues: []}
        self.quality = []     # {tab, cell, problem}
        self.hints = []       # candidates for agent judgment

    def struct(self, tab, cell, problem):
        self.structure.append({"tab": tab, "cell": cell, "problem": problem})

    def qual(self, tab, cell, problem):
        self.quality.append({"tab": tab, "cell": cell, "problem": problem})

    def tab(self, tab, status, issues):
        self.tabs[tab] = {"status": status, "issues": issues}


def status_from(checks, any_data):
    if not any_data:
        return EMPTY
    return COMPLETE if all(ok for ok, _ in checks) else PARTIAL


def header_check(rep, ws, row, expected, start_col=1):
    for i, exp in enumerate(expected):
        cell = ws.cell(row=row, column=start_col + i)
        if s(cell.value) != exp:
            rep.struct(ws.title, cell.coordinate, 'Expected header "%s", found "%s".' % (exp, s(cell.value)))


def find_row(ws, prefix, col=1):
    for row in ws.iter_rows(min_col=col, max_col=col):
        c = row[0]
        if s(c.value).startswith(prefix):
            return c.row
    return None


def expect_formula(rep, ws, coord, label):
    v = ws[coord].value
    if not (isinstance(v, str) and v.startswith("=")):
        rep.struct(ws.title, coord, "%s should be a formula; found a typed value (%s)." % (label, s(v) or "blank"))


def validations_cover(ws):
    covered = set()
    for dv in ws.data_validations.dataValidation:
        if dv.type != "list":
            continue
        for rng in str(dv.sqref).split():
            c1, r1, c2, r2 = range_boundaries(rng)
            for c in range(c1, c2 + 1):
                covered.add(c)
    return covered


def program_week(start, today):
    if not start:
        return None
    return (today - start).days // 7 + 1


class Validator(object):
    def __init__(self, path, today):
        self.wb = load_workbook(path)                     # formulas
        self.vals = load_workbook(path, data_only=True)   # cached values (if exported from Sheets/Excel)
        self.today = today
        self.rep = Report()
        self.kpi_metrics = []    # (row, name)
        self.kr_metrics = []     # (row, metric text, kr text)
        self.exp_targets = []    # (row, target, status, name)
        self.exp_links = []      # (row, name, kr, impact_id)
        self.impact_ids = set()
        self.bottleneck_now = None

    def ws(self, name):
        return self.wb[name] if name in self.wb.sheetnames else None

    def run(self):
        names = self.wb.sheetnames
        for i, tab in enumerate(S.TAB_ORDER):
            if tab not in names:
                self.rep.struct(tab, "-", "Tab is missing (or renamed).")
            elif names.index(tab) != i:
                self.rep.struct(tab, "-", "Tab is at position %d, expected %d." % (names.index(tab) + 1, i + 1))
        for opt in S.OPTIONAL_TABS:
            if opt not in names:
                self.rep.hints.append('Optional tab "%s" is missing; the skill that uses it can create it.' % opt)
            else:
                header_check(self.rep, self.wb[opt], 1, S.OPTIONAL_TAB_COLUMNS[opt])
        for extra in names:
            if extra not in S.ALL_TABS:
                self.rep.struct(extra, "-", "Tab is not part of the Growth Room schema (fine if intentional).")
        self.error_values()
        self.settings_start = self.settings()
        for tab, fn in [
            ("Core Strategy", self.core),
            ("Founder Console", self.console),
            ("Bottlenecks", self.bottlenecks),
            ("KPI Directory", self.directory),
            ("KPIs", self.kpis),
            ("Experiments Engine", self.experiments),
            ("Financial Control", self.finance),
            ("KPIs with % change", self.pct_tab),
            ("Impact Map", self.impact_map),
        ]:
            if self.ws(tab) is not None:
                fn(self.ws(tab))
        self.cross_checks()
        return self.rep

    # ---- structure ------------------------------------------------------

    def error_values(self):
        for ws in self.vals.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.strip() in S.ERROR_LITERALS:
                        if ws.title == "KPIs with % change" and c.column == 2 and c.value.strip() == "#NAME?":
                            self.rep.struct(ws.title, c.coordinate, "#NAME? on SPARKLINE: expected in Excel, should work in Google Sheets.")
                            continue
                        self.rep.struct(ws.title, c.coordinate, "Formula error %s." % c.value.strip())

    def settings(self):
        ws = self.ws("Settings")
        if ws is None:
            return None
        header_check(self.rep, ws, 1, ["Setting", "Value"])
        for i, (label, key, _) in enumerate(S.SETTINGS_ROWS):
            r = i + 2
            if s(ws.cell(row=r, column=1).value) != label:
                self.rep.struct("Settings", "A%d" % r, 'Expected "%s".' % label)
        start = to_date(ws["B2"].value)
        if start is None:
            self.rep.struct("Settings", "B2", "First period start date is missing or not a date; all KPI dates depend on it.")
        cov = validations_cover(ws)
        if 2 not in cov:
            self.rep.struct("Settings", "B3:B4", "Dropdowns for interval and header dates are missing.")
        return start

    # ---- tabs -----------------------------------------------------------

    def core(self, ws):
        rep = self.rep
        checks = []
        any_data = False
        r = find_row(ws, S.SECTION_POSITIONING)
        if r is None:
            rep.struct(ws.title, "A", "Section POSITIONING not found.")
        else:
            for i, (label, _) in enumerate(S.POSITIONING_FIELDS):
                if s(ws.cell(row=r + 1 + i, column=1).value) != label:
                    rep.struct(ws.title, "A%d" % (r + 1 + i), 'Expected "%s".' % label)
            one_liner = ws.cell(row=r + 1, column=2).value
            any_data = any_data or filled(one_liner)
            checks.append((filled(one_liner), "One-liner is empty or TBD (B%d)." % (r + 1)))

        r = find_row(ws, S.SECTION_ICP)
        if r is None:
            rep.struct(ws.title, "A", "Section ICP CLARITY not found.")
        else:
            header_check(rep, ws, r + 1, S.ICP_HEADER)
            icp_a = ws.cell(row=r + 2, column=2).value
            any_data = any_data or filled(icp_a)
            checks.append((filled(icp_a), "ICP A is empty or TBD (B%d)." % (r + 2)))
            for i, (label, _, required) in enumerate(S.ICP_FIELDS):
                rr = r + 2 + i
                if s(ws.cell(row=rr, column=1).value) != label:
                    rep.struct(ws.title, "A%d" % rr, 'Expected "%s".' % label)
                for col in range(2, 5):
                    if required and filled(ws.cell(row=r + 2, column=col).value) and not filled(ws.cell(row=rr, column=col).value):
                        checks.append((False, "%s: %s is empty or TBD (%s%d)." % (
                            S.ICP_LABELS[col - 2], label, get_column_letter(col), rr)))

        r = find_row(ws, S.SECTION_ICP_VALIDATION)
        if r is None:
            rep.struct(ws.title, "A", "Section ICP Validation Table not found.")
        else:
            header_check(rep, ws, r + 1, [c for c, _ in S.ICP_VALIDATION_COLUMNS])
            real = 0
            rr = r + 2
            while not s(ws.cell(row=rr, column=1).value).startswith(S.SECTION_GROWTH_ENGINE) and rr < r + 200:
                if filled(ws.cell(row=rr, column=1).value):
                    real += 1
                rr += 1
            any_data = any_data or real > 0
            checks.append((real > 0, "ICP validation table has no real customer or pilot."))

        r = find_row(ws, S.SECTION_GROWTH_ENGINE)
        if r is None:
            rep.struct(ws.title, "A", "Section GROWTH ENGINE OUTPUT / MONTH not found.")
        else:
            header_check(rep, ws, r + 1, [c for c, _ in S.GROWTH_ENGINE_COLUMNS])
            self.channels = []
            rr = r + 2
            while rr < r + 200 and not s(ws.cell(row=rr, column=1).value).startswith(S.SECTION_FUNNEL):
                name = ws.cell(row=rr, column=1).value
                if filled(name):
                    self.channels.append((rr, s(name), s(ws.cell(row=rr, column=7).value),
                                          ws.cell(row=rr, column=2).value))
                rr += 1

        r = find_row(ws, S.SECTION_FUNNEL)
        if r is None:
            rep.struct(ws.title, "A", "Section FUNNEL MAP not found.")
        else:
            title = s(ws.cell(row=r, column=1).value)
            if "Cohort:" not in title or "Observation window:" not in title or "TBD" in title:
                checks.append((False, "Funnel title row (A%d) must define the cohort and observation window." % r))
            header_check(rep, ws, r + 1, S.FUNNEL_COLUMNS)
            rr = r + 2
            first = True
            while filled(ws.cell(row=rr, column=1).value) or is_tbd(ws.cell(row=rr, column=1).value):
                if not first:
                    expect_formula(rep, ws, "C%d" % rr, "Conversion %")
                expect_formula(rep, ws, "E%d" % rr, "Gap")
                first = False
                rr += 1
        rep.tab(ws.title, status_from(checks, any_data), [m for ok, m in checks if not ok])

    def console(self, ws):
        rep = self.rep
        header_check(rep, ws, 2, S.CONSOLE_COLUMNS)
        for text, c1, _ in S.CONSOLE_BANDS:
            got = s(ws.cell(row=1, column=c1).value)
            exp = text.replace("{company}", "").strip()
            if exp not in got:
                rep.struct(ws.title, "%s1" % get_column_letter(c1), 'Band header should contain "%s".' % exp)
        cov = validations_cover(ws)
        for col, label in ((2, "Focus Area"), (9, "Mentor Review")):
            if col not in cov:
                rep.struct(ws.title, "%s3" % get_column_letter(col), "%s dropdown is missing." % label)
        checks, tbd_baseline = [], []
        any_data = False
        r = S.CONSOLE_FIRST_ROW
        while r < S.CONSOLE_FIRST_ROW + 60:
            kr = ws.cell(row=r, column=4).value
            if is_blank(kr) and is_blank(ws.cell(row=r, column=1).value):
                break
            if not is_blank(kr):
                any_data = True
                label = s(kr)[:40]
                metric, target, owner = (ws.cell(row=r, column=c).value for c in (5, 7, 8))
                if not filled(metric):
                    checks.append((False, "Row %d (%s): metric & unit missing." % (r, label)))
                if not is_num(target):
                    checks.append((False, "Row %d (%s): target is not a number (G%d)." % (r, label, r)))
                if not filled(owner):
                    checks.append((False, "Row %d (%s): owner missing (H%d)." % (r, label, r)))
                if not filled(ws.cell(row=r, column=6).value):
                    tbd_baseline.append("Row %d (%s)" % (r, label))
                fa = s(ws.cell(row=r, column=2).value)
                if fa and fa not in S.FOCUS_AREAS:
                    checks.append((False, 'Row %d: focus area "%s" is not in the list.' % (r, fa)))
                self.kr_metrics.append((r, s(metric), s(kr)))
                expect_formula(rep, ws, "M%d" % r, "Mid-Program Progress Score")
            r += 1
        if r - S.CONSOLE_FIRST_ROW > S.CONSOLE_ROWS:
            rep.qual(ws.title, "-", "More than %d KR rows; the console holds 13." % S.CONSOLE_ROWS)
        issues = [m for ok, m in checks if not ok]
        if tbd_baseline:
            issues.append("KRs with TBD baseline: " + ", ".join(tbd_baseline))
        rep.tab(ws.title, status_from(checks, any_data), issues)

    def bottlenecks(self, ws):
        rep = self.rep
        header_check(rep, ws, 1, S.BOTTLENECK_COLUMNS)
        if 5 not in validations_cover(ws):
            rep.struct(ws.title, "E2", "Solved? dropdown is missing.")
        week = program_week(self.settings_start, self.today)
        any_data = any(filled(ws.cell(row=r, column=2).value) for r in range(2, ws.max_row + 1))
        checks = []
        if week is None:
            checks.append((False, "Cannot tell the current week: Settings!B2 has no start date."))
        elif week < 1:
            checks.append((True, ""))
            rep.hints.append("Program starts %s; no week is current yet." % self.settings_start)
        else:
            r = None
            for rr in range(2, ws.max_row + 1):
                if s(ws.cell(row=rr, column=1).value).lower() == ("week %d" % week):
                    r = rr
            if r is None:
                checks.append((False, "No row for current week %d." % week))
            else:
                b, action = ws.cell(row=r, column=2).value, s(ws.cell(row=r, column=4).value)
                checks.append((filled(b), "This week's row (week %d, B%d) has no bottleneck." % (week, r)))
                has_owner = ":" in action and action.split(":", 1)[0].strip() not in ("", S.TBD)
                checks.append((has_owner, 'Week %d action (D%d) needs "owner: action".' % (week, r)))
                if filled(b):
                    self.bottleneck_now = (r, s(b))
        rep.tab(ws.title, status_from(checks, any_data), [m for ok, m in checks if not ok and m])

    def directory(self, ws):
        rep = self.rep
        if not s(ws["A1"].value).startswith("This is a reference library"):
            rep.struct(ws.title, "A1", "Note row is missing.")
        header_check(rep, ws, 2, S.KPI_DIRECTORY_COLUMNS)
        if 5 not in validations_cover(ws):
            rep.struct(ws.title, "E3", "Type dropdown is missing.")
        n = sum(1 for r in range(3, ws.max_row + 1) if filled(ws.cell(row=r, column=2).value))
        rep.tab(ws.title, COMPLETE if n else EMPTY, [] if n else ["Directory has no metrics."])

    def kpis(self, ws):
        rep = self.rep
        for i, label in enumerate(S.KPI_HEADER_LABELS, start=1):
            if s(ws.cell(row=i, column=1).value) != label:
                rep.struct(ws.title, "A%d" % i, 'Expected "%s".' % label)
        for row in range(1, 8):
            for k in (0, S.KPI_PERIODS - 1):
                expect_formula(rep, ws, "%s%d" % (get_column_letter(S.KPI_FIRST_PERIOD_COL + k), row), "Period header")
        if not s(ws.cell(row=S.KPI_TITLE_ROW, column=1).value).endswith("weekly KPI reporting"):
            rep.struct(ws.title, "A%d" % S.KPI_TITLE_ROW, 'Title should read "[Company] weekly KPI reporting".')

        # Find sections by title, count metrics between them (rows may have been inserted).
        titles = []
        for title, key, limit in S.KPI_SECTIONS:
            r = find_row(ws, title.split(" (")[0])
            if r is None:
                rep.struct(ws.title, "A", 'Section "%s" not found.' % title)
            titles.append((title, key, limit, r))
        bounds = [t[3] for t in titles if t[3]] + [ws.max_row + 1]
        week = program_week(self.settings_start, self.today)
        last_period = (week - 1) if week else None
        checks = []
        any_data = False
        north_stars = 0
        for title, key, limit, r in titles:
            if r is None:
                continue
            end = min(b for b in bounds if b > r)
            rows = [rr for rr in range(r + 1, end) if filled(ws.cell(row=rr, column=1).value)]
            any_data = any_data or bool(rows)
            if len(rows) > limit:
                rep.qual(ws.title, "A%d:A%d" % (r + 1, end - 1), "%s has %d metrics; max is %d." % (title, len(rows), limit))
            for rr in rows:
                name = s(ws.cell(row=rr, column=1).value)
                if name.startswith(S.NORTH_STAR_PREFIX.strip()):
                    north_stars += 1
                self.kpi_metrics.append((rr, name))
                definition = s(ws.cell(row=rr, column=2).value)
                if not definition or is_tbd(definition):
                    checks.append((False, "%s (A%d): definition missing." % (name, rr)))
                for col in range(S.KPI_FIRST_PERIOD_COL, S.KPI_FIRST_PERIOD_COL + S.KPI_PERIODS):
                    v = ws.cell(row=rr, column=col).value
                    if not is_blank(v) and not is_num(v) and not (isinstance(v, str) and v.startswith("=")):
                        coord = "%s%d" % (get_column_letter(col), rr)
                        if "historical" in s(v).lower():
                            rep.qual(ws.title, coord, "Historical reference typed as a weekly actual; move it to the definition (B%d)." % rr)
                        else:
                            rep.qual(ws.title, coord, 'Weekly actual is text ("%s"); actuals must be numbers.' % s(v)[:30])
                if key == "top" and last_period and 1 <= last_period <= S.KPI_PERIODS:
                    col = S.KPI_FIRST_PERIOD_COL + last_period - 1
                    ok = is_num(ws.cell(row=rr, column=col).value)
                    checks.append((ok, "%s: no actual for last week (period %d, %s%d)." % (
                        name, last_period, get_column_letter(col), rr)))
        if any_data and north_stars != 1:
            checks.append((False, "Top Level Metrics should have exactly one [North Star]; found %d." % north_stars))
        rep.tab(ws.title, status_from(checks, any_data), [m for ok, m in checks if not ok])

    def experiments(self, ws):
        rep = self.rep
        col = 1
        for group, cols in S.EXPERIMENT_GROUPS:
            if s(ws.cell(row=1, column=col).value) != group:
                rep.struct(ws.title, "%s1" % get_column_letter(col), 'Group header "%s" missing.' % group)
            col += len(cols)
        header_check(rep, ws, 2, [h for h, _ in S.EXPERIMENT_COLUMNS])
        idx = {h: i + 1 for i, (h, _) in enumerate(S.EXPERIMENT_COLUMNS)}
        cov = validations_cover(ws)
        for h in ("Decision", "Impact", "Confidence", "Ease", "Status", "Result", "Product Work Required?",
                  "Product Status", "Mentor Review", "Product Review"):
            if idx[h] not in cov:
                rep.struct(ws.title, "%s3" % get_column_letter(idx[h]), "%s dropdown is missing." % h)
        checks = []
        any_data = False
        for r in range(3, ws.max_row + 1):
            name = ws.cell(row=r, column=idx["Experiment Name"]).value
            hyp = s(ws.cell(row=r, column=idx["Hypothesis"]).value)
            if is_blank(name) and not hyp:
                continue
            any_data = True
            label = "Row %d (%s)" % (r, s(name)[:30] or "unnamed")
            target = s(ws.cell(row=r, column=idx["Target Metric"]).value)
            owner = ws.cell(row=r, column=idx["Owner"]).value
            status = s(ws.cell(row=r, column=idx["Status"]).value)
            if not hyp or is_tbd(hyp) or not re.search(r"\d", hyp):
                checks.append((False, "%s: hypothesis missing or has no number." % label))
            if not target or is_tbd(target):
                checks.append((False, "%s: target metric missing." % label))
            if not filled(owner):
                checks.append((False, "%s: owner missing." % label))
            expect_formula(rep, ws, "%s%d" % (get_column_letter(idx["ICE Score"]), r), "ICE Score")
            expect_formula(rep, ws, "%s%d" % (get_column_letter(idx["Priority Tier"]), r), "Priority Tier")
            if status == "Live":
                ci = to_date(ws.cell(row=r, column=idx["Last Check-in"]).value)
                if ci is None or (self.today - ci).days > 7:
                    checks.append((False, "%s: Live with no check-in in the last 7 days (%s)." % (
                        label, ci.isoformat() if ci else "none")))
            self.exp_targets.append((r, target, status, s(name)))
            kr = s(ws.cell(row=r, column=idx["KR #"]).value)
            im = s(ws.cell(row=r, column=idx["Impact ID"]).value)
            self.exp_links.append((r, s(name), kr, im))
        rep.tab(ws.title, status_from(checks, any_data), [m for ok, m in checks if not ok])

    def finance(self, ws):
        rep = self.rep
        hr = S.FINANCE_HEADER_ROW
        header_check(rep, ws, hr, ["Metric"] + S.MONTHS)
        for i, label in enumerate(S.FINANCE_ROWS):
            if s(ws.cell(row=hr + 1 + i, column=1).value) != label:
                rep.struct(ws.title, "A%d" % (hr + 1 + i), 'Expected "%s".' % label)
        o, ci, co, net, close = hr + 1, hr + 2, hr + 3, hr + 4, hr + 5
        any_data = False
        for m in range(12):
            col = 2 + m
            L = get_column_letter(col)
            expect_formula(rep, ws, "%s%d" % (L, net), "Net Cash Flow")
            expect_formula(rep, ws, "%s%d" % (L, close), "Closing Cash Balance")
            cin, cout = ws.cell(row=ci, column=col).value, ws.cell(row=co, column=col).value
            if is_num(cin) or is_num(cout):
                any_data = True
            if is_num(cout) and cout > 0:
                rep.qual(ws.title, "%s%d" % (L, co), "Cash out is positive; it must be negative.")
            for coord, v in (("%s%d" % (L, ci), cin), ("%s%d" % (L, co), cout)):
                if isinstance(v, str) and not v.startswith("=") and v.strip():
                    if re.search(r"forecast|projected|budget|plan", v, re.I):
                        rep.qual(ws.title, coord, "Forecast entered as a cash actual.")
                    else:
                        rep.qual(ws.title, coord, 'Cash value is text ("%s"); use a number or leave blank.' % v[:30])
        rt = find_row(ws, S.RUNWAY_TITLE)
        if rt is None:
            rep.struct(ws.title, "A", "Runway Summary not found.")
        else:
            for i, label in enumerate(S.RUNWAY_ROWS):
                if s(ws.cell(row=rt + 1 + i, column=1).value) != label:
                    rep.struct(ws.title, "A%d" % (rt + 1 + i), 'Expected "%s".' % label)
                expect_formula(rep, ws, "B%d" % (rt + 1 + i), label)
        m = re.search(r"Reporting year:\s*(\d{4})", s(ws["A1"].value))
        checks = []
        if m is None:
            checks.append((False, "Instruction row (A1) has no reporting year."))
        else:
            year = int(m.group(1))
            last_closed = dt.date(self.today.year, self.today.month, 1) - dt.timedelta(days=1)
            if last_closed.year == year:
                col = 1 + last_closed.month
                L = get_column_letter(col)
                ok = is_num(ws.cell(row=ci, column=col).value) and is_num(ws.cell(row=co, column=col).value)
                checks.append((ok, "Last closed month (%s) has no cash in/out actuals (%s%d:%s%d)." % (
                    S.MONTHS[last_closed.month - 1], L, ci, L, co)))
            elif last_closed.year > year:
                checks.append((False, "Reporting year %d is over; start the %d table." % (year, last_closed.year)))
        rep.tab(ws.title, status_from(checks, any_data), [m for ok, m in checks if not ok])

    def pct_tab(self, ws):
        if S.PCT_CHANGE_NOTE not in s(ws.cell(row=S.KPI_TITLE_ROW, column=1).value):
            self.rep.struct(ws.title, "A%d" % S.KPI_TITLE_ROW, "Note row is missing.")
        for _, _, _, _, rows in S.kpi_section_rows():
            for r in rows:
                for col in (1, 2, S.KPI_FIRST_PERIOD_COL + 1, S.KPI_FIRST_PERIOD_COL + S.KPI_PERIODS - 1):
                    expect_formula(self.rep, ws, "%s%d" % (get_column_letter(col), r), "Calculated cell")

    def impact_map(self, ws):
        rep = self.rep
        header_check(rep, ws, 1, S.IMPACT_MAP_COLUMNS)
        cov = validations_cover(ws)
        for col, label in ((4, "Actor type"), (9, "Status")):
            if col not in cov:
                rep.struct(ws.title, "%s2" % get_column_letter(col), "%s dropdown is missing." % label)
        krs = {kr_id(k) for _, _, k in self.kr_metrics}
        rows = 0
        for r in range(2, ws.max_row + 1):
            goal, im = s(ws.cell(row=r, column=1).value), s(ws.cell(row=r, column=2).value)
            if not goal and not im:
                continue
            rows += 1
            if not re.match(r"^%s\d{2,}$" % S.IMPACT_ID_PREFIX, im):
                rep.qual(ws.title, "B%d" % r, 'Impact ID "%s" should look like IM-01.' % im)
            elif im in self.impact_ids:
                rep.qual(ws.title, "B%d" % r, "Impact ID %s is used twice." % im)
            self.impact_ids.add(im)
            if kr_id(goal) not in krs:
                rep.qual(ws.title, "A%d" % r, 'Goal "%s" does not match any KR on Founder Console.' % goal)
            at = s(ws.cell(row=r, column=4).value)
            if at and at not in S.ACTOR_TYPES:
                rep.qual(ws.title, "D%d" % r, 'Actor type "%s" is not one of %s.' % (at, ", ".join(S.ACTOR_TYPES)))
        rep.tab(ws.title, COMPLETE if rows else EMPTY, [] if rows else ["No impacts mapped yet (run growth:map-impact)."])

    # ---- cross-tab ------------------------------------------------------

    def cross_checks(self):
        rep = self.rep
        krs = {kr_id(k) for _, _, k in self.kr_metrics}
        for r, name, kr, im in self.exp_links:
            if not kr and not im:
                rep.hints.append("Experiments Engine row %d (%s): no KR # or Impact ID; check if it moves any KR or the bottleneck." % (r, name[:30]))
                continue
            if kr and kr_id(kr) not in krs:
                rep.qual("Experiments Engine", "row %d" % r, 'KR # "%s" does not match any KR on Founder Console.' % kr)
            if im and self.impact_ids and im not in self.impact_ids:
                rep.qual("Experiments Engine", "row %d" % r, "Impact ID %s is not on the Impact Map tab." % im)
        kr_text = [norm(m) + " " + norm(k) for _, m, k in self.kr_metrics]
        exp_text = [norm(t) for _, t, _, _ in self.exp_targets]
        for r, name in self.kpi_metrics:
            n = norm(name)
            if n and not any(n in t for t in kr_text + exp_text):
                rep.hints.append("KPIs A%d (%s): no KR or experiment seems to use it." % (r, name))
        kpi_norm = [norm(n) for _, n in self.kpi_metrics]
        for r, metric, kr in self.kr_metrics:
            m = norm(metric) + " " + norm(kr)
            if not any(k and k in m for k in kpi_norm):
                rep.hints.append("Founder Console row %d (%s): no matching metric on KPIs." % (r, kr[:40]))
        live = {}
        for r, target, status, name in self.exp_targets:
            if status == "Live" and target:
                live.setdefault(norm(target), []).append("row %d (%s)" % (r, name[:30]))
        for target, rows in live.items():
            if len(rows) > 1:
                rep.qual("Experiments Engine", "-", "Live experiments share target metric \"%s\": %s." % (target, ", ".join(rows)))
        for r, name, primary, volume in getattr(self, "channels", []):
            if primary.lower() == "yes":
                used = any(norm(name) in norm(t) for _, t, _, _ in self.exp_targets)
                if not used and not is_num(volume):
                    rep.hints.append("Core Strategy row %d: channel \"%s\" is Primary with no actuals and no experiment found." % (r, name))
        if self.bottleneck_now:
            rep.hints.append("Current bottleneck (Bottlenecks row %d): \"%s\". Check that a non-Done experiment attacks it." % self.bottleneck_now)
        for r, metric, kr in self.kr_metrics:
            if re.search(r"\b(launch|ship|build|release|hire|implement|create|complete|finish|deliver)\w*\b", kr, re.I):
                rep.hints.append("Founder Console row %d: \"%s\" may be an output, not an outcome." % (r, kr[:50]))


def to_markdown(rep, path, today):
    out = ["# Growth Room validation: %s" % os.path.basename(path), "", "Checked on %s." % today.isoformat(), ""]
    out.append("## Structure")
    if rep.structure:
        out += ["| Tab | Cell | Problem |", "|---|---|---|"]
        out += ["| %s | %s | %s |" % (x["tab"], x["cell"], x["problem"]) for x in rep.structure]
    else:
        out.append("No structural problems found.")
    out += ["", "## Completeness", "| Tab | Status | Issues |", "|---|---|---|"]
    for tab in S.TAB_ORDER:
        if tab in rep.tabs:
            t = rep.tabs[tab]
            out.append("| %s | %s | %s |" % (tab, t["status"], "<br>".join(t["issues"]) or "-"))
    out += ["", "## Quality (mechanical)"]
    if rep.quality:
        out += ["| Tab | Cell | Problem |", "|---|---|---|"]
        out += ["| %s | %s | %s |" % (x["tab"], x["cell"], x["problem"]) for x in rep.quality]
    else:
        out.append("No mechanical quality problems found.")
    out += ["", "## Hints for review (need judgment)"]
    out += ["- " + h for h in rep.hints] or ["None."]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx")
    ap.add_argument("--today", help="YYYY-MM-DD; defaults to the system date")
    ap.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")
    args = ap.parse_args()
    today = to_date(args.today) if args.today else dt.date.today()
    rep = Validator(args.xlsx, today).run()
    if args.json:
        print(json.dumps({"structure": rep.structure, "tabs": rep.tabs, "quality": rep.quality, "hints": rep.hints}, indent=2))
    else:
        print(to_markdown(rep, args.xlsx, today))


if __name__ == "__main__":
    main()
