---
name: score-experiments
description: Skeptic ICE scoring for the Growth Room's Experiments Engine. It rescores Impact, Confidence and Ease against fixed anchors, arguing for a lower score first, requiring evidence (tab + row) for any Confidence above 3 and any score above 7, and capping Ease at 6 when product work is needed. It then checks the portfolio for unscored clusters, same-metric conflicts, uncovered KRs or bottleneck, and read-outs past week 12, and picks the top 3 to run next with one new experiment per owner. Use when a founder asks to score, rescore, prioritize or rank experiments, check ICE scores, decide what to run next, or says "P6" or "skeptic scoring".
---

# Skeptic scoring

Scores experiments honestly with ICE, so the ranking reflects evidence instead of enthusiasm, and picks what runs next.

The output stays at one page plus the tables.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Do not agree with the founder's scores by default. Every score above 7 needs evidence.
- Use only facts from the sheet. Label assumptions `HYPOTHESIS`.
- Read-only by default.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Which rows to score | `assets/forms/scope.json` with `--room room.json`. It is multi-select over the Planning rows, plus "All Planning rows", and asks for capacity limits. |
| Confirm what runs next (C) | A multi-select of the proposed rows, built with `--options`. |
| Evidence that would move a score by 2 or more (D) | An ad-hoc spec. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room, connected or attached as .xlsx. Read it with:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --out room.json
```

If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.

Use these parts of the room:

- Experiments Engine: the rows to score, plus past results and learnings
- Impact Map
- Bottlenecks: this week
- Founder Console: KRs and their gaps
- KPIs

**Rows to score:** the row numbers the founder gives, or "all rows with Status Planning".

## Rubric (1–10; use the anchors)

**Impact**: how much the experiment moves the KR if it works.

| Score | Anchor |
|---|---|
| 1–3 | Nudges a metric that is not on the Impact Map or KPIs. |
| 4–6 | Moves a Why metric for one segment or one actor. |
| 7–8 | Moves the behavior behind this week's bottleneck. |
| 9–10 | Directly moves the KR metric with the biggest gap. |

**Confidence**: how sure we are it will work, based on evidence we hold.

| Score | Anchor |
|---|---|
| 1–3 | Gut feel, an idea from a meeting, or "a competitor does it". |
| 4–6 | Customer quotes, a similar past experiment elsewhere, or a pre-test. |
| 7–8 | Our own funnel data, or a past experiment of ours that points the same way. |
| 9–10 | We already ran a version of it and it worked. |

**Ease**: how fast and cheap it is to run.

| Score | Anchor |
|---|---|
| 1–3 | Weeks of engineering or partner work. |
| 4–6 | A few days, some product work or approvals. |
| 7–8 | No code; live this week. |
| 9–10 | Live tomorrow with what we have. |

## Step 1. Rescore every row

For each row:

1. Argue for a lower score first, in one line. Then settle on the score the evidence supports.
2. Cite the evidence for Confidence as a tab and row, such as an Experiments Engine row with Result Supported, a KPIs row, a Funnel Map stage, or an ICP Validation Table learning. With no evidence, Confidence is 3 or lower.
3. Use `../init-room/scripts/related_experiments.py` to find past experiments that support or contradict the row.
4. If Product Work Required? is Yes or Unsure, Ease cannot be above 6.

Write the scores to `scores.json` (the format is in the script header), then run:

```bash
python scripts/score_check.py room.json scores.json --plan plan.json
```

The script rejects any score that breaks a rule. Fix the scores and run it again; never work around it.

## Step 2. Check the portfolio

The script flags:

- clusters of rows with identical scores
- two experiments on the same target metric that would run at the same time
- KRs with no experiment in the top 5
- rows that cannot read out inside the 12-week program, based on the `Read-out: YYYY-MM-DD` date in Notes

One check is yours: judge whether any top-5 row actually attacks this week's bottleneck.

## Step 3. Recommend what runs next

The script proposes the top 3, with at most one new experiment per owner and skipping owners who already run a Live test. Confirm capacity with the founder. Then list the rows to park or drop, each with a one-line reason.

## Output

**A. Scoring table** (the script's table):

`Row # | Experiment Name | Our I, C, E | Your I, C, E | ICE | Priority Tier | Main reason for the change | Evidence (tab + row)`

Priority Tier is High if ICE ≥ 8, Medium if ICE ≥ 6, and Low otherwise.

**B. Portfolio flags**: clusters, conflicts, the uncovered KRs or bottleneck, and too-slow rows.

**C. Run next**:
- the top 3, each with its owner and start week
- the park or drop list

**D. Questions for the founder**: only evidence that would change a score by 2 or more.

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Dry-run the plan the script wrote. It contains `update` blocks for Impact, Confidence and Ease only:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
2. Show the exact old → new cells per row and wait for the founder's OK.
3. Apply: through `sheets_updates` for a connected sheet, or with `--apply` for an .xlsx file.

ICE Score and Priority Tier are formulas; never overwrite them. The script and `room_write.py` both refuse to.

## Connected mode

Re-read the sheet before every answer.
