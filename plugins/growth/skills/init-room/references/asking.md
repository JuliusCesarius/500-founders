# Asking the founder: forms and choices, not plain-text questionnaires

Every growth skill follows this protocol whenever it needs input from the founder: an interview round, picking a KR, confirming a summary, or approving a write. A wall of numbered questions to answer in plain text is the last resort, not the default.

## 1. Infer first

Before asking anything, check what you already know:

- the conversation
- any attachments
- connected tools
- the Growth Room itself (`read_room.py`)

Ask only what you cannot determine. A one-question form beats a six-question form where four answers were already known. When you can infer everything, skip the form and say what you inferred, with the source of each item.

When you can only infer *candidates*, offer them as options instead of an empty text box. Examples:

- the company names seen in context
- the KRs from Founder Console
- the ICPs from Core Strategy

## 2. Pick the input surface, in this order

### A. Inline form widget (Claude apps: claude.ai, desktop, Cowork)

Use this when the environment has the visual widget tool (the one that renders HTML inline and exposes the "elicitation" guidance).

1. Load that tool's guidance with the `elicitation` module once per session, before the first form.
2. Build the form from a spec with the renderer, which emits the locked elicitation structure. The `.elicit` classes and the fixed header and dropzone icons are wired by the host, so the form needs no script.
   ```bash
   python ../init-room/scripts/make_form.py <spec.json>
   ```
3. Pass the printed HTML to the widget tool as is.
4. Put all explanation in your message text, outside the widget.
5. The answers come back as the user's next message, in one line (`Company details — Company name: … · Stage: …`), with long values under `--- Full content ---`.
6. If the founder clicks Skip, ask in plain text (surface C).

### B. Structured question tool (Claude Code terminal and IDEs)

Use this when the environment has a multiple-choice question tool, such as `AskUserQuestion` in Claude Code.

- Up to 4 questions per call, and 2 to 4 options per question. The tool always adds a free-text "Other" option, which covers open answers.
- Use it for every closed choice: stage, B2B/B2C, focus area, which KR, which ICP, yes/no, approve or edit.
- For a list longer than 4 (for example the 7 focus areas), offer the 3 most likely options given the context, and let "Other" cover the rest.
- For answers that are truly open (one-liner, value proposition, pains), offer inferred drafts as options when you have them, so the founder edits instead of typing from scratch. With no draft, ask the open question in plain text, grouped in a short block.
- Split a round with more than 4 questions into consecutive calls.

### C. Plain text (only when neither tool exists, or the founder skipped the form)

- Group the questions into a short block, numbered so the founder can answer inline.
- For each closed question, list the options in-line ("B2B / B2C / both").

## 3. Rules for every form or question

- **Questions, not labels.** Write "Who do you sell to?", not "Customer:".
- **Fit the input to the answer.**

  | Answer type | Input |
  |---|---|
  | Short categorical choices | pills |
  | Options with a meaning to explain | cards with a one-line subtitle |
  | Dates | date input |
  | Long answers | textarea with a realistic placeholder |
  | Documents | file dropzone paired with a paste box |

  Vary the formats across a form: with 3 or more choice groups, make at least one of them cards.
- **Always allow an escape.** Choice groups end with an "Other" option when the list may be incomplete. "Skip" and "TBD" are always acceptable answers:
  - An empty text field means TBD.
  - Never force an answer, and never invent one for a blank.
- **Ask at most 6 questions per form or round.** Split longer rounds, for example ICP A first, then "Do you have another ICP?", then ICP B only if they say yes.
- **Ask for files with a dropzone**, not a yes/no question. When the founder already attached the file, skip the dropzone.
- **Approvals are choices too.** Before building, after showing a summary, or before a write (the `room_write.py` dry run), ask with a choice: Approve / Edit something / Cancel. Do not wait for a typed "OK". "Write it" approvals keep the dry-run cell list in your message text, so the founder sees exactly what they approve.
- **Language.** Write the form in the founder's language.
  - Pass `--lang` (`en`, `es`, `pt`) so the form's own text is translated: the header, Skip and Continue, "Other", its placeholder, and the file button.
  - The questions, options, subtitles and placeholders are the spec's own content. For a non-English founder, render a translated copy of the spec.
  - Any of the form's own text can be overridden at the top level of a spec: `title`, `other_label`, `other_placeholder`, `file_placeholder`, `skip_label`, `submit_label`, `sr_text`.
  - The Growth Room content itself stays in US English unless the founder asks otherwise.

## 4. After the answers arrive

- Map each answer to its field by name. Blank or skipped fields are TBD.
- Read the "Full content" block for long answers.
- Read attached files named in the payload as usual.
- Repeat back only what was ambiguous, and ask about it in the next form. Do not re-ask what was answered.

## Spec format for make_form.py

```json
{
  "subject": "Company",
  "groups": [
    {"name": "company_name", "type": "text", "question": "What's the company called?", "placeholder": "Acme Logistics"},
    {"name": "customer", "type": "pills", "question": "Who do you sell to?", "options": ["B2B", "B2C", "Both"], "other": false},
    {"name": "stage", "type": "cards", "question": "Which stage are you in?",
     "options": [{"value": "Pre-revenue", "subtitle": "No paying customers yet", "icon": "ti-seeding"}]},
    {"name": "markets", "type": "pills", "multi": true, "question": "Where do you sell today?", "options": ["Mexico", "US"], "other": true},
    {"name": "start_date", "type": "date", "question": "When does the 12-week program start?"},
    {"name": "deck", "type": "file", "question": "Have a deck, investor update or KPI file?", "placeholder": "or paste the key numbers here"}
  ]
}
```

| Type | Renders as |
|---|---|
| `text` | Short textarea |
| `textarea` | Long textarea |
| `pills` | Short options; set `multi: true` for multi-select |
| `cards` | Options with an icon and a subtitle |
| `date` | Date input |
| `range` | Slider; needs `min`, `max`, `step` and the end labels `low` and `high` |
| `file` | Dropzone plus a paste box |

### Options from the Growth Room

A choice group can read its options from the room instead of hard-coding them. Pass `--room room.json`, the output of `read_room.py`.

```json
{"name": "goal", "type": "cards", "question": "Which KR should I map?", "options_from": {"source": "krs"}}
```

| Source | Gives |
|---|---|
| `krs` | KR id, with target and owner as subtitle |
| `experiments` | `#n` and name. Filter with `"status": ["Planning", "Live"]`. |
| `bottleneck_weeks` | Weeks with a logged bottleneck |
| `impact_ids` | Impact Map rows. Filter with `"kr": "KR2"`. |
| `owners` | Distinct owners from KRs and experiments |
| `icps` | ICP A, B and C from Core Strategy |
| `customers` | The ICP Validation Table |

- At most 8 options are shown; the rest go through "Other".
- A group with no options in the room becomes a text question.
- Choice groups whose options come from your own analysis (the ideas to pick, the meeting's decisions) ship with empty options. Fill them with `--options "field=A|B|C"`. The renderer refuses an empty choice group.

### Ad-hoc forms

The "Questions for the founder" section of any skill is also a form. Write a small spec on the fly:

- one group per question
- a choice whenever the answer is one of a few values
- a dropzone when the answer is a file

Then render it the same way.

`other: true` adds the "Other" option with its free-text box. The default is true for pills and cards. Ready-made specs live in each skill's `assets/forms/`. Each skill's "Asking for input" section says which spec to use at which moment.
