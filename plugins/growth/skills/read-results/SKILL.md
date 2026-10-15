---
name: read-results
description: Impact check, decision and log for a finished Growth Room experiment. It restates the pre-set success rules, reads the per-unit results against the comparison group (effect, interval, p-value, read strength), checks whether the change is real (tracking, mix, outliers, sample size, timing), sizes what it means for the KR gap, and decides Supported / Partially supported / Disproved / Inconclusive with Implement, Iterate, Discard or Investigate. It then logs the learning in the Experiments Engine, Impact Map and Bottlenecks. Use when a founder asks to read, analyze or evaluate experiment results, decide what to do after a test, log a learning, close out an experiment, or says "P9" or "impact check".
---

# Impact check, decision and log

Reads the result of a finished experiment honestly, decides what to do next, and logs the learning in the Growth Room so it compounds.

The output stays at one page plus the tables.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Use only figures in the data. List anything you could not verify.
- Never call a small or uncontrolled result proof.
- A disproved hypothesis is a result, not a failure. Log what it taught.
- Read-only by default.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Experiment, results file, design, other changes | `assets/forms/input.json` with `--room room.json`. The experiments listed are those with Status Live or Analyzing. |
| Decide (Step 4) | `assets/forms/decision.json`, after you show your recommendation in the message text. |
| Unverifiable checks | An ad-hoc spec with one question per check you could not verify. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room, connected or attached as .xlsx. Read it with:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --kr <KR> --out room.json
```

If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.

Use these parts of the room:

- Experiments Engine: the experiment row, with its hypothesis, target metric, predicted results, and the notes holding the comparison, sample, success and stop rules
- Impact Map
- KPIs and KPIs with % change
- Founder Console: the KR
- Bottlenecks

**Results data:** an export with per-unit results, segments and the comparison group. If a CRM, analytics or product tool is connected, read the results from it instead.

**Input:** the experiment, as its Experiments Engine row.

## Step 0. Check the setup

1. Restate five things from the row: the hypothesis, the target metric, the comparison, the success rule, and the read-out date (`Read-out: YYYY-MM-DD` in Notes).
2. If the success rules were not set before launch, say so. Judge against Predicted Results instead, and lower your confidence.
3. If the data does not include the comparison group, stop and ask for it. The script refuses to run without it.

## Step 1. What happened

Turn the export into `results.csv`:

- Required columns: `unit_id, group, value`, plus `metric` when one file holds several metrics.
- Optional columns: `segment`, `channel`, `amount`.
- Use 0/1 values for yes/no behaviors.

Then run:

```bash
python scripts/readout_stats.py results.csv --treatment B --control A \
    --roles "<target metric>=target,<KR metric>=outcome,<guardrail>=guardrail" --by segment
```

For a before/after design, use `--control before --treatment after --design before-after`.

Name the actor and the behavior from the Impact Map: who changed behavior, and how.

## Step 2. Is the change real?

The script reports:

- the read strength (anecdotal under 30 units per group, confident at p < 0.05, directional at p < 0.20)
- one unit driving the result
- segment or channel mix differences between the groups

Check the rest by judgment, using `references/method.md`:

- denominator or tracking changes during the test
- novelty or timing effects
- anything else that changed at the same time

State what you could not verify.

## Step 3. Does it matter?

- **Effect on the KR:** how much of the gap to target this result closes. Use only sheet numbers: the KR baseline, target and latest value, and the funnel conversion. If any input is TBD, the effect is TBD.
- **Cost to keep it running:** team hours, money and the guardrail's change.

## Step 4. Decide

- **Result:** Supported, Partially supported, Disproved or Inconclusive, judged against the success rule set before launch.
- **Decision:**
  - Implement: what must ship, the owner, and whether it needs engineering.
  - Iterate: the one variable to change.
  - Discard: what was learned that saves future work.
  - Investigate: the data needed.

## Output

**A. Results table**:

`Metric (target, outcome, guardrail) | Before | After | Comparison | Change | Denominator`

Use the script's numbers.

**B. Validity checks**:

`Check | Pass, fail or unknown | Note`

**C. Three lines**:
1. What happened.
2. Whether it is real.
3. What it means for the KR.

**D. Update for the Experiments Engine row**:

| Column | Value |
|---|---|
| Actual | The measured result |
| Result | Supported, Partially supported, Disproved or Inconclusive |
| Notes / Learnings / Decision | "Tested: … Happened: … Next: …", appended to the existing notes |
| Status | "Done" |
| Next Step | The next action |
| Last Check-in | Today |

**E. Follow-ups**, only where relevant:

- **Impact Map:** the impact's Status (Active, or Retired for a disproved behavior), or the Current value of its metric.
- **Bottlenecks:** Solved? (Yes, Partly or No) for the related week.
- **Experiments Engine:** one new row if the decision is Iterate, with every column in sheet order and blanks left empty. Generate it with `room_write.py`. Recommended By is "Impact check" and Decision is "Discuss".

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Build a plan JSON:
   - D as a `fill` block for empty cells (Actual, Result).
   - `update` blocks for the cells this brief changes: Status, Next Step, Last Check-in, Notes with the text appended, Impact Map Status or Current value, and Bottlenecks Solved?. Each `update` block needs a reason.
   - The Iterate row as an `append` block.
2. Dry-run it:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
3. Show the founder the exact old → new cells and wait for their OK.
4. Write only those cells.

## Follow-ups

- **"Split the result by ICP."** Re-run the script with `--by segment`, and give the per-segment read strength.
- **"What would it take to make this conclusive?"** Run `../shape-hypothesis/scripts/sample_size.py` with the observed control rate and effect.
- **"Draft the update for our weekly review."** Write three lines in the weekly review's terms: the KR, the row #, and the decision.
