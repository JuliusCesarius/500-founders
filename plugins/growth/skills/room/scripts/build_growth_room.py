#!/usr/bin/env python3
"""Build a Growth Room workbook (.xlsx) from a JSON file of founder answers.

Usage:
    python build_growth_room.py --input room.json --out-dir ./out

Writes "<Company>_Growth Room.xlsx" plus "<Company>_Growth Room.formulas.json",
the list of formula ranges per tab (used to add warning-only protection in
Google Sheets after import). Missing required fields become "TBD". Nothing is
invented: every value comes from the input JSON. See assets/example_input.json
for the input shape.
"""

import argparse
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    sys.exit("openpyxl is required: pip install openpyxl")

import room_schema as S

INPUT_FILL = PatternFill("solid", fgColor="FFF9C4")
FORMULA_FILL = PatternFill("solid", fgColor="E0E0E0")
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
BAND_FILL = PatternFill("solid", fgColor="D9E1F2")
HEADER_FONT = Font(bold=True, color="FFFFFF")
BOLD = Font(bold=True)
TITLE_FONT = Font(bold=True, size=12)
WRAP = Alignment(wrap_text=True, vertical="top")
DATE_FMT = "d mmm"
PCT_FMT = "0.0%"


class Builder(object):
    def __init__(self, data):
        self.data = data
        self.company = (data.get("company") or {}).get("name") or S.TBD
        self.wb = Workbook()
        self.wb.remove(self.wb.active)
        self.formulas = {}
        self.warnings = []

    # ---- cell helpers -------------------------------------------------

    def inp(self, ws, row, col, value=None):
        c = ws.cell(row=row, column=col)
        if value is not None:
            c.value = value
        c.fill = INPUT_FILL
        c.alignment = WRAP
        return c

    def fml(self, ws, row, col, formula, number_format=None):
        c = ws.cell(row=row, column=col, value=formula)
        c.fill = FORMULA_FILL
        if number_format:
            c.number_format = number_format
        self.formulas.setdefault(ws.title, []).append((row, col))
        return c

    def header(self, ws, row, labels, start_col=1):
        for i, label in enumerate(labels):
            c = ws.cell(row=row, column=start_col + i, value=label)
            c.fill = HEADER_FILL
            c.font = HEADER_FONT
            c.alignment = Alignment(wrap_text=True, vertical="center")

    def title(self, ws, row, text, span=1):
        c = ws.cell(row=row, column=1, value=text)
        c.font = TITLE_FONT
        if span > 1:
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=span)
        return c

    def dropdown(self, ws, options, cell_range):
        dv = DataValidation(type="list", formula1='"%s"' % ",".join(options), allow_blank=True)
        dv.error = "Pick a value from the list."
        dv.showErrorMessage = True
        ws.add_data_validation(dv)
        dv.add(cell_range)

    def widths(self, ws, widths):
        for i, w in enumerate(widths):
            ws.column_dimensions[get_column_letter(i + 1)].width = w

    # ---- tabs ---------------------------------------------------------

    def core_strategy(self):
        ws = self.wb.create_sheet("Core Strategy")
        company = self.data.get("company") or {}
        r = 1
        self.title(ws, r, S.SECTION_POSITIONING)
        r += 1
        for label, key in S.POSITIONING_FIELDS:
            ws.cell(row=r, column=1, value=label).font = BOLD
            self.inp(ws, r, 2, req(company.get(key)))
            r += 1

        r += 1
        self.title(ws, r, S.SECTION_ICP)
        r += 1
        self.header(ws, r, S.ICP_HEADER)
        r += 1
        icps = (self.data.get("icps") or [])[:3]
        if len(self.data.get("icps") or []) > 3:
            self.warnings.append("More than 3 ICPs given; only the first 3 were written.")
        for label, key, required in S.ICP_FIELDS:
            ws.cell(row=r, column=1, value=label).font = BOLD
            for j in range(3):
                if j < len(icps):
                    v = req(icps[j].get(key)) if required else opt(icps[j].get(key))
                else:
                    v = S.TBD if (j == 0 and required) else None
                self.inp(ws, r, 2 + j, v)
            r += 1

        r += 1
        self.title(ws, r, S.SECTION_ICP_VALIDATION)
        r += 1
        self.header(ws, r, [c for c, _ in S.ICP_VALIDATION_COLUMNS])
        r += 1
        rows = self.data.get("icp_validation") or []
        first = r
        for i in range(max(len(rows), 8)):
            item = rows[i] if i < len(rows) else None
            for j, (_, key) in enumerate(S.ICP_VALIDATION_COLUMNS):
                if item is not None:
                    v = req(item.get(key)) if key in ("customer", "segment", "matches") else opt(item.get(key))
                elif i == 0 and key == "customer":
                    v = S.TBD
                else:
                    v = None
                self.inp(ws, r, 1 + j, v)
            r += 1
        self.dropdown(ws, S.MATCHES_ICP_OPTIONS, "C%d:C%d" % (first, r - 1))

        r += 1
        self.title(ws, r, S.SECTION_GROWTH_ENGINE)
        r += 1
        self.header(ws, r, [c for c, _ in S.GROWTH_ENGINE_COLUMNS])
        r += 1
        channels = self.data.get("channels") or []
        first = r
        for i in range(max(len(channels), 6)):
            item = channels[i] if i < len(channels) else None
            for j, (_, key) in enumerate(S.GROWTH_ENGINE_COLUMNS):
                v = None
                if item is not None:
                    v = req(item.get(key)) if key in ("channel", "status") else opt(item.get(key))
                self.inp(ws, r, 1 + j, v)
            r += 1
        last = r - 1
        self.dropdown(ws, S.LOW_MED_HIGH, "D%d:E%d" % (first, last))
        self.dropdown(ws, S.CHANNEL_STATUS_OPTIONS, "F%d:F%d" % (first, last))
        self.dropdown(ws, S.YES_NO, "G%d:G%d" % (first, last))

        r += 1
        funnel = self.data.get("funnel") or {}
        self.title(ws, r, "%s | Cohort: %s | Observation window: %s" % (
            S.SECTION_FUNNEL, req(funnel.get("cohort")), req(funnel.get("window"))), span=6)
        r += 1
        self.header(ws, r, S.FUNNEL_COLUMNS)
        r += 1
        stages = funnel.get("stages") or []
        first = r
        for i in range(max(len(stages), 6)):
            item = stages[i] if i < len(stages) else None
            self.inp(ws, r, 1, req(item.get("stage")) if item else None)
            self.inp(ws, r, 2, req(item.get("volume")) if item else None)
            if r == first:
                self.fml(ws, r, 3, '=""', PCT_FMT)
            else:
                self.fml(ws, r, 3, '=IF(OR(B{r}="",B{p}=""),"",IFERROR(B{r}/B{p},""))'.format(r=r, p=r - 1), PCT_FMT)
            t = self.inp(ws, r, 4, pct(item.get("target_pct")) if item else None)
            t.number_format = PCT_FMT
            self.fml(ws, r, 5, '=IFERROR(C{r}-D{r},"")'.format(r=r), PCT_FMT)
            self.inp(ws, r, 6, opt(item.get("notes")) if item else None)
            r += 1

        self.widths(ws, [34, 38, 30, 30, 16, 30, 30, 30])
        ws.freeze_panes = "B1"

    def founder_console(self):
        ws = self.wb.create_sheet("Founder Console")
        for text, c1, c2 in S.CONSOLE_BANDS:
            c = ws.cell(row=1, column=c1, value=text.format(company=self.company.upper()))
            c.font = BOLD
            c.fill = BAND_FILL
            if c2 > c1:
                ws.merge_cells(start_row=1, start_column=c1, end_row=1, end_column=c2)
        self.header(ws, 2, S.CONSOLE_COLUMNS)
        okrs = self.data.get("okrs") or []
        if len(okrs) > S.CONSOLE_ROWS:
            self.warnings.append("More than %d KRs given; only the first %d were written." % (S.CONSOLE_ROWS, S.CONSOLE_ROWS))
        first = S.CONSOLE_FIRST_ROW
        last = first + S.CONSOLE_ROWS - 1
        for i in range(S.CONSOLE_ROWS):
            r = first + i
            kr = okrs[i] if i < len(okrs) else None
            ws.cell(row=r, column=1, value=i + 1)
            for col, key in enumerate(S.CONSOLE_KEYS, start=1):
                if key is None:
                    continue
                v = None
                if kr is not None:
                    if key in ("focus_area", "objective", "key_result", "metric_unit", "baseline", "target", "owner"):
                        v = req(kr.get(key))
                    elif key == "mentor_review":
                        v = kr.get(key) or "Not Reviewed"
                    else:
                        v = opt(kr.get(key))
                self.inp(ws, r, col, v)
            self.fml(ws, r, 13, '=IF(OR(L{r}="",F{r}="",G{r}=""),"",IFERROR((L{r}-F{r})/(G{r}-F{r}),""))'.format(r=r), PCT_FMT)
        self.dropdown(ws, S.FOCUS_AREAS, "B%d:B%d" % (first, last))
        self.dropdown(ws, S.REVIEW_OPTIONS, "I%d:I%d" % (first, last))
        self.dropdown(ws, S.MID_STATUS_OPTIONS, "N%d:N%d" % (first, last))
        self.widths(ws, [5, 22, 28, 36, 20, 14, 16, 16, 16, 30, 30, 16, 14, 14, 26, 16])
        ws.freeze_panes = "E3"

    def bottlenecks(self):
        ws = self.wb.create_sheet("Bottlenecks")
        self.header(ws, 1, S.BOTTLENECK_COLUMNS)
        given = {}
        for b in self.data.get("bottlenecks") or []:
            week = int(b.get("week") or 1)
            if week in given:
                self.warnings.append("Week %d has more than one bottleneck; only the first was written." % week)
                continue
            given[week] = b
        for w in range(1, S.PROGRAM_WEEKS + 1):
            r = w + 1
            ws.cell(row=r, column=1, value="Week %d" % w).font = BOLD
            b = given.get(w)
            self.inp(ws, r, 2, req(b.get("bottleneck")) if b else None)
            self.inp(ws, r, 3, req(b.get("why")) if b else None)
            self.inp(ws, r, 4, req(b.get("action")) if b else None)
            self.inp(ws, r, 5, (b.get("solved") if b else None) or "Not assessed")
        self.dropdown(ws, S.SOLVED_OPTIONS, "E2:E%d" % (S.PROGRAM_WEEKS + 1))
        self.widths(ws, [10, 40, 40, 40, 14])
        ws.freeze_panes = "A2"

    def kpi_directory(self):
        ws = self.wb.create_sheet("KPI Directory")
        self.title(ws, 1, S.KPI_DIRECTORY_NOTE, span=len(S.KPI_DIRECTORY_COLUMNS))
        ws.cell(row=1, column=1).font = Font(italic=True)
        self.header(ws, 2, S.KPI_DIRECTORY_COLUMNS)
        rows = list(S.KPI_DIRECTORY_SEED)
        for extra in self.data.get("kpi_directory_extra") or []:
            rows.append((extra.get("category") or "Custom", extra.get("metric"), opt(extra.get("description")),
                         opt(extra.get("use_when")), extra.get("type"), opt(extra.get("team"))))
        r = 3
        for row in rows:
            for j, v in enumerate(row):
                self.inp(ws, r, 1 + j, v)
            self.fml(ws, r, 7, '=IF(B{r}="","",IF(COUNTIF(KPIs!$A:$A,"*"&B{r}&"*")>0,"KPIs",""))'.format(r=r))
            r += 1
        for _ in range(10):
            for j in range(6):
                self.inp(ws, r, 1 + j)
            self.fml(ws, r, 7, '=IF(B{r}="","",IF(COUNTIF(KPIs!$A:$A,"*"&B{r}&"*")>0,"KPIs",""))'.format(r=r))
            r += 1
        self.dropdown(ws, S.KPI_TYPES, "E3:E%d" % (r - 1))
        self.widths(ws, [20, 28, 46, 40, 18, 18, 10])
        ws.freeze_panes = "A3"

    def period_header(self, ws, mirror=False):
        for i, label in enumerate(S.KPI_HEADER_LABELS, start=1):
            ws.cell(row=i, column=1, value=label).font = BOLD
        interval = S.settings_cell("interval")
        start = S.settings_cell("start_date")
        show = S.settings_cell("header_dates")
        for k in range(S.KPI_PERIODS):
            col = S.KPI_FIRST_PERIOD_COL + k
            L = get_column_letter(col)
            P = get_column_letter(col - 1)
            if mirror:
                for row in range(1, 8):
                    fmt = DATE_FMT if row in (2, 3, 4, 7) else None
                    self.fml(ws, row, col, "=KPIs!%s%d" % (L, row), fmt)
                continue
            self.fml(ws, 1, col, "=COLUMN()-%d" % (S.KPI_FIRST_PERIOD_COL - 1))
            if k == 0:
                self.fml(ws, 2, col, '=IF({s}="","",{s})'.format(s=start), DATE_FMT)
            else:
                self.fml(ws, 2, col, '=IF({p}2="","",IF({i}="month",EDATE({p}2,1),{p}2+7))'.format(p=P, i=interval), DATE_FMT)
            self.fml(ws, 3, col, '=IF({c}2="","",IF({i}="month",EDATE({c}2,1)-1,{c}2+6))'.format(c=L, i=interval), DATE_FMT)
            self.fml(ws, 4, col, '=IF({c}2="","",IF({s}="end",{c}3,{c}2))'.format(c=L, s=show), DATE_FMT)
            self.fml(ws, 5, col, '=IF({c}2="","",IF({c}2<=TODAY(),1,0))'.format(c=L))
            self.fml(ws, 6, col, '=IF({i}="month","Month ","Week ")&{c}1'.format(c=L, i=interval))
            self.fml(ws, 7, col, "={c}4".format(c=L), DATE_FMT)

    def kpis(self):
        ws = self.wb.create_sheet("KPIs")
        self.period_header(ws)
        self.title(ws, S.KPI_TITLE_ROW, "%s weekly KPI reporting" % self.company)
        kpis = self.data.get("kpis") or {}
        last_col = S.KPI_FIRST_PERIOD_COL + S.KPI_PERIODS - 1
        north_star_seen = False
        for title, key, limit, title_row, rows in S.kpi_section_rows():
            c = ws.cell(row=title_row, column=1, value=title)
            c.font = BOLD
            c.fill = BAND_FILL
            metrics = kpis.get(key) or []
            if len(metrics) > limit:
                self.warnings.append("%s: %d metrics given, max is %d; extra ones were not written." % (title, len(metrics), limit))
            for i, r in enumerate(rows):
                m = metrics[i] if i < len(metrics) else None
                name, definition = None, None
                if m is not None:
                    unit = m.get("unit")
                    name = req(m.get("name")) + (" (%s)" % unit if unit else "")
                    if key == "top" and m.get("north_star") and not north_star_seen:
                        name = S.NORTH_STAR_PREFIX + name
                        north_star_seen = True
                    definition = req(m.get("definition"))
                    if m.get("historical"):
                        definition = "%s %s%s" % (definition, S.HISTORICAL_PREFIX, m["historical"])
                self.inp(ws, r, 1, name)
                self.inp(ws, r, 2, definition)
                actuals = (m or {}).get("actuals") or {}
                for col in range(S.KPI_FIRST_PERIOD_COL, last_col + 1):
                    period = col - S.KPI_FIRST_PERIOD_COL + 1
                    self.inp(ws, r, col, actuals.get(str(period)))
        self.widths(ws, [36, 46] + [10] * S.KPI_PERIODS)
        ws.freeze_panes = ws.cell(row=S.KPI_TITLE_ROW + 1, column=S.KPI_FIRST_PERIOD_COL).coordinate

    def experiments(self):
        ws = self.wb.create_sheet("Experiments Engine")
        col = 1
        for group, cols in S.EXPERIMENT_GROUPS:
            c = ws.cell(row=1, column=col, value=group)
            c.font = BOLD
            c.fill = BAND_FILL
            ws.merge_cells(start_row=1, start_column=col, end_row=1, end_column=col + len(cols) - 1)
            col += len(cols)
        self.header(ws, 2, [h for h, _ in S.EXPERIMENT_COLUMNS])
        idx = {h: i + 1 for i, (h, _) in enumerate(S.EXPERIMENT_COLUMNS)}
        L = {h: get_column_letter(i) for h, i in idx.items()}
        exps = self.data.get("experiments") or []
        first = 3
        n = max(len(exps), S.EXPERIMENT_MIN_ROWS)
        for i in range(n):
            r = first + i
            e = exps[i] if i < len(exps) else None
            for h, key in S.EXPERIMENT_COLUMNS:
                ci = idx[h]
                if key is None:
                    continue
                if key == "id":
                    ws.cell(row=r, column=ci, value=i + 1)
                    continue
                v = None
                if e is not None:
                    if key in ("name", "hypothesis", "target_metric", "owner", "status", "decision"):
                        v = req(e.get(key))
                    elif key in ("mentor_review", "product_review"):
                        v = e.get(key) or "Not Reviewed"
                    elif key in ("launch_date", "date_needed", "last_checkin"):
                        v = as_date(e.get(key))
                    elif key in ("impact", "confidence", "ease"):
                        v = as_number(e.get(key))
                    else:
                        v = opt(e.get(key))
                c = self.inp(ws, r, ci, v)
                if key in ("launch_date", "date_needed", "last_checkin"):
                    c.number_format = DATE_FMT
            for h, formula in S.experiment_formulas(r).items():
                self.fml(ws, r, idx[h], formula)
        last = first + n - 1

        def rng(h):
            return "{c}{a}:{c}{b}".format(c=L[h], a=first, b=last)

        self.dropdown(ws, S.DECISION_OPTIONS, rng("Decision"))
        for h in ("Impact", "Confidence", "Ease"):
            self.dropdown(ws, S.SCORE_OPTIONS, rng(h))
        self.dropdown(ws, S.EXPERIMENT_STATUS_OPTIONS, rng("Status"))
        self.dropdown(ws, S.RESULT_OPTIONS, rng("Result"))
        self.dropdown(ws, S.PRODUCT_WORK_OPTIONS, rng("Product Work Required?"))
        self.dropdown(ws, S.PRODUCT_STATUS_OPTIONS, rng("Product Status"))
        self.dropdown(ws, S.REVIEW_OPTIONS, rng("Mentor Review"))
        self.dropdown(ws, S.REVIEW_OPTIONS, rng("Product Review"))
        self.widths(ws, [5, 12, 28, 22, 8, 10, 18, 12, 60, 22, 22, 9, 11, 8, 9, 10, 11, 16, 16,
                         14, 18, 36, 12, 28, 16, 13, 24, 24, 15, 14, 13])
        ws.freeze_panes = "D3"

    def impact_map(self):
        ws = self.wb.create_sheet("Impact Map")
        self.header(ws, 1, S.IMPACT_MAP_COLUMNS)
        last = 1 + S.IMPACT_MAP_MIN_ROWS
        for r in range(2, last + 1):
            for c in range(1, len(S.IMPACT_MAP_COLUMNS) + 1):
                self.inp(ws, r, c)
        self.dropdown(ws, S.ACTOR_TYPES, "D2:D%d" % last)
        self.dropdown(ws, S.IMPACT_STATUS_OPTIONS, "I2:I%d" % last)
        self.widths(ws, [12, 10, 26, 12, 22, 40, 26, 16, 10])
        ws.freeze_panes = "A2"

    def financial_control(self):
        ws = self.wb.create_sheet("Financial Control")
        fin = self.data.get("finance") or {}
        currency = fin.get("currency") or S.TBD
        year = fin.get("year") or S.TBD
        self.title(ws, 1, S.FINANCE_INSTRUCTION.format(currency=currency, year=year), span=13)
        ws.cell(row=1, column=1).font = Font(italic=True)
        hr = S.FINANCE_HEADER_ROW
        self.header(ws, hr, ["Metric"] + S.MONTHS)
        o, ci, co, net, close, helper = hr + 1, hr + 2, hr + 3, hr + 4, hr + 5, hr + 6
        for i, label in enumerate(S.FINANCE_ROWS):
            ws.cell(row=o + i, column=1, value=label).font = BOLD
        ws.cell(row=helper, column=1, value=S.FINANCE_HELPER_LABEL).font = Font(italic=True, color="808080")
        months = fin.get("months") or {}
        # The opening balance goes in the first month with data (opening_month), which
        # may be mid-year. Jan is always an input cell; later months chain from the
        # previous closing balance.
        opening_month = fin.get("opening_month") or next((m for m in S.MONTHS if m in months), "Jan")
        k = S.MONTHS.index(opening_month)
        for m, month in enumerate(S.MONTHS):
            col = 2 + m
            L = get_column_letter(col)
            md = months.get(month) or {}
            if m == 0 or m == k:
                self.inp(ws, o, col, as_number(fin.get("opening_balance")) if m == k else None)
            else:
                P = get_column_letter(col - 1)
                self.fml(ws, o, col, '=IF({p}{c}="","",{p}{c})'.format(p=P, c=close))
            self.inp(ws, ci, col, as_number(md.get("cash_in")))
            out = as_number(md.get("cash_out"))
            if isinstance(out, (int, float)) and out > 0:
                out = -out
                self.warnings.append("Cash out for %s was positive; written as negative." % month)
            self.inp(ws, co, col, out)
            self.fml(ws, net, col, '=IF(OR({c}{a}="",{c}{b}=""),"",{c}{a}+{c}{b})'.format(c=L, a=ci, b=co))
            self.fml(ws, close, col, '=IF(OR({c}{a}="",{c}{b}=""),"",{c}{a}+{c}{b})'.format(c=L, a=o, b=net))
            self.fml(ws, helper, col, '=IF({c}{r}="","",COLUMN())'.format(c=L, r=close))
            for r in (o, ci, co, net, close):
                ws.cell(row=r, column=col).number_format = "#,##0;-#,##0"

        rt = helper + 2
        self.title(ws, rt, S.RUNWAY_TITLE)
        hrange = "B{h}:M{h}".format(h=helper)
        threshold = "LARGE({h},MIN(3,COUNT({h})))".format(h=hrange)
        rows = [
            '=IF(COUNT({h})=0,"",INDEX($A${c}:$M${c},1,MAX({h})))'.format(h=hrange, c=close),
            '=IF(COUNT({h})=0,"",AVERAGEIFS(B{co}:M{co},{h},">="&{t}))'.format(h=hrange, co=co, t=threshold),
            '=IF(COUNT({h})=0,"",AVERAGEIFS(B{n}:M{n},{h},">="&{t}))'.format(h=hrange, n=net, t=threshold),
            '=IF(OR(B{a}="",B{b}=""),"",IF(B{b}>=0,"No cash out",ROUND(B{a}/-B{b},1)))'.format(a=rt + 1, b=rt + 2),
            '=IF(OR(B{a}="",B{b}=""),"",IF(B{b}>=0,"Cash-flow positive",ROUND(B{a}/-B{b},1)))'.format(a=rt + 1, b=rt + 3),
        ]
        for i, (label, formula) in enumerate(zip(S.RUNWAY_ROWS, rows)):
            r = rt + 1 + i
            ws.cell(row=r, column=1, value=label).font = BOLD
            self.fml(ws, r, 2, formula, "#,##0.0" if i >= 3 else "#,##0")
        self.widths(ws, [44] + [13] * 12)
        ws.freeze_panes = ws.cell(row=hr + 1, column=2).coordinate

    def settings(self):
        ws = self.wb.create_sheet("Settings")
        self.header(ws, 1, ["Setting", "Value"])
        st = self.data.get("settings") or {}
        for i, (label, key, default) in enumerate(S.SETTINGS_ROWS):
            r = i + 2
            ws.cell(row=r, column=1, value=label).font = BOLD
            v = st.get(key, default)
            if key == "start_date":
                v = as_date(v) or S.TBD
            c = self.inp(ws, r, 2, v)
            if key == "start_date":
                c.number_format = "d mmm yyyy"
        self.dropdown(ws, ["week", "month"], "B3")
        self.dropdown(ws, ["start", "end"], "B4")
        self.widths(ws, [44, 18])
        ws.freeze_panes = "A2"

    def kpis_pct(self):
        ws = self.wb.create_sheet("KPIs with % change")
        self.period_header(ws, mirror=True)
        self.title(ws, S.KPI_TITLE_ROW, S.PCT_CHANGE_NOTE)
        ws.cell(row=S.KPI_TITLE_ROW, column=1).font = Font(italic=True)
        last_col = S.KPI_FIRST_PERIOD_COL + S.KPI_PERIODS - 1
        avg_col = last_col + 1
        ws.cell(row=S.KPI_TITLE_ROW, column=2, value="Sparkline").font = BOLD
        ws.cell(row=S.KPI_TITLE_ROW, column=avg_col, value=S.PCT_AVG_HEADER).font = BOLD
        first_L = get_column_letter(S.KPI_FIRST_PERIOD_COL)
        last_L = get_column_letter(last_col)
        pct_first_L = get_column_letter(S.KPI_FIRST_PERIOD_COL + 1)
        sp_n = S.settings_cell("sparkline_periods")
        avg_n = S.settings_cell("avg_periods")
        opts = '{{"charttype",{a};"empty",{b};"nan",{c};"color",{d};"negcolor",{e}}}'.format(
            a=S.settings_cell("spark_charttype"), b=S.settings_cell("spark_empty"),
            c=S.settings_cell("spark_nan"), d=S.settings_cell("spark_color"),
            e=S.settings_cell("spark_negcolor"))
        for title, _, _, title_row, rows in S.kpi_section_rows():
            c = ws.cell(row=title_row, column=1, value=title)
            c.font = BOLD
            c.fill = BAND_FILL
            for r in rows:
                self.fml(ws, r, 1, '=IF(KPIs!A{r}="","",KPIs!A{r})'.format(r=r))
                src = "KPIs!{a}{r}:{b}{r}".format(a=first_L, b=last_L, r=r)
                self.fml(ws, r, 2, (
                    '=IF(COUNT({src})=0,"",SPARKLINE(OFFSET(KPIs!{a}{r},0,MAX(0,COUNT({src})-{n}),1,'
                    'MIN({n},COUNT({src}))),{o}))').format(src=src, a=first_L, r=r, n=sp_n, o=opts))
                self.fml(ws, r, S.KPI_FIRST_PERIOD_COL, '=""', PCT_FMT)
                for col in range(S.KPI_FIRST_PERIOD_COL + 1, last_col + 1):
                    L = get_column_letter(col)
                    P = get_column_letter(col - 1)
                    self.fml(ws, r, col, (
                        '=IF(OR(KPIs!{c}{r}="",KPIs!{p}{r}=""),"",'
                        'IFERROR((KPIs!{c}{r}-KPIs!{p}{r})/KPIs!{p}{r},""))').format(c=L, p=P, r=r), PCT_FMT)
                pr = "{a}{r}:{b}{r}".format(a=pct_first_L, b=last_L, r=r)
                self.fml(ws, r, avg_col, (
                    '=IF(COUNT({pr})=0,"",AVERAGE(OFFSET({a}{r},0,MAX(0,COUNT({pr})-{n}),1,MIN({n},COUNT({pr})))))'
                ).format(pr=pr, a=pct_first_L, r=r, n=avg_n), PCT_FMT)
        self.widths(ws, [36, 18] + [10] * S.KPI_PERIODS + [14])
        ws.freeze_panes = ws.cell(row=S.KPI_TITLE_ROW + 1, column=S.KPI_FIRST_PERIOD_COL).coordinate

    # ---- output -------------------------------------------------------

    def build(self):
        self.core_strategy()
        self.founder_console()
        self.bottlenecks()
        self.kpi_directory()
        self.kpis()
        self.experiments()
        self.financial_control()
        self.settings()
        self.kpis_pct()
        self.impact_map()
        for name in S.OPTIONAL_TABS:
            build_optional_tab(self.wb.create_sheet(name), self.dropdown)
        assert [ws.title for ws in self.wb.worksheets] == S.ALL_TABS
        return self.wb

    def formula_ranges(self):
        """Compress formula cells into A1 rectangles: column runs per row, then
        identical runs on consecutive rows merged vertically."""
        out = {}
        for tab, cells in self.formulas.items():
            by_row = {}
            for r, c in cells:
                by_row.setdefault(r, set()).add(c)
            spans = []  # (c1, c2, row)
            for r, cols in by_row.items():
                cols = sorted(cols)
                start = prev = cols[0]
                for c in cols[1:] + [None]:
                    if c is not None and c == prev + 1:
                        prev = c
                        continue
                    spans.append((start, prev, r))
                    if c is not None:
                        start = prev = c
            rects = []  # [c1, c2, r1, r2]
            for c1, c2, r in sorted(spans):
                if rects and rects[-1][0] == c1 and rects[-1][1] == c2 and rects[-1][3] == r - 1:
                    rects[-1][3] = r
                else:
                    rects.append([c1, c2, r, r])
            ranges = []
            for c1, c2, r1, r2 in sorted(rects, key=lambda x: (x[2], x[0])):
                a = "%s%d" % (get_column_letter(c1), r1)
                b = "%s%d" % (get_column_letter(c2), r2)
                ranges.append(a if a == b else "%s:%s" % (a, b))
            out[tab] = ranges
        return out


def build_optional_tab(ws, add_dropdown, rows=50):
    """Header + pre-formatted input rows + dropdowns for an optional tab.
    Shared with room_write.py, which creates the tab in older rooms."""
    cols = S.OPTIONAL_TAB_COLUMNS[ws.title]
    for i, h in enumerate(cols, start=1):
        c = ws.cell(row=1, column=i, value=h)
        c.fill = HEADER_FILL
        c.font = HEADER_FONT
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = 40 if h in ("Short excerpt", "When it fires", "Metrics it feeds") else 18
        for r in range(2, rows + 2):
            ws.cell(row=r, column=i).fill = INPUT_FILL
    for h, opts in S.DROPDOWNS.get(ws.title, {}).items():
        L = get_column_letter(cols.index(h) + 1)
        add_dropdown(ws, opts, "%s2:%s%d" % (L, L, rows + 1))
    ws.freeze_panes = "A2"


def standalone_dropdown(ws, options, cell_range):
    dv = DataValidation(type="list", formula1='"%s"' % ",".join(options), allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(cell_range)


# ---- value helpers ----------------------------------------------------

def blank(v):
    return v is None or (isinstance(v, str) and v.strip().lower() in ("", "skip", "tbd"))


def req(v):
    return S.TBD if blank(v) else v


def opt(v):
    return None if blank(v) else v


def as_number(v):
    if blank(v):
        return None
    if isinstance(v, (int, float)):
        return v
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return v


def pct(v):
    """Accept 0.25, 25 or "25%" and return 0.25."""
    if blank(v):
        return S.TBD
    if isinstance(v, str):
        s = v.strip().rstrip("%")
        try:
            v = float(s)
        except ValueError:
            return v
        return v / 100.0
    return v / 100.0 if v > 1 else v


def as_date(v):
    if blank(v):
        return None
    if isinstance(v, (dt.date, dt.datetime)):
        return v
    try:
        return dt.datetime.strptime(str(v)[:10], "%Y-%m-%d").date()
    except ValueError:
        return v


def safe_name(name):
    return "".join(ch for ch in name if ch not in '\\/:*?"<>|').strip() or "Company"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, help="JSON file with founder answers")
    ap.add_argument("--out-dir", default=".", help="Folder for the .xlsx output")
    args = ap.parse_args()

    with open(args.input) as f:
        data = json.load(f)
    b = Builder(data)
    wb = b.build()
    os.makedirs(args.out_dir, exist_ok=True)
    base = "%s_Growth Room" % safe_name(b.company)
    xlsx = os.path.join(args.out_dir, base + ".xlsx")
    wb.save(xlsx)
    manifest = os.path.join(args.out_dir, base + ".formulas.json")
    with open(manifest, "w") as f:
        json.dump(b.formula_ranges(), f, indent=2)
    print("Wrote %s" % xlsx)
    print("Wrote %s" % manifest)
    for w in b.warnings:
        print("WARNING: %s" % w)


if __name__ == "__main__":
    main()
