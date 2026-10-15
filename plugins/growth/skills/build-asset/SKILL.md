---
name: build-asset
description: Test asset builder for a Growth Room experiment. It drafts the one asset the test needs (landing page, outreach sequence, demo script, pricing or offer page, one-page proposal, in-product message, calculator or event invite) in the buyer's own words from Core Strategy, aimed at the Impact Map actor, with one CTA tied to the target metric. It also builds a variant that differs only in the variable under test, plus tracking, a fair A/B split and an optional persona pre-test. Use when a founder asks to write or build the copy, email, outreach, landing page, script, offer or proposal for an experiment, make an A/B variant, or says "P7" or "test asset builder".
---

# Test asset builder

Drafts the one asset an experiment needs, aligned to the hypothesis, the buyer's words and the brand, plus a clean variant for comparison.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Use only claims the company can back up. Never make up numbers, customer names, logos or testimonials.
- Keep company and customer names exactly as they appear.
- Read-only by default.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Experiment, asset type, brand, pre-test | `assets/forms/brief.json` with `--room room.json`. The 8 asset types are cards; brand files go in the dropzone. |
| The variable under test is unclear (Step 0) | A choice between the candidate variables (headline, value prop, CTA, offer, price, format). |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room, connected or attached as .xlsx. Read it with:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --out room.json
```

If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.

Use these parts of the room:

- Experiments Engine: the experiment row, with its hypothesis, target metric, segment and notes
- Core Strategy: the ICP, pains, value props, buying trigger, buyer and champions, and "Who we are NOT for"
- Impact Map: actor and behavior

**Optional data:** the brand or design system, past assets that worked, and customer call notes or quotes. If Drive or a design system is connected, read them directly.

**Input:**
- the experiment, as its Experiments Engine row
- the asset type: landing page, outreach sequence (email or LinkedIn), demo script, pricing or offer page, one-page proposal, in-product message, calculator or interactive tool, or event invite

## Step 0. Check the input

1. The row must have a hypothesis, a target metric and a segment. If any is missing, stop and suggest running `growth:shape-hypothesis` first.
2. Name the one variable the test changes. The asset and its variant may differ only in that variable.

## Step 1. Draft the asset (version A)

Follow `references/writing.md`. In short:

- Lead with the outcome the buyer pays for, in their words. Quote the Core Strategy pain and value prop cells, plus any customer notes.
- Write for one reader: the actor on the Impact Map.
- Use one call to action, tied directly to the target metric.
- No generic phrases.
- For outreach, add one `[HOOK]` slot per account. A person writes that line from a real trigger: news, a hire, a tender, a regulation or a post. Never invent the trigger.
- Keep to the length limits:
  - subject line under 50 characters
  - outreach under 120 words
  - page hero under 20 words
- If a brand or design system is available, follow its voice and visual rules.

## Step 2. Build the variant (version B)

- Change only the variable under test: headline, value prop, CTA, offer, price or format. Keep everything else identical.
- Name the versions A and B, and say in one line what differs.

Lint both versions, and fix every `FIX` line before showing them:

```bash
python scripts/asset_lint.py --type <type> A.<ext> B.<ext>
```

The script checks:
- length limits and banned phrases
- the `[HOOK]` slot
- the number of CTAs
- every sentence with a number, which must trace back to a sheet row or a source; otherwise remove it
- that A and B differ in one place only

## Step 3. Make it runnable

- **Tracking:** the link, UTM, form field or event that records the target metric for each version. Generate the UTM links with:
  ```bash
  python scripts/asset_lint.py --utm <url> --campaign exp-<row#>
  ```
- **Split:** how to assign A and B fairly: random by account, in the same week, from the same sender, to a matched segment.
- **Pre-test (optional):** role-play a skeptical buyer from the ICP and have them react to both versions. Flag any confusing lines. This sharpens the asset; it is never evidence. Never record it as a result.

## Output

**A. Version A**, complete and ready to use.

**B. Version B**, complete, with the one difference stated.

**C. Tracking and split instructions**, in 5 lines at most.

**D. Pre-test notes** (if run): the lines to fix before launch.

**E. Update for the Experiments Engine row**:

`Notes / Learnings / Decision (what A and B are, and how they are split) | What Needs to Ship? | Next Step`

Append to the existing Notes; never replace them.

## Format

- **Landing page, calculator or interactive tool:** build it as a shareable web page, as an Artifact where available. Follow the brand or design system if one is available. Include the tracking parameters.
- **Pitch or proposal:** build it as slides or a doc.
- **Outreach, scripts and messages:** plain text, ready to paste.

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Write a plan JSON:
   - What Needs to Ship? and Next Step as a `fill` block, which writes empty cells only.
   - Notes only if the cell is empty. If Notes already has text, use an `update` block whose value is the old text plus the new text appended, and give a reason.
2. Run the dry run:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
3. Show the founder the exact cells and wait for their OK.
4. Apply only those cells.

## Follow-ups

- **"Make it shorter."** Cut it, re-lint, and keep A and B different in the same variable.
- **"Rewrite for the champion instead of the buyer."** Use the champion from Core Strategy and the Impact Map. Change the reader, not the variable under test.
- **"Translate to Arabic, keep the hook slots."** Translate both versions and keep `[HOOK]` and the CTA. Note that the length limits apply to the translated text.
