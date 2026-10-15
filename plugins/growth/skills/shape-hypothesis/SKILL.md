---
name: shape-hypothesis
description: Hypothesis shaper for the Growth Room. It turns one experiment idea into a testable experiment, ready to run and to paste into the Experiments Engine. It writes an evidence-based hypothesis with a baseline and target, picks the cheapest build ladder technique, and defines the target, outcome and guardrail metrics, the comparison, the sample size and window, the success and stop rules decided before launch, a read-out date inside the 12-week program, and readiness (assets, tracking, product work, blockers). Use when a founder asks to shape, design, write up or make an experiment testable, write a hypothesis, set the success criteria or sample size for a test, or says "P5" or "hypothesis shaper".
---

# Hypothesis shaper

Turns one idea into a testable experiment, ready to run and to paste into the Experiments Engine.

The output stays at one page plus the row.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Use only figures from the sheet. Missing baselines are TBD; never estimate them.
- One variable per experiment.
- Read-only by default. Never overwrite founder text.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Experiment, comparison, launch, owner | `assets/forms/input.json` with `--room room.json`. |
| Baseline TBD or historical (Step 0) | `assets/forms/baseline.json`. |
| The idea changes more than one variable | A choice between the split variables. Pass them with `--options`. |
| Missing evidence or baselines (C) | An ad-hoc spec. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room (built with `growth:init-room`), connected or attached as .xlsx. Read it with:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --kr KR2 --out room.json
```

If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.

Use these parts of the room:

- Experiments Engine: the idea row, past experiments and learnings
- Impact Map: actor, behavior, metric
- KPIs and the Core Strategy Funnel Map: baselines
- Bottlenecks
- Founder Console: the KR, plus the 12-week dates from `settings.start_date`

**Input.** Use an Experiments Engine row, given as its `#` or sheet row. If the founder describes the idea instead, ask for its Impact ID and KR.

## Step 0. Check the input

1. **One variable.** If the idea changes more than one variable, split it and ask which part to test first.
2. **Baseline.** Find the baseline for the behavior metric:
   - KPIs: `kpis[].last_actual`
   - the Funnel Map: stage volumes and conversion
   - If it is TBD, or only a "Historical reference", say so and ask before using it.
3. **Past experiments.** Find past experiments on the same metric and what they taught:
   ```bash
   python ../init-room/scripts/related_experiments.py room.json --metric "<metric>" --impact IM-xx --kr KR2
   ```

## Step 1. Hypothesis

> "Because we observed [evidence from the sheet, with tab and row], we believe [change] for [segment] will move [behavior metric] from [baseline] to [target] within [days]."

The evidence must be real: a past result, a funnel number, or a customer pattern in the ICP Validation Table. If there is none, label the evidence `HYPOTHESIS` and lower expectations. That means a smaller predicted lift and a directional read only.

## Step 2. Design the test

Follow `references/method.md` for each of these:

- **Technique**: the cheapest build ladder rung that answers the question, and why a more expensive rung is not needed.
- **Metrics**:
  - target: the behavior metric, with its numerator, denominator and window
  - outcome: the KR metric it should move
  - guardrail: what must not get worse (cost, quality, support load or team hours)
- **Comparison**: control group, holdout, matched cohort, or before vs. after.
  - Say which one, and why it is fair.
  - Hold everything else constant: sender, timing, segment and price.
- **Sample and window**: compute them, never guess:
  ```bash
  python scripts/sample_size.py --baseline <rate> --target <rate> --weekly-volume <from KPIs> \
      --design control|before-after --launch YYYY-MM-DD --program-start <settings.start_date>
  ```
  For a fixed set of accounts or pilots, use `--units N` instead. State whether the read will be directional or confident. Never call a small sample proof.
- **Success and stop rules**: decide before launch which result means implement, which means iterate, and which means discard. Add a stop rule if the guardrail breaks.
- **Read-out date**: it must fall inside the 12-week program. The script checks this.

## Step 3. Readiness

- **What must exist to run the test**: assets, lists, tracking events, approvals, partner access.
- **Product work required?** Answer Yes, No or Unsure. If Yes, say what needs to ship, with a product owner and a date needed by, taken from names in the sheet.
- **Blockers**, and the next step for this week.

## Output

**A. The experiment as one Experiments Engine row**, with every column in sheet order and blanks left empty. Generate it with `room_write.py` so the column order is guaranteed. Set the fields as follows:

| Column | Value |
|---|---|
| Experiment Name | verb + object + segment |
| Decision | "Discuss" |
| Status | "Planning" |
| Product Status | "Not Started" |
| Target Metric | With its numerator, denominator and window |
| Notes / Learnings / Decision | The comparison, sample, success and stop rules, and guardrail. End with `Read-out: YYYY-MM-DD`: other skills (scoring, weekly review) read the date from this exact format |
| Impact, Confidence, Ease | Empty, for prioritization |
| ICE Score, Priority Tier | Empty (formula columns) |

**B. Three lines**: what could make this test lie to us, and how the design prevents it.

**C. Questions for the founder**: only missing evidence or baselines that would change the design.

## Writing to the sheet

Read-only by default. When the founder says "write it":

- **The idea already has a row**: use a `fill` block on that sheet row with the shaped fields. `room_write.py` writes only empty cells and reports any cell that already has founder text as a conflict. Never overwrite it; show the conflicts and let the founder decide.
- **The idea has no row yet**: use an `append` block.

Then:

1. Run the dry run and show the exact cells:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
2. Wait for the founder's OK.
3. Apply: through `sheets_updates` for a connected sheet, or with `--apply` for an .xlsx file.

## Connected mode

Re-read the sheet before every answer.
