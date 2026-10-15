---
name: prep-weekly-review
description: One-page weekly growth review built from the Growth Room, so the meeting is spent on decisions, not status updates. It checks data freshness, then covers the KR table with on track, at risk or off track status, this week's bottleneck and whether last week's was solved, experiments (live, ready to decide, problems, learnings), the KPI moves worth discussing, and runway, and ends with the 3 decisions the meeting must make, each with a recommendation. It stays under 350 words. Use when a founder asks for the weekly review, growth meeting prep, a status update for the team or mentors, a W6 mid-program review, what changed since last week, or says "P10" or "weekly review".
---

# Weekly review

Prepares a one-page weekly growth review from the Growth Room.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Nothing beyond what is in the sheet. List missing data; never estimate it.
- Keep it under 350 words, excluding tables.
- Read-only by default.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Week and format | `assets/forms/setup.json`. |
| After the meeting | `assets/forms/after_meeting.json`. Pass each decision's options with `--options "decision_1=A\|B"`; the same form records last week's Solved? value. |
| Schedule it | `assets/forms/schedule.json`. Confirm the day, time and time zone before creating the schedule. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room, connected or attached as .xlsx. Every tab is used.

**Week to review:** a week number, or "last full week" (the default).

## Steps 0–5: collect the facts

Run:

```bash
python scripts/weekly_review.py "<file>.xlsx" [--week N]
```

The script collects everything the page needs. If it reports structure problems, tell the founder to run `growth:init-room` Mode B first.

- **Freshness:** missing KPI actuals for the week, an empty Bottlenecks row for this week, Live experiments with no check-in in 7 days, and the last closed month missing from Financial Control. Each item lists its owner, or "owner TBD".
- **KRs:** baseline, target, latest value (from the KPIs row that tracks the KR), trend against last week, and status based on the weeks left in the 12-week program. Also the KR with the biggest gap.

  The status rule: expected value = baseline + (target − baseline) × week / 12.

  | Progress against expected | Status |
  |---|---|
  | ≥ 90% | On track |
  | ≥ 60% | At risk |
  | Below 60% | Off track |
- **Bottleneck:** this week's bottleneck and action, last week's bottleneck and its Solved? value, and the Live experiments to judge against it.
- **Experiments:**
  - Live experiments, with days to read-out. The read-out date comes from `Read-out: YYYY-MM-DD` in Notes.
  - Experiments ready for a decision.
  - Problems: stale check-ins, two Live tests on one metric, a missing owner, a hypothesis without a number, engineering past its Date Needed By.
  - Learnings logged this week.
- **KPIs:** the Top Level and Why metrics with the biggest week-over-week change, and Action metrics below 80% of their 4-week average.
- **Cash:** runway at net burn, and its change against last month, computed from the Financial Control inputs.

Your judgment adds three things:

- the likely reason for each KPI move, from the experiments or the bottleneck (label it `HYPOTHESIS` unless the sheet shows it)
- whether a Live experiment really targets the bottleneck
- the 3 decisions

## Step 6. The decisions

Name the 3 decisions this meeting must make. For each, give the options and a recommendation. Draw them from:

- KRs that are off track
- experiments ready to decide
- an uncovered bottleneck
- engineering blockers
- runway

## Output

One page, under 350 words, in this order:

1. **Headline**: one sentence on how the week went against the KRs.
2. **KR table**: `KR | Target | Latest | Trend | Status`.
3. **Bottleneck**: this week's bottleneck, whether last week's was solved, and whether an experiment covers it.
4. **Experiments**: live, ready to decide, problems.
5. **KPI moves** worth discussing.
6. **Runway**, if Financial Control has data.
7. **Three decisions**, with a recommendation for each.
8. **Missing data and owners.**

## Format

Plain text by default. If the founder asks, build it as a short slide deck or a shareable page for the team.

## Writing to the sheet (after the meeting)

Read-only by default. When the founder says "write it" after the meeting:

1. Write a plan JSON with `update` blocks for only the cells the meeting decided, each with a reason:
   - Experiments Engine: Decision, Status, Next Step, Last Check-in
   - Bottlenecks: Solved?
2. Dry-run it:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
3. Show the founder the exact old → new cells and wait for their OK.
4. Write only those cells.

## Follow-ups

- **"Draft the W6 mid-program review."** Fill Founder Console's Mid-Program Actual (W6), Status and Comments, proposing values from the KR table. The Mid-Program Progress Score is a formula, so never write it. Write the cells only after the founder approves.
- **"What changed since last week's review?"** Run the script for this week and for the previous week (`--week N-1`), and diff the two outputs.
- **"Write the update for our mentors."** Write 5 lines: the KRs, the bottleneck, the key learning, the decision made, and where help is needed.
- **"Schedule this review every [day] at [time]."** Use the environment's scheduling feature (for example `/schedule` in Claude Code, or scheduled tasks in the app). The scheduled prompt must re-read the connected sheet each time. Confirm the day, time and time zone with the founder before creating it.
