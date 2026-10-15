---
name: productize-delivery
description: Productization mapper for a startup that delivers with people as well as software. It maps every step from signed deal to customer value for the last 2–3 customers, labels each step PRODUCT, REPEATABLE SERVICE, CUSTOMER-SIDE or CUSTOM based on how much it varies between customers, totals hours and calendar days, finds AI and automation candidates, and recommends what to automate, standardize as a fixed-scope service, price as custom, or shift to the customer. It writes the top tests as Experiments Engine rows in the Growth Room. Use when a founder asks what part of delivery is product vs. service, why onboarding or go-live takes so long, what to automate, how to package or price implementation, about custom work hidden in the price, or says "P2" or "productization mapper".
---

# Productization mapper

Finds which parts of delivering to a new customer are product, which are repeatable service, which are customer-side and which are custom. Then decides what to automate, standardize, charge for or hand to the customer.

The output stays at one page plus the tables.

## Rules

- Ask the founder through forms and choices, not plain-text questionnaires: follow `../init-room/references/asking.md`. That means the inline form widget in Claude apps, the structured question tool in Claude Code, and plain text only as the last resort. Approvals ("write it", picking a KR or row) are choices too.
- Use only figures from the data. Label figures recalled from memory `ESTIMATE` and leave missing ones as `TBD`.
- Never invent hours, costs or prices.
- Use customer and people names exactly as they appear. Anonymize them only if the founder asks.
- Read-only by default. See "Writing to the sheet" below.

## Asking for input

Follow `../init-room/references/asking.md`.

- **Claude apps:** render the form with `python ../init-room/scripts/make_form.py <spec> [--lang es] [--room room.json] [--omit known_fields] [--options field=A|B]`.
- **Claude Code:** ask the same questions with the structured question tool: at most 4 questions per call, with the top 3 options and "Other".
- **Infer first:** omit every field the context, the files or the sheet already answers.

| Moment | Form |
|---|---|
| Choose customers and evidence | `assets/forms/scope.json` with `--room room.json`. The customers come from the ICP Validation Table; it asks for files and whether to keep names. |
| Interview, when there is no evidence | `assets/forms/customer_steps.json`, once per customer. Pass `--omit customer` when you already know the customer. |
| Questions that change the packaging (F) | An ad-hoc spec. |
| "Write it" approval | `../init-room/assets/forms/approve.json`, after the dry-run cell list in your message. |

## Data, in this order

1. **The Growth Room** (built with `growth:init-room`), connected or attached as .xlsx. Read it with:
   ```bash
   python ../init-room/scripts/read_room.py "<file>.xlsx" --out room.json
   ```
   - If `structure_problems` is not empty, tell the founder to run `growth:init-room` Mode B first.
   - Use these parts of the room: ICPs, the ICP Validation Table (Deal Size), Founder Console, Bottlenecks and Experiments Engine.
2. **Delivery evidence for the last 2–3 customers**: statements of work, proposals, contracts, onboarding checklists, project tracker exports or time logs.
   - If a project tracker (Linear, Jira, ClickUp, Asana) or Drive is connected, read those customers' projects directly.
   - For each figure, cite the file or tool it came from.
3. **If no evidence exists, interview the founder.** For each of the last 2–3 customers, ask for:
   - the steps, in order
   - who did each step (role)
   - the hours and calendar days per step
   - what the customer had to do

   Label every figure the founder gives from memory `ESTIMATE`.

## Step 1. Delivery map

Build a CSV with one row per step and customer, following `assets/delivery_map_template.csv`:

`Customer | Step | Who (role) | Our hours | Calendar days | Customer-side work needed | Waiting time (days) | Source | Label | Charged separately? | Start day | End day`

- Steps run from the signed deal until the customer gets value: go-live, first result or first report.
- Name the same step identically across customers, so they can be compared.
- `Source` is the file or tool name, or `ESTIMATE`.
- `Start day` and `End day` count days since signature. Fill them when known, because steps overlap and summing calendar days overstates the timeline.

## Step 2. Label each step

Use the definitions and the variation test in `references/method.md`. A step that changes from customer to customer is CUSTOM, even if the team calls it standard.

## Step 3. Totals

Compute the totals from the data only:

```bash
python scripts/delivery_totals.py delivery_map.csv --room room.json
```

The script gives:

- hours per customer, by label
- signed-to-value days
- the top 3 delays, and whether each delay is ours or the customer's
- deal size, matched by exact customer name in the ICP Validation Table
- uncharged custom hours
- mechanical challenges (labels that vary between customers, PRODUCT steps that still use people)

Do not recompute any of these by hand. Review the "delay owner" column, which comes from a rule. If Deal Size is TBD in the room, or the "Charged separately?" flag is unknown, leave uncharged custom hours as TBD.

## Steps 4–6

Follow `references/method.md`:

- **Step 4**: AI and automation candidates. Use the 4-part qualifying test and the build ladder.
- **Step 5**: Packaging decision, in 4 lists.
- **Step 6**: Challenge it, including whether delivery is really the growth bottleneck compared with the Bottlenecks tab.

## Output

**A. Delivery map table**: all customers, one row per step and customer, with labels.

**B. Summary**:
- hours and calendar days per customer, by label
- the top 3 delays
- uncharged custom hours, or TBD

**C. Packaging recommendation** in 4 short lists:
- product
- fixed-scope service
- custom
- customer-side with support

**D. Experiments Engine rows for the top 3 automation or packaging tests**, with every column in sheet order and blanks left empty. Generate them with `room_write.py` so the column order is guaranteed. Set the fields as follows:

| Column | Value |
|---|---|
| Recommended By | "Productization map" |
| Decision | "Discuss" |
| Status | "Planning" |
| Product Status | "Not Started" |
| Metric It May Impact | A delivery metric, for example "calendar days to go-live" or "delivery hours per customer" |
| KR # | Filled when the test serves a KR |
| Impact ID | Filled when the test serves an existing impact |
| Impact, Confidence, Ease | Empty |
| ICE Score, Priority Tier | Empty (formula columns) |

**E. Suggested Bottlenecks row**: include it only if delivery is slowing growth.

`Week | Biggest Bottleneck | Why it matters? | Action (owner: action) | Solved?`

- Week: the current program week (`bottlenecks.current_week`).
- Solved?: "Not assessed".
- If that week already has a bottleneck, do not replace it. Say that delivery competes with it, and leave the decision to the founder.

**F. Questions for the founder**: only data that would change the packaging decision.

## Writing to the sheet

Read-only by default. When the founder says "write it":

1. Write a plan JSON with the D rows as an `append` to "Experiments Engine".
2. If the E row's week is empty, add it as a `fill` on that week's Bottlenecks row: the sheet row is `week + 1`.
3. Run the dry run and show the exact cells and conflicts:
   ```bash
   python ../init-room/scripts/room_write.py plan.json "<file>.xlsx"
   ```
4. Wait for the founder's OK.
5. Apply the approved cells: through `sheets_updates` for a connected sheet, or with `--apply` for an .xlsx file.
6. Add rows and fill empty cells only. Never overwrite.

## Connected mode

When the Growth Room and the project tracker are connected, re-read both before every answer.
