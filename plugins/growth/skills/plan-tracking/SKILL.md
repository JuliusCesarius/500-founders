---
name: plan-tracking
description: Tracking plan drafter for the Growth Room. It defines the smallest set of events (max 15, object_action names) that measures every Impact Map behavior, KPI, Funnel Map stage and experiment target metric. It inventories what is tracked, partly tracked or NOT TRACKED, maps events to metric formulas (numerator, denominator, window, cohort), sets where each event fires and who owns it, defines quality rules, and orders the implementation by what unblocks live experiments and this week's bottleneck. Use when a founder asks for a tracking plan, analytics events, an instrumentation spec, how to measure a metric or behavior, why experiments cannot be read, an engineering ticket for events, or says "P12" or "tracking plan".
---

# Tracking plan drafter

Defines the smallest set of events that measures every behavior on the Impact Map and every KPI in the Growth Room, so experiments can be read without guessing.

The output stays at one page plus the tables.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- At most 15 events. If more seem needed, say which metrics to drop instead.
- Never invent current tracking. If you cannot see it, mark it unknown.
- Read-only by default.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Core job, platforms, current tracking, format | `assets/forms/setup.json`. |
| Metrics to drop over 15 events | A multi-select of the candidate metrics, built with `--options`. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room, connected or attached as .xlsx. Read it with:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --out room.json
```

If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.

Use these parts of the room:

- Impact Map: behaviors and metrics, especially `NOT TRACKED`
- KPIs: definitions
- Core Strategy: Funnel Map stages
- Experiments Engine: target metrics of live and planned experiments

**Optional:** the current tracking (an analytics export, event list, database schema or CRM fields). If an analytics tool, database or CRM is connected, read what is already tracked.

**Product context** (ask if missing):
- the users' core job, in one sentence
- the platforms: web, mobile, API or partner app

## Step 0. Inventory

1. Write `tracked.json` from what you could actually see: `{metric: {"status": "tracked|partly|NOT TRACKED", "source": "..."}}`.
2. Run:
   ```bash
   python scripts/tracking_check.py inventory room.json --tracked tracked.json
   ```
   The script lists every metric the room needs and merges duplicates across tabs. It marks anything you did not see as `unknown`; never upgrade those to tracked by assumption. It also flags KPI definitions with no numerator or denominator. Funnel and experiment definitions need the same check by judgment, including the time window.

## Steps 1–3. Events, formulas, quality

Follow `references/method.md`:

- **Events** (max 15): named `object_action`, and only events that feed a needed metric.
  - Every event carries the standard required properties: account_id, user_id, user_role, plan, icp, partner_or_channel, experiment_id, variant (when exposed) and timestamp.
  - Add event-specific properties only when a metric needs them.
- **Formulas**: for each metric, the numerator, denominator, window and cohort, plus the KR and Impact ID it serves.
- **Quality**:
  - Fire anything related to money or status server-side.
  - Set rules for test accounts, duplicates and backfills.
  - Give each event an owner and a weekly count check against the source of truth.

Write `plan.json` (the format is in the script header) and check it:

```bash
python scripts/tracking_check.py check room.json plan.json --plan-out write_plan.json
```

The check returns errors for:
- more than 15 events
- bad event names
- money or status events fired client-side
- events that feed no metric
- formulas that use undefined events
- metrics with no window

Fix every error before reporting. The check also lists the needed metrics that still have no formula; those are the gaps.

## Step 4. Gaps

- List the Impact Map behaviors that still cannot be measured, and the smallest change that would fix each one.
- Order the implementation: first the events that unblock live experiments and this week's bottleneck, then the KRs, then everything else.

## Output

**A. Metric inventory**:

`Metric | Used in (KPI, Funnel stage, Impact ID, Experiment row #) | Status (tracked, partly, NOT TRACKED) | Current source`

Mark anything you could not see as unknown.

**B. Tracking plan**:

`Event name | When it fires | Where it fires | Required properties | Event-specific properties | Metrics it feeds | Owner`

**C. Metric formulas**:

`Metric | Numerator | Denominator | Window | Cohort | KR / Impact ID`

**D. Gaps and implementation order**, in 5 lines at most.

**E. An Experiments Engine row for the instrumentation work**, with every column in sheet order and blanks left empty. Generate it with `room_write.py`. Set the fields as follows:

| Column | Value |
|---|---|
| Product Work Required? | "Yes" |
| What Needs to Ship? | The events, in implementation order |
| Recommended By | "Tracking plan" |
| Decision | "Discuss" |
| Status | "Planning" |
| Product Status | "Not Started" |

## Format

Plain tables by default. If the founder asks, write the plan to a "Tracking Plan" sheet tab (see "Writing to the sheet"), or build it as a spec document for engineering.

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Dry-run the plan the check wrote (`write_plan.json`, which appends to "Tracking Plan"), plus row E and any KPI definition fixes. KPI definitions are founder text, so put those fixes in `update` blocks with a reason.
   ```bash
   python ../init-room/scripts/room_write.py write_plan.json "<file>.xlsx"
   ```
   If the room has no Tracking Plan tab, the dry run says it will create one. For a live Google Sheet, have the founder add the tab and header first.
2. Show the founder the exact rows and wait for their OK.
3. Add rows only, plus the approved definition fixes.

## Follow-ups

- **"Which experiments are blocked by missing events?"** List the Planning and Live experiments whose target metric has status NOT TRACKED, unknown, or no formula.
- **"Check if counts in analytics match the database."** Compare the weekly counts per event between the connected tools. Report any mismatch above 5% and the likely cause (test accounts, duplicates, client-side loss).
- **"Write the engineering ticket for the first 5 events."** For each event: name, trigger, where it fires, properties, the metric it feeds, acceptance criteria (the count matches the source of truth for 1 week) and owner.
