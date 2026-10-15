---
name: map-impact
description: Build an impact map for one Growth Room KR. It identifies who outside the team must change behavior (buyers, champions, end users, blockers), which observable behavior and metric shows it, which existing experiments and bottlenecks target each behavior, and which new test-first deliverables fill the gaps. The output is Impact Map rows, re-links for existing experiments, and paste-ready Experiments Engine rows. Use when a founder asks to map a KR, build or update an impact map, find out who has to change behavior to hit a goal, link experiments to KRs, or says "P1" or "impact map builder". Requires a Growth Room built with growth:init-room.
---

# Impact Map builder

Maps one KR from the Growth Room to the actors whose behavior must change and the behaviors that show it, links what already exists, and proposes the missing tests.

Use the Growth Room IDs everywhere:

| Item | ID format |
|---|---|
| Objectives and KRs | O# / KR#, from Founder Console |
| Experiments | Experiments Engine `#`, plus the sheet row |
| Bottlenecks | Week N |
| Impacts | IM-01, IM-02… |

The deterministic work is done by the scripts in the `init-room` skill of this plugin: `../init-room/scripts/` relative to this file.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Use only facts in the sheet. Label everything else `HYPOTHESIS`.
- Never invent baselines, volumes, deal sizes or conversion rates. Write `TBD`.
- Use names exactly as they appear in the sheet. Do not add new ones.
- The skill is read-only by default. See "Writing to the sheet" below.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Pick the KR to map (Step 0) | `assets/forms/goal.json` with `--room room.json`. The KRs become cards; it also asks for extra context. |
| Not a growth KR | A choice between the growth KRs from `krs`. Pass them with `--options`. |
| Questions for the founder (E) | An ad-hoc spec: one group per question, using choices whenever the answer is one of a few values. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Inputs

1. **The Growth Room.** Use the Google Drive or Sheets connector (recommended: export it as .xlsx through Drive) or an attached .xlsx export.
2. **The goal**: a KR exactly as written in Founder Console (for example "KR2" or "KR2. Demos held per week"). If the founder did not name one, list the KRs and ask.

## Step 0. Read the room and check the goal

1. Read the room:
   ```bash
   python ../init-room/scripts/read_room.py "<file>.xlsx" --kr KR2 --out room.json
   ```
2. If `structure_problems` is not empty, stop. Tell the founder to run `growth:init-room` in Mode B first, and list the problems.
3. If `goal.found` is false, stop. List the KR ids that do exist.
4. Check that the goal is a growth goal: someone outside the team must change behavior to hit it (a customer, partner, user or buyer). Fundraising, cash, data room and internal tooling KRs fail this check. In that case, stop and name the growth KR from `krs` that should be mapped instead.
5. If `goal.kr.baseline_status` is not `number`, continue, but label the map **DRAFT**. Every Impact Map row gets Status `Draft`, and "Set the W0 baseline for KR#" becomes deliverable #1.
6. If `goal.existing_impacts` is not empty, start from those rows. Keep their Impact IDs, and show what changed as added, edited or dropped. New impacts take ids from `impact_map.next_id` upward. Never reuse an id.

## Steps 1–5

Follow `references/method.md`:

1. **Actors**: at most 6, each tagged with a type and backed by evidence.
2. **Behaviors**: 1–2 per actor, each with a metric and its current value.
3. **Link what exists**: map every experiment and bottleneck to a behavior, and list the orphans.
4. **New deliverables**: only for behaviors that have no experiment.
5. **Challenge the map.**

## Output

**A. Impact Map rows**, in the tab's column order:

`Goal (KR#) | Impact ID | Actor | Actor type | Evidence (tab + row) | Behavior change | Metric | Current value | Status`

**B. Existing experiments to re-link**, one row per experiment:

`Row # | Experiment Name | KR # | Impact ID`

If an experiment is an orphan, put "orphan: keep, re-scope or drop" in place of the link, plus one line on why.

**C. New Experiments Engine rows**, with every column in sheet order and blanks left empty. Generate them with `room_write.py` (below) so the column order is guaranteed. Set the fields as follows:

| Column | Value |
|---|---|
| Recommended By | "Impact map" |
| Decision | "Discuss" |
| Status | "Planning" |
| Product Status | "Not Started" |
| KR # and Impact ID | Filled |
| Hypothesis | The Growth Room hypothesis format, with TBD for anything the sheet does not hold |
| Impact, Confidence, Ease | Empty, for the prioritization skill |
| ICE Score, Priority Tier | Empty (formula columns) |

**D. Top 5 challenges**, most important first.

**E. Questions for the founder**: only missing data that would change the map.

## Writing to the sheet

The skill is read-only by default. When the founder says "write it":

1. Write a plan JSON with the A rows and C rows as `append` blocks and the B re-links as `fill` blocks. The format is in `../init-room/scripts/room_write.py`.
2. Run a dry run:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
   The dry run prints:
   - the exact cells to write
   - conflicts: cells that already have data, which are never overwritten
   - paste-ready tab-separated rows
   - `sheets_updates` for a Sheets connector
3. Show the founder the planned cells and the conflicts. Wait for their OK.
4. Apply only what they approved:
   - **Connected sheet:** send `sheets_updates` through the Sheets connector. Write only those ranges, and skip `null` cells.
   - **.xlsx file:** re-run with `--apply`. Give the founder the updated file to upload.
5. Add rows and fill empty cells only. Never overwrite or delete founder data.

Even when nothing is written, use the paste-ready rows from the dry run for output C.
