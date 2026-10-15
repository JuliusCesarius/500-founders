---
name: generate-ideas
description: Idea generator and classifier for the Growth Room. It generates 15 experiment ideas that could change one behavior behind this week's bottleneck, spread across product, service and pitch, with at least 3 aimed at blockers or customer-side friction. Each idea is classified by risk tested, build ladder rung, layer and engineering need, and checked against past experiments. Ideas that cannot work are dropped, and the top 3 come out as Experiments Engine rows. Use when a founder asks for experiment ideas, ways to fix a bottleneck, growth ideas for a behavior or Impact ID, the cheapest thing to try this week, more ideas for a blocker, or says "P4" or "idea generator".
---

# Idea generator and classifier

Generates experiment ideas that could change one behavior behind this week's bottleneck, classifies them, and picks the ones worth shaping into experiments.

The output stays at one page plus the tables.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Use only facts from the sheet as evidence. Label assumptions `HYPOTHESIS`.
- Never invent past results, volumes or customer quotes.
- Read-only by default.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Bottleneck and behavior (input) | `assets/forms/input.json` with `--room room.json`. The bottleneck weeks and Impact IDs become cards; it also asks for constraints. |
| Which ideas become rows (after Step 3) | `assets/forms/pick.json` with `--room room.json --options "picks=#3 …\|#7 …\|#11 …"`. Pass your top 3 plus any idea the founder may prefer; it is multi-select. |
| Questions that change the top 3 (D) | An ad-hoc spec. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room (built with `growth:init-room`), connected or attached as .xlsx. Read it with:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --kr KR2 --out room.json
```

If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.

Use these parts of the room:

- Bottlenecks: this week's row
- Impact Map: actor, behavior, metric
- Core Strategy: ICPs, pains, value props, buying triggers, channels
- Experiments Engine: past and live experiments, with results and learnings
- KPIs

**Input.** Use the bottleneck week number. If the founder describes the situation instead, ask for these five things:

1. the bottleneck
2. the actor
3. the behavior needed
4. the Impact ID
5. the KR

## Step 0. Check the input

1. **The behavior must be observable and have a metric.**
   - Look for a matching row in `impact_map.rows`, or a KPIs row.
   - If the behavior is a feeling or a feature, or its metric is `NOT TRACKED`, stop.
   - Suggest running `growth:map-impact` for this KR first.
2. **Read the past experiments on the same behavior or metric:**
   ```bash
   python ../init-room/scripts/related_experiments.py room.json --metric "<behavior metric>" --impact IM-xx --kr KR2 > related.json
   ```
   Do not repeat a disproved idea unless you say what is different this time.

## Step 1. Generate 15 ideas

Follow `references/method.md`. The constraints are:

- Spread the ideas across three layers:
  - product: what they use
  - service: how we deliver
  - pitch: how we sell or explain it
- Favor ideas that run without engineering.
- Each idea changes one variable only.
- At least 3 ideas target the blocker or customer-side friction, not only the buyer.
- Use the customers' own words from the Core Strategy pains and value props, not generic marketing language.

## Step 2. Classify

Write the ideas to `ideas.json`, one object per idea. The fields are documented in `scripts/check_ideas.py`.

`Idea | Risk tested (demand, value, usability, feasibility, viability) | Lowest build ladder rung | Layer | Growth work or product work | What engineering must ship (or "nothing") | Similar past experiment (row # and result, or "none")`

Build ladder:

| Rung | Approach |
|---|---|
| 1 | Talk |
| 2 | By hand |
| 3 | Existing tools |
| 4 | AI prototype |
| 5 | Limited release |
| 6 | Full build |

## Step 3. Filter

```bash
python scripts/check_ideas.py ideas.json --related related.json
```

The script handles the mechanical part:

- sorts the ideas by rung
- drops ideas that change no behavior, need more than 12 weeks to read, or repeat a disproved test without a change
- flags conflicts with a Live experiment on the same target metric
- warns when a generation rule is broken

If it warns, fix the list (for example, add more blocker ideas) and run it again.

Then pick the top 3: the best mix of low rung, direct link to the behavior, and fast read-out. Give one line of why for each.

## Output

**A. Idea table**: the script's table, sorted by rung, lowest first.

**B. Dropped ideas**, each with a one-line reason.

**C. The top 3 picks as Experiments Engine rows**, with every column in sheet order and blanks left empty. Generate them with `room_write.py` so the column order is guaranteed. Set the fields as follows:

| Column | Value |
|---|---|
| Experiment Name | verb + object + segment |
| Metric It May Impact | The behavior metric |
| KR # | Filled |
| Impact ID | Filled |
| Recommended By | "Idea generator" |
| Decision | "Discuss" |
| Status | "Planning" |
| Product Status | "Not Started" |
| Product Work Required? | Yes or No |
| What Needs to Ship? | From the classification |
| Next Step | The rung-level first action |
| Hypothesis | Empty, for `growth:shape-hypothesis` |
| Impact, Confidence, Ease | Empty, for prioritization |
| ICE Score, Priority Tier | Empty (formula columns) |

**D. Questions for the founder**: only missing information that would change the top 3.

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Put the C rows in a plan JSON as an `append` to Experiments Engine.
2. Run the dry run and show the exact cells:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
3. Wait for the founder's OK.
4. Apply: through `sheets_updates` for a connected sheet, or with `--apply` for an .xlsx file.
5. Add rows only.

## Connected mode and follow-ups

Re-read the sheet before every answer. Typical follow-ups:

- **"Give me 5 more ideas only for the blocker."** Generate them, then run `check_ideas.py` again on the full list.
- **"Which idea is cheapest to run this week?"** Answer with the lowest rung and fastest read-out among the kept ideas, plus its first concrete step.
- **"Rewrite idea 7 for ICP B."** Use ICP B's pains, value props and buying trigger from Core Strategy. Change only the segment and keep the variable the same.
