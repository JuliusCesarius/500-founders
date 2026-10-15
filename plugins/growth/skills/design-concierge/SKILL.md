---
name: design-concierge
description: Wizard of Oz or Concierge test designer for a Growth Room experiment. It tests an experience with real customers before building it, by having people helped by AI do behind the scenes what the product would do. It designs the front stage (the customer journey and the minimum interface), the back stage (who does each step, tools, minutes, quality checks, capacity), the operator scripts and AI prompts, the disclosure and data handling, and the measurement that decides what to automate, iterate or kill. Use when a founder wants to test a feature or service manually before building it, run a concierge MVP or Wizard of Oz, figure out what to automate, find how many customers they can serve by hand, or says "P8" or "wizard of oz".
---

# Wizard of Oz or Concierge designer

Tests an experience with real customers before building it. People, helped by AI, do behind the scenes what the product would do, and the test shows what is worth automating.

The output stays at one page plus the tables and templates.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Never hide human involvement where disclosure is required.
- Use only facts from the sheet. Label time estimates `ESTIMATE` until real times are logged.
- Read-only by default.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Experiment, format, disclosure, capacity | `assets/forms/setup.json` with `--room room.json`. Operator hours are a slider; Concierge or Wizard of Oz are cards. |
| The back stage: steps and minutes | An ad-hoc spec. Use a textarea with one step per line (step, done by, minutes) when the founder knows them; otherwise mark them ESTIMATE. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room, connected or attached as .xlsx. Read it with:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --out room.json
```

If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.

Use these parts of the room, plus one extra source:

- Experiments Engine: the experiment row
- Impact Map: actor, behavior, metric
- Core Strategy: ICP, pains, value props
- The `growth:productize-delivery` delivery map, if there is one: steps, hours and labels. Reuse its measured hours instead of estimating.

**Input:** the experiment as its Experiments Engine row. If the founder describes it instead, ask for three things:

1. the experience to test
2. the segment
3. what we are NOT building yet

## Step 0. Choose the format

| Format | What it means | When to use it |
|---|---|---|
| Wizard of Oz | The customer believes the service is automated; people do the work behind the curtain. | We know the job and want to test whether customers value the outcome. |
| Concierge | The customer knows a person is helping; we learn the job by doing it with them. | We still do not understand the job. |

Pick one and say why. Disclosure rules (Step 3) can force Concierge, or a disclosed Wizard of Oz.

## Steps 1–4

Follow `references/method.md`:

- **Step 1. Front stage**: what the customer sees, step by step from first touch to the result, the minimum interface, and the promise and timing.
- **Step 2. Back stage**: for each step, who does it (AI, a person, or AI drafts and a person reviews), the inputs, the tools and the minutes per customer. Also the operator script and templates, the AI prompts, the quality check, and capacity.
- **Step 3. Disclosure and safety**: what we tell customers, how data is handled, and what happens if we miss the promised timing.
- **Step 4. Measurement**: the per-customer log, the automate signal, the kill signal, and which steps to automate first.

### Capacity, automation ranking and the operator log

These are computed, not estimated by eye. Write the back stage to `backstage.json` (the format is in the script header) and run:

```bash
python scripts/concierge_log.py backstage.json --log-out "<Experiment> operator log.xlsx"
```

The script returns:

- customers per week at 80% operator load
- automation candidates, ranked by operator minutes, with rule-based steps first
- an operator log workbook, with a Summary tab

Give the founder the workbook. If they use Google Sheets, they can upload it to Drive.

## Output

**A. Front stage**: the customer journey, in numbered steps.

**B. Back stage table**:

`Step | Done by (AI, person, AI + review) | Inputs | Tool | Minutes per customer | Quality check`

Mark each time as `ESTIMATE`, or with its source.

**C. Operator script, templates and AI prompts**, ready to use.

**D. Disclosure text**, ready to paste.

**E. Measurement**: the log columns (the workbook), plus the automate, iterate and kill rules.

**F. Update for the Experiments Engine row**:

`Notes / Learnings / Decision | Product Work Required? ("No" if nothing ships) | What Needs to Ship? | Blockers | Next Step`

## Format

If the front stage can be a simple web page, form, calculator or checklist, build it as a shareable web page (an Artifact where available) and give the founder the link. Use an existing tool (Google Forms, a shared doc or sheet, email) before building anything.

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Write a plan JSON:
   - The F cells as a `fill` block, which writes empty cells only.
   - For Notes that already have text, an `update` block with the new text appended, never replaced, plus a reason.
2. Dry-run it:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
3. Show the founder the exact cells and wait for their OK.
4. Apply only those cells.

## Follow-ups

- **"Which step should we automate first?"** Answer from the script's ranking, and from the log once it has real times.
- **"Draft the operator weekly log as a sheet."** That is the `--log-out` workbook.
- **"How many customers can we take this week?"** Answer with the script's capacity, using this week's operator hours.
