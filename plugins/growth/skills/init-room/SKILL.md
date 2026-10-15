---
name: init-room
description: Create or validate a startup's Growth Room, the single Google Sheet (10 tabs) that holds strategy, ICPs, 12-week OKRs, weekly bottlenecks, KPIs, the experiments engine and cash/runway. Mode A interviews the founder and builds the workbook; Mode B audits an existing Growth Room against the schema and returns a health table, a ranked fix list and questions. Afterwards it stays on as the Growth Room analyst. Use when a founder wants to set up, build, check, audit, fix or ask questions about their Growth Room, growth dashboard, OKR + KPI + experiments sheet, or says "P0", "growth room builder", "validate my growth room". Every other skill in the growth plugin reads the Growth Room, so its structure must match the schema exactly.
---

# Growth Room builder (create or validate)

The Growth Room is one Google Sheet that is the single source of truth for strategy, OKRs, bottlenecks, KPIs, experiments and cash. Every other skill in this plugin reads it, so tab names, column headers and section titles must match `references/schema.md` exactly.

Ask which mode the founder wants, as a choice (`references/asking.md`), unless their message already makes it clear:

- **Mode A. CREATE**: build a new Growth Room from what the founder tells you.
- **Mode B. VALIDATE**: connect to an existing Growth Room, check it against the schema and rules, and say what to fix.

## Hard rules (apply in every mode)

- Never invent customers, figures, baselines, deal sizes or cash. Write `TBD`.
- Use company, customer and person names exactly as given. Do not add new ones.
- Keep all content in US English unless the founder asks for another language.
- Never use a figure without saying which file it came from. Figures from documents go in Notes or definitions as "Historical reference", never as current actuals.
- In Mode B, never edit or delete founder data unless the founder says "write it". Suggest, then wait.

## Connecting to Google Drive

Mode B needs access to the sheet. Mode A needs it only if you write straight to Drive.

1. Ask the founder to connect Google Drive, and Google Sheets if their workspace offers it, in Claude under **Settings > Connectors**. Then ask them for the folder or sheet link.
2. If no connector is available, Mode A still works: build the .xlsx and give it to the founder to upload to Drive and open with Google Sheets. In Mode B, ask the founder to download the sheet as .xlsx (File > Download > Microsoft Excel) and attach it.

## Mode A. CREATE

### Step 1. Interview

Follow `references/interview.md`: 3 rounds, at most 6 questions each, and accept "skip" and "TBD". Ask through forms and choices, not plain-text questionnaires (`references/asking.md`):

- **Claude apps:** the inline form widget.
- **Claude Code:** the structured question tool.
- **Neither available:** numbered plain text.

If the founder attaches a deck, investor update, CRM export or KPI file, extract what you can from it first and ask only for what is missing. Track the source file of every figure.

### Step 2. One-page summary

Show the founder one page with what will go in each tab, including each figure and its source and every field that will stay TBD. Then ask for approval with a choice (`assets/forms/approve.json`, or the question tool's Approve / Edit something / Cancel options). Build only after Approve.

### Step 3. Build

The workbook structure is deterministic, so do not hand-write it. Use the builder script:

1. Write the founder's answers to a JSON file using the shape in `assets/example_input.json`. Only include what the founder gave you; leave out unknown keys, which become TBD. `kpis.*.historical` holds figures from documents, with their source.
2. Install the dependency if it is missing: `pip install openpyxl`.
3. Run the builder:
   ```bash
   python scripts/build_growth_room.py --input room.json --out-dir <output folder>
   ```
   It writes `<Company>_Growth Room.xlsx` and `<Company>_Growth Room.formulas.json`, which lists every formula range by tab. It prints a warning when an input breaks a limit (more than 3 ICPs, 3 top-level, 5 why or 7 action metrics, 13 KRs, or a second bottleneck in the same week). Tell the founder about every warning.
4. Deliver the workbook:
   - **With a Drive connector that can upload files**: upload the .xlsx to the founder's folder, converting it to Google Sheets if the connector allows. Then, if a Sheets connector can add protected ranges, protect every range in `formulas.json` with warning-only protection (`warningOnly: true`).
   - **Otherwise**: give the founder the .xlsx and tell them to upload it to Drive and open it with Google Sheets. Then have them protect the grey formula cells with Data > Protect sheets and ranges > "Show a warning when editing this range".

The builder already applies the formatting rules: frozen header rows, bold section titles, light yellow input cells, grey formula cells, dates as "d MMM" and percentages with 1 decimal.

### Step 4. Fill rules

These are already applied by the builder; check them in your summary:

- Every empty required field says TBD.
- Optional fields (Top Pain #2 and #3, ICP B and C) stay blank.
- Figures from documents go in Notes or definitions as "Historical reference: X (source: file)".

### Step 5. Validate what you built

Run Mode B on the file you just built. Give the founder the link (or the file) and the gap list.

## Mode B. VALIDATE

Read every tab. Never edit anything unless the founder says "write it".

1. Get an .xlsx copy of the sheet: export it through the Drive connector, or use the file the founder attached.
2. Run the deterministic checks:
   ```bash
   python scripts/validate_growth_room.py "<file>.xlsx" --today YYYY-MM-DD
   ```
   This covers structure (tabs, headers, formulas typed over, error values, dropdowns), completeness per tab, and the mechanical quality checks. It also lists **hints**: candidates that need your judgment.
3. Apply judgment using `references/validation.md`:
   - Outputs vs. outcomes.
   - Unused or missing metrics.
   - Experiments not linked to a KR or bottleneck.
   - Whether the current bottleneck has an experiment attacking it.
   - Primary channels with no evidence.
   - Historical figures or forecasts entered as actuals.

   Read the cells yourself before you confirm or dismiss any hint.
4. Report in the format below.

### Output format

**A. Health table**: Tab | Status (Complete, Partial, Empty) | Issues found | Most important fix.

**B. Fix list**, ranked by impact on decisions. Each item gives the tab, the cell or row, the problem, and the suggested value or wording. Use TBD where only the founder can answer.

**C. Questions for the founder**: at most 8, and only for data you cannot infer.

**D. "Write it"**:
1. When the founder says "write it", show the exact cells you will change, as old value → new value.
2. Wait for their OK.
3. Apply only those cells, through the Sheets connector or by editing the .xlsx with openpyxl.
4. Never clear or overwrite founder data that was not in the approved list.

## After validation: Growth Room analyst

Stay on as the founder's Growth Room analyst:

- Before answering any question, re-read the relevant tabs.
- Answer in the Growth Room's own terms: KR#, bottleneck week, experiment row, KPI name.
- If the data needed to answer is TBD or missing, say which cell holds it instead of estimating.

## Files

- `references/schema.md`: the exact structure of the 10 tabs (the contract with the other skills).
- `references/interview.md`: the Mode A interview rounds.
- `references/validation.md`: the Mode B checks and how to judge each hint.
- `references/asking.md`: how every growth skill asks the founder for input. Inline forms, the question tool or plain text, in that order.
- `scripts/make_form.py`: renders an inline form from a JSON spec.
- `assets/forms/`: the interview round specs and the approval form.
- `scripts/build_growth_room.py`: builds the .xlsx from JSON.
- `scripts/validate_growth_room.py`: deterministic checks on an .xlsx.
- `scripts/read_room.py`: reads a Growth Room .xlsx into JSON, with sheet rows for citations. Every growth skill starts with this.
- `scripts/room_write.py`: adds rows or fills empty cells from a plan JSON. It runs as a dry run by default, never overwrites, and prints paste-ready rows plus updates for a Sheets connector.
- `scripts/related_experiments.py`: finds past and Live experiments that match a metric, Impact ID, KR or behavior text, including disproved tests and Live conflicts.
- `scripts/room_schema.py`: the shared schema constants (change only together with `schema.md`).
- `assets/example_input.json`: the input shape for the builder (fictional company).
