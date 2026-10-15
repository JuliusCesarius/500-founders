---
name: tag-feedback
description: Feedback tagger for the Growth Room. It turns a period's customer feedback from every channel (tickets, call notes, transcripts, surveys, chats, sales notes, app reviews) into tagged, de-duplicated items with personal data removed. It groups them into themes counted by distinct accounts (never mentions), links themes to Impact IDs, KRs and live experiments, separates what customers say from what usage shows, flags loud non-ICP feedback, and lists who is waiting for a reply. It logs everything in a Feedback Log tab. Use when a founder asks to tag, analyze, summarize or theme customer feedback, support tickets, call notes or reviews, find what customers are asking for, or says "P11" or "feedback tagger".
---

# Feedback tagger

Turns customer feedback from every channel into tagged, counted themes linked to goals and experiments, so feedback drives decisions instead of piling up.

The output stays at one page plus the tables.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Count accounts, not mentions.
- Never invent quotes, accounts or counts.
- Personal data stays out unless the founder asks otherwise.
- Read-only by default.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Period, sources, files, names | `assets/forms/setup.json`. |
| Loop list owners (D) | An ad-hoc spec with one choice per waiting account, using `--options` with the owners from the sheet. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data

The Growth Room, connected or attached as .xlsx. Read it with:

```bash
python ../init-room/scripts/read_room.py "<file>.xlsx" --out room.json
```

If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.

Use these parts of the room:

- Impact Map: actors, behaviors, Impact IDs
- Experiments Engine: live experiments
- Core Strategy: ICPs, pains, "Who we are NOT for"
- KPIs
- Founder Console: KRs

**Feedback for the period:** attached files, or items read directly from a connected support desk, CRM, call recorder, email or Drive.

**Feedback Log:** use the room's Feedback Log tab if it exists (`feedback_log.present`). If not, the first write creates it (see "Writing to the sheet").

## Step 0. Clean the data

1. Put every item in `raw.csv`, one row per item, with the columns `date, channel, account, text`.
2. Run:
   ```bash
   python scripts/feedback_prep.py clean raw.csv --room room.json [--names names.txt] [--keep-accounts] > items.json
   ```
   The script does the following:
   - Removes emails, phone numbers, links and ID-like numbers, plus every name listed in `names.txt`. Put in that file the people's names you see in the items.
   - Replaces account names with "Account N" unless the founder said to keep them. The mapping goes to stderr, so it never lands in the output.
   - Removes duplicates of the same item across channels and records the channels the duplicates came from.
   - Assigns FB IDs, continuing from the Feedback Log.
3. Read the cleaned text once more for personal data the patterns missed, such as names written inside sentences. Redact it before tagging.
4. Never rewrite what the customer said. An excerpt must be a verbatim part of the cleaned text.

## Step 1. Tag each item

Add these fields to each item:

| Field | Values |
|---|---|
| `actor_type` | Buyer, Champion, End user or Blocker |
| `icp` | A, B, C or none, judged against Core Strategy. Use "none" for accounts that match "Who we are NOT for", or that match no ICP. |
| `type` | Problem, Request, Praise, Question or Objection |
| `impact_id` | The Impact ID, or "none" |
| `experiment_row` | The Experiments Engine `#`, or "none" |
| `excerpt` | A short verbatim excerpt |
| `theme` | A short name |

Use the same theme name for the same underlying issue, even when the wording differs.

## Step 2. Group into themes

```bash
python scripts/feedback_prep.py themes tagged.json --room room.json
```

The script prints:

- the tagged list
- themes ranked by distinct accounts, with each account counted once per theme
- the share of all accounts, and the ICP split
- an example excerpt
- the Impact IDs tagged
- a flag on themes that come mostly from non-ICP accounts

It also checks for excerpts that are not verbatim and for unknown Impact IDs or experiment rows. Fix any check before reporting.

Then add your judgment for each theme:

- **Confirming metric**: the KPI or event that would confirm the theme.
- **Link**: the Impact ID or KR it relates to.
- **Say vs. do**: does a KPI or an experiment result in the sheet confirm or contradict the theme? Say which row. If no data exists either way, say so.

## Step 3. Close the loop

- List the themes that support or contradict a live experiment.
- List the themes with no Impact ID. Each one is a candidate for `growth:map-impact` (a new impact) or `growth:generate-ideas` (new ideas).
- List the accounts waiting for an answer: their questions and open requests. Name who should reply and by when. Use the account's owner if the sheet names one; otherwise the owner is TBD.

## Output

**A. Tagged list**:

`FB ID | Date | Channel | Account | Actor type | ICP | Type | Impact ID | Experiment row # | Short excerpt`

**B. Themes, ranked by distinct accounts**:

`Theme | Accounts | % of accounts | ICP split | Example | Confirming metric | Impact ID / KR | Suggests new experiment? (yes or no)`

**C. Five lines**: the top themes, what usage says about them, and the one action for this week.

**D. Loop list**:

`Account | What they raised | Owner to reply | By when`

**E. Optional**: one Experiments Engine row for the top uncovered theme, with every column in sheet order and blanks left empty. Generate it with `room_write.py`. Recommended By is "Feedback tagger"; Decision is "Discuss".

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Write a plan JSON:
   - The A rows as an `append` to "Feedback Log", keyed by the sheet headers. Account names stay aliased unless the founder said to keep them.
   - E, if any, as an `append` to Experiments Engine.
2. Run the dry run:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
   If the room has no Feedback Log tab, the dry run says it will create one with its header. For a live Google Sheet, have the founder add the tab and header first.
3. Show the founder the exact rows and wait for their OK.
4. Add rows only.

## Follow-ups

- **"Only ICP A this month."** Filter `tagged.json` to `icp == "A"` and re-run `themes`.
- **"Compare with last month's themes."** Run `themes` on the Feedback Log rows from last month (read through `read_room.py`) and compare the distinct-account counts theme by theme.
- **"Which themes come from non-ICP accounts?"** List the themes the script flagged. These should not steer the roadmap.
- **"Run this every [day]."** Use the environment's scheduling feature to run it on new feedback each week. Confirm the day, time and sources with the founder first.
