# Growth Room schema

This file is the contract between the `init-room` skill and every other skill in the growth plugin. The code version lives in `scripts/room_schema.py`; keep the two in sync.

- **File name**: `[Company]_Growth Room`.
- **Tabs**: 10, in this exact order. Tabs 1–9 come from the P0 spec; tab 10 (Impact Map) is added for `growth:map-impact`. New tabs from later skills are appended at the end so existing positions never move.
- **Cell colors**: input cells are light yellow (`FFF9C4`); formula cells are grey (`E0E0E0`) and protected with a warning in Sheets.

## 1. Core Strategy

Sections are stacked vertically. Each one starts with a bold title row in column A, and other skills find a section by the start of its title.

1. **POSITIONING**: label in A, value in B. The rows are One Liner, Value Proposition, Primary Problem Solved and Customer.
2. **ICP CLARITY (Our current hypothesis)**:
   - Header: `Field | ICP A | ICP B | ICP C`.
   - One row per field: ICP (Ideal Customer Profile), Who we are NOT for, Top Pain #1, Associated Value Prop to Top Pain / Sales Pitch, Top Pain #2 (optional), Top Pain #3 (optional), Buying Trigger, Where they hang out, Decision Maker/Buyer.
3. **ICP Validation Table (What reality is teaching us)**:
   - Columns: `Customer / Partner | Segment | Matches ICP? | Why | Deal Size | Evidence/Learnings | Notes`.
   - Matches ICP? dropdown: YES, PARTIAL or NO, plus which ICP (for example "PARTIAL - ICP B").
4. **GROWTH ENGINE OUTPUT / MONTH**:
   - Columns: `Channel | New customers / month | CAC | Scalability | Confidence | Status | Primary? | Notes`.
   - Scalability and Confidence: Low, Medium, High.
   - Status: Idea, Testing, Active, Paused, Stopped.
   - Primary?: Yes, No.
5. **FUNNEL MAP | Cohort: … | Observation window: …**:
   - Columns: `Stage (name + definition) | Volume | Conversion % from previous stage | Target % | Gap | Notes (why it is happening)`.
   - Conversion (formula) = `IF(OR(vol="",prev=""),"",IFERROR(vol/prev,""))`.
   - Gap (formula) = `IFERROR(conversion - target,"")`.

## 2. Founder Console

**Row 1, bands:**

| Columns | Band |
|---|---|
| A–H | "[COMPANY] 12-WEEK OKRs" |
| I–K | EXECUTION & ROADBLOCKS |
| L–O | MID-PROGRAM REVIEW |
| P | PROGRAM GRADUATION REVIEW |

**Row 2, headers:** `# | Focus Area | Objective (O1, O2...) | Key Result (KR1, KR2...) | Metric & Unit | Baseline (W0) | Target Outcome (W12) | Owner | Mentor Review | Strategy | Challenges / Concerns | Mid-Program Actual (W6) | Mid-Program Progress Score | Mid-Program Status | Comments | Final Actual (W12)`

**Rows 3–15:** KRs 1 to 13.
- Every KR needs a numeric Target. Baseline may be TBD.
- Mid-Program Progress Score (formula) = `(W6 actual - baseline) / (target - baseline)`, shown as a %.

**Dropdowns:**
- Focus Area: Growth & Demand Gen, Sales & Monetization, Product, Finance & Unit Economics, Fundraising & Investor Readiness, Infrastructure & Tools, Team.
- Mentor Review: Not Reviewed, Reviewed, Changes Requested.
- Mid-Program Status: On Track, At Risk, Off Track, Not assessed.

## 3. Bottlenecks

- Row 1 headers: `Week | Biggest Bottleneck | Why it matters? | Action (owner: action) | Solved?`.
- Rows 2–13: "Week 1" to "Week 12", with one bottleneck per week.
- Week N starts on `Settings!B2 + 7 × (N - 1)`.
- Solved? dropdown: Not assessed, No, Partly, Yes.

## 4. KPI Directory

- Row 1 note: "This is a reference library, not a reporting requirement. Select only the metrics that actually explain your business."
- Row 2 headers: `Category | Metric | Description | Use When... | Type | Related Team | Used In`.
- Type dropdown: Top Level Metric, Why Metric, Action Metric.
- Used In (formula) shows "KPIs" when the metric name appears on the KPIs tab.
- Seeded with standard metrics in these categories: Key Metrics, Acquisition, Activation, Revenue / Retention, P&L, Team, Partnerships, Investment.

## 5. KPIs (weekly reporting grid)

**Period header (rows 1–7):** labels in column A; columns C–AB hold 26 periods. Every value is a formula driven by Settings.

| Row | Label | Value |
|---|---|---|
| 1 | Period # | `COLUMN()-2` |
| 2 | Period start | Settings start date, then +7 days or +1 month (EDATE) |
| 3 | Period end | Period start + 6 days, or the last day of the month |
| 4 | Period display date | Period start or end, per Settings B4 |
| 5 | Helper: period has started (1/0) | 1 if the period has started |
| 6 | Week # | "Week N" or "Month N" |
| 7 | Week starting... | The display date |

**Row 8:** title "[Company] weekly KPI reporting".

**Sections:** each metric row is `A: Metric name (unit) | B: Definition with numerator / denominator | C–AB: weekly actuals (numbers only)`.

| Rows | Section | Max metrics |
|---|---|---|
| 9 (title), 10–12 | I. Top Level Metrics (What happened?) | 3. Exactly one name starts with `[North Star] `. |
| 13 (title), 14–18 | II. Why Metrics (Why did it happen?) | 5 |
| 19 (title), 20–26 | III. Action Metrics (Controllable weekly activities) | 7 |

- Historical figures go in the definition as "Historical reference: X", never in weekly cells.
- Other skills find a section by its title prefix ("I. Top Level Metrics", "II. Why Metrics", "III. Action Metrics"), not by a fixed row.

## 6. Experiments Engine

- Row 1 holds the group headers (merged cells). Row 2 holds the column headers. Data starts in row 3.

| Columns | Group | Column headers |
|---|---|---|
| A–H | Idea Intake | # \| Launch Date \| Experiment Name \| Metric It May Impact \| KR # \| Impact ID \| Recommended By \| Decision |
| I–S | Experiment Plan | Hypothesis \| Target Metric \| Predicted Results \| Impact \| Confidence \| Ease \| ICE Score \| Priority Tier \| Status \| Owner \| Mentor Review |
| T–V | Validation | Actual \| Result \| Notes / Learnings / Decision |
| W–AE | Product / Tech Readiness | Product Work Required? \| What Needs to Ship? \| Product Owner \| Date Needed By \| Blockers \| Next Step \| Product Review \| Product Status \| Last Check-in |

**Formulas:**
- ICE Score = `ROUND(AVERAGE(Impact, Confidence, Ease), 1)`. It stays blank until all three are set.
- Priority Tier = High if ICE ≥ 8, Medium if ICE ≥ 6, Low otherwise.

**Dropdowns:**
- Impact, Confidence, Ease: 1–10.
- Decision: Discuss, Approved, Parked, Rejected.
- Status: Planning, Live, Analyzing, Done, Stopped.
- Result: Supported, Partially supported, Disproved, Inconclusive.
- Product Work Required?: Yes, No, Unsure.
- Product Status: Not Started, In Progress, Shipped, Blocked.
- Mentor Review and Product Review: Not Reviewed, Reviewed, Changes Requested.

- `KR #` holds the KR id from Founder Console ("KR2"); `Impact ID` holds an Impact Map id ("IM-03"). Both are optional, but an experiment with neither is flagged as unlinked.

**Hypothesis format:** "Because we observed [evidence], we believe [change] for [segment] will move [metric] from [baseline] to [target] within [days]."

## 7. Financial Control

- **Row 1 (instruction):** "Currency: X | Reporting year: YYYY | Cash out is negative, confirmed zero is 0, missing data stays blank, forecasts are not actuals."
- **Row 3 (header):** `Metric | Jan … Dec` (columns B–M).

| Row | Metric | Value |
|---|---|---|
| 4 | Opening Cash Balance | Input for Jan and for the first month with data. Every other month is a formula equal to the previous month's Closing. |
| 5 | Cash In (Revenue - Collections) | Input |
| 6 | Cash Out (Total Spend - Burn) | Input, negative |
| 7 | Net Cash Flow | `IF(OR(in="",out=""),"",in+out)` |
| 8 | Closing Cash Balance | `IF(OR(open="",net=""),"",open+net)` |
| 9 | Helper | Column number of each month that has a closing balance |

**Runway Summary** (title on row 11, values in B12–B16). Averages use the last 3 months that have data.

| Row | Field |
|---|---|
| 12 | Current Cash Balance |
| 13 | Avg Monthly Cash Out |
| 14 | Avg Monthly Net Burn |
| 15 | Runway months (gross burn) |
| 16 | Runway months (net burn) |

## 8. Settings

- Row 1 header: `Setting | Value`.

| Cell | Setting | Default |
|---|---|---|
| B2 | First period start date | none |
| B3 | Period interval (week or month) | week |
| B4 | Dates in headers show period start or end | start |
| B5 | Average growth over past N periods | 4 |
| B6 | Periods shown in sparkline | 8 |
| B7 | Sparkline option: charttype | column |
| B8 | Sparkline option: empty | zero |
| B9 | Sparkline option: nan | convert |
| B10 | Sparkline option: color | green |
| B11 | Sparkline option: negcolor | red |
| B12 | Starting column for sparkline | C |

## 9. KPIs with % change

Every cell on this tab is calculated; there is no manual input.

- Rows 1–7 mirror the KPIs period header.
- Row 8 holds the note: 'Edit the "KPIs" tab to have your metrics display here.'
- The section and metric rows match the KPIs tab row for row.

| Column | Content |
|---|---|
| A | Metric name, mirrored from KPIs |
| B | `SPARKLINE` of the last N periods (Google Sheets only) |
| C | Blank (the first period has no previous period) |
| D–AB | `IFERROR((this - previous) / previous, "")` as %, blank when either period is blank |
| AC | "Avg growth (last N periods)" |

## 10. Impact Map

Written by `growth:map-impact`. One row per impact: an actor whose behavior must change for a KR to move.

- Row 1 headers: `Goal (KR#) | Impact ID | Actor | Actor type | Evidence (tab + row) | Behavior change | Metric | Current value | Status`.
- Data starts in row 2 (30 pre-formatted input rows).
- Goal: the KR id from Founder Console ("KR2").
- Impact ID: `IM-01`, `IM-02`… unique across the whole tab, never reused.
- Actor type dropdown: Buyer, Champion, End user, Blocker, Our team.
- Evidence: the tab and row that support the actor ("Core Strategy row 20"), or `HYPOTHESIS`.
- Metric: a KPIs metric, a KPI Directory metric or a Funnel Map stage, or `NOT TRACKED`.
- Current value: a value from the sheet with its source, or `TBD`.
- Status dropdown: Draft, Active, Retired. A map is Draft while the KR baseline is TBD; growth:read-results sets Retired when a behavior is disproved.

## Optional tabs (11–12)

These tabs are added by later skills. A new room includes them. An older room without them still passes validation: a missing optional tab is only a hint. `room_write.py` creates a missing optional tab in an .xlsx on the first append. In a live Google Sheet, add the tab and its header row first.

### 11. Feedback Log

Written by `growth:tag-feedback`.

- **Row 1 headers:** `FB ID | Date | Channel | Account | Actor type | ICP | Type | Impact ID | Experiment row # | Short excerpt`
- **FB ID:** `FB-001`, `FB-002`… Unique, never reused.
- **Actor type** dropdown: Buyer, Champion, End user, Blocker.
- **ICP** dropdown: A, B, C, none.
- **Type** dropdown: Problem, Request, Praise, Question, Objection.
- **Short excerpt:** the customer's original words, with personal data removed. Never rewritten.

### 12. Tracking Plan

Written by `growth:plan-tracking`.

- **Row 1 headers:** `Event name | When it fires | Where it fires | Required properties | Event-specific properties | Metrics it feeds | Owner`
- **Event name:** `object_action` (for example `trip_created`). At most 15 events.
- **Where it fires** dropdown: client, server, partner, CRM.
- **Required properties** on every event: account_id, user_id, user_role, plan, icp, partner_or_channel, experiment_id, variant, timestamp.
