---
name: assess-room
description: Strategic assessment of the whole Growth Room. It builds on the init-room validation and rates each area (Strategy, Goals, Measurement, Focus, Experiments, Learning loop, Cash) as Missing, Draft, Working or Compounding, with evidence from the sheet. It shows where the founder is in the process (setup, foundations, weekly loop) and recommends the next skill to run, with the reason. Called by growth:help-me to decide what to do next, and usable directly. Use when a founder asks how they are doing, what to do next, where they are in the process, how mature or healthy their Growth Room is, what is missing, or says "assess my room" or "where am I".
---

# Assess the Growth Room

Answers three questions from the sheet:

1. How mature is each area?
2. Where is the founder in the process?
3. Which skill should run next, and why?

The output stays at one screen: the table, the loop position, and the next skills.

## Rules

- Use only facts from the sheet. Every level and every recommendation cites its evidence.
- Do not fix anything here. The assessment points to the skill that fixes it.
- Read-only.
- Ask the founder through forms and choices, not plain-text questionnaires. Follow `../init-room/references/asking.md`.

## Steps

1. **Get the room.**
   - Connected Google Sheet: export it as .xlsx through Drive.
   - Otherwise: ask for the link or an .xlsx upload, as a form with a dropzone.
   - No room yet: stop and return "Next: `growth:init-room` (Mode A)".
2. **Run the assessment:**
   ```bash
   python scripts/assess_room.py "<file>.xlsx" [--today YYYY-MM-DD]
   ```
   The script reports:
   - structure problems first. If there are any, the only next step is `growth:init-room`.
   - the maturity per area, with evidence and what moves each area up one level
   - an overall maturity %
   - the loop position
   - up to 5 next skills, ranked
3. **Add judgment.** The rules are in `references/maturity.md`. Adjust a recommendation only when the sheet shows something the script cannot see, and say why. For example, the bottleneck exists but no experiment really attacks it, which points to `growth:generate-ideas`.
4. **Report.**

## Output

**A. Maturity table**:

`Area | Level | Evidence | To level up`

**B. One line**: overall maturity % and the loop position (Setup, Foundations or Weekly loop, plus the step).

**C. Next step**: the first recommended skill, its reason, and what it will produce. Then the next 2 to 4 as a short list.

**D. A choice** (see `../init-room/references/asking.md`):

| Option | When |
|---|---|
| Run the next skill now | Always |
| Show me the area details | Always |
| Something else | Always |
| See the fix list | Only when there are structure or completeness problems; it runs `growth:init-room` Mode B. |

## When called by growth:help-me

Return the result as is. Do not end with the choice in D: `help-me` asks the founder in its own words. Pass along the JSON (`--json`) when `help-me` needs specific fields, such as the weakest area to teach first.
