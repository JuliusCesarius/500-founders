---
name: find-bottleneck
description: Weekly bottleneck finder for the Growth Room. It finds the single funnel stage where the startup loses the most progress toward its main KR this week, tries to disprove it (denominator changes, segment or channel mix, outliers, small samples, timing), explains it through an actor's behavior, picks one action with one owner, and logs it as this week's Bottlenecks row (plus an Experiments Engine row if nothing targets it). Use when a founder asks what the bottleneck is, where the funnel is leaking, why a KR is off track, what to focus on this week, whether last week's bottleneck is solved, which channel causes a drop, or says "P3" or "bottleneck finder".
---

# Bottleneck finder

Finds the one stage where the startup loses the most progress toward its main KR this week, proves it with data, and logs it in the Bottlenecks tab.

The output stays at one page plus the tables.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Use only figures from the data. Missing stages are TBD; never estimate them.
- One bottleneck per week. If two candidates look equal, pick the one closer to the KR in the funnel and say why.
- Read-only by default. Never overwrite past weeks.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| KR, window and data source | `assets/forms/setup.json` with `--room room.json`. It offers the KRs plus "biggest gap" as cards, a weeks slider, and a CRM export dropzone. |
| Mixed stages or windows (Step 0) | A choice: Confirm as is / Use only source X / Stop. |
| Data to collect (E) | An ad-hoc spec, only if confidence is low. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

- **Required:** the Growth Room (built with `growth:init-room`), connected or attached as .xlsx. Use these parts of it:
  - Core Strategy: Funnel Map and Growth Engine channels
  - KPIs: weekly actuals
  - KPIs with % change
  - Founder Console: KRs
  - Bottlenecks: past weeks
  - Experiments Engine
- **Optional:** a CRM, analytics or product export for the same period. If such a tool is connected, read it directly.
- **The KR to protect:** a KR# from Founder Console, or "the growth KR with the biggest gap to target". For the second option, compute the gap from each KR's baseline, target and latest actual. If those numbers are TBD, list the candidate KRs and ask the founder which one.

Read the room:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --kr KR2 --out room.json
```

If `structure_problems` is not empty, stop and tell the founder to run `growth:init-room` Mode B first.

## Step 0. Check the data

1. Confirm the funnel stages, their definitions, and one cohort and observation window (`core_strategy.funnel`). If the stages mix sources or windows, say so and **stop until the founder confirms**.
2. List the stages whose volume is TBD or missing. Do not estimate them.
3. Flag any historical references entered as weekly actuals. Run `../init-room/scripts/validate_growth_room.py`: its Quality section lists them.

## Step 1. Find the drop

Use `scripts/funnel_drop.py`. The default window is the last 4 complete weeks against the 4 before them; use `--weeks N` to change it.

**With a CRM or analytics export (preferred).** Conversion is cohort-based, which makes it more accurate.

1. Turn the export into `events.csv`, with one row per entity per stage reached. Columns: `entity_id, stage, date`, plus `segment`, `channel` and `amount` if the export has them.
2. Run:
   ```bash
   python scripts/funnel_drop.py records --csv events.csv --stages "Lead,Demo,Pilot,Customer" \
       --end <last day of last week> --weeks 4 --by segment --targets "Demo=0.3,..."
   ```
   Take the targets from the Funnel Map's Target % column. Run it again with `--by channel`.

**With the Growth Room only.**

1. Map each funnel stage to the KPIs row that counts it weekly, and to its Funnel Map row for the target. Write the mapping to `stages.json` (the format is in the script header). A stage with no weekly KPI row stays TBD. Do not invent a mapping.
2. Run:
   ```bash
   python scripts/funnel_drop.py series --room room.json --map stages.json --weeks 4
   ```
   In this mode, conversion is window-based, not cohort-based. Say so in the output.

The script:

- ranks the stage pairs by gap to target and by change against the prior period
- names the biggest drop
- runs the mechanical disproof checks

Do not recompute its numbers by hand.

## Step 2. Try to disprove it

Run every check in `references/method.md`, both the script's checks and the ones that need your judgment. If any check fails, label the bottleneck **UNCONFIRMED** and name the data needed to confirm it (output E).

## Step 3. Explain it

- **Actor and behavior.** Name the actor whose behavior explains the drop (buyer, champion, end user, blocker or our team), with the evidence row. If the Impact Map tab has an impact for this KR that matches, use its Impact ID.
- **KR at risk.** Say which KR it threatens and by how much, using only numbers from the sheet.
- **History.** Say whether it repeats a past Bottlenecks week, and whether that week's action worked (Solved?).
- **Existing experiments.** List the Experiments Engine rows that already target it. If none do, say so.

## Step 4. Choose the action

- Choose one action for this week, with one owner. Use the cheapest build ladder rung that could move the stage:

  | Rung | Approach |
  |---|---|
  | 1 | Talk |
  | 2 | By hand |
  | 3 | Existing tools |
  | 4 | AI prototype |
  | 5 | Limited release |
  | 6 | Full build |

- Pick the owner from names in the sheet: the KR owner or the experiment owners.
- If the bottleneck cannot be measured well, the action is to fix tracking first.

## Output

**A. Funnel table**:

`Stage | Volume | Conversion % | Target % | Gap | Change vs prior period | Data quality (OK, partial, TBD)`

**B. Three lines**:
1. The bottleneck.
2. The actor and the behavior.
3. Confidence (high, medium or low) and why.

**C. Bottlenecks row, ready to paste**:

`Week | Biggest Bottleneck | Why it matters? | Action (owner: action) | Solved?`

- Week: `bottlenecks.current_week`.
- Solved?: "Not assessed".

**D. If no experiment targets it**: one Experiments Engine row, with every column in sheet order and blanks left empty. Generate it with `room_write.py`. Set the fields as follows:

| Column | Value |
|---|---|
| Recommended By | "Bottleneck finder" |
| Decision | "Discuss" |
| Status | "Planning" |
| Product Status | "Not Started" |
| KR # | Filled |
| Impact ID | Filled when an impact matches |
| Impact, Confidence, Ease | Empty |
| ICE Score, Priority Tier | Empty (formula columns) |

**E. Data to collect before next week**, if confidence is low.

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Write a plan JSON:
   - The C row as a `fill` on Bottlenecks, sheet row = `current_week + 1`, with the values Biggest Bottleneck, Why it matters?, Action (owner: action) and Solved?.
   - The D row as an `append` to Experiments Engine.
2. Run the dry run:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
3. Show the founder the exact cells. If this week's row already has a bottleneck, the dry run reports a conflict and writes nothing to it. Never overwrite a past or current week. Ask the founder how to proceed instead.
4. Wait for their OK.
5. Apply: through `sheets_updates` for a connected sheet, or with `--apply` for an .xlsx file.

## Connected mode and follow-ups

Re-read the sheet before every answer. Typical follow-ups:

- **"Is last week's bottleneck solved?"** Compare that week's stage conversion with the current one. Answer Yes, Partly or No, and suggest that value for its Solved? cell.
- **"Which channel causes this drop?"** Re-run the script with `--by channel` (records mode) or with the channel rows (series mode).
- **"Re-run with only ICP A."** Filter `events.csv` to that segment and re-run. Say that the sample is smaller.
