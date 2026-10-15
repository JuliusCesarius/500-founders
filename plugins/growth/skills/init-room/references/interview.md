# Mode A interview

Run the interview as forms, not as typed questionnaires. Follow `asking.md`:

- **Claude apps:** use the inline form widget, one form per round, rendered from the ready-made specs in `../assets/forms/`.
- **Claude Code:** use the structured question tool.
- **Neither available:** use numbered plain text.

| Round | Spec |
|---|---|
| 1. Company | `round1_company.json` |
| 2a. ICP | `round2a_icp.json`, repeated for ICP B and C only if round 2b says so |
| 2b. Customers | `round2b_customers.json` |
| 3. Execution | `round3_execution.json` |

Render each one with:

```bash
python ../scripts/make_form.py ../assets/forms/<spec>.json --omit <fields already known> --options "<field>=A|B|C"
```

- **Infer first.** If the founder attached files (deck, investor update, CRM export, KPI file) or the context already holds answers, extract them, tell the founder what you found and its source, and `--omit` those fields.
- **Offer candidates.** When you know likely values, such as company names seen in context, pass them with `--options` so the founder clicks instead of typing.
- **Blanks are TBD.** A blank field, "skip" or "TBD" are all accepted, and every one of them becomes TBD.

The questions below are what each round must cover. The form specs implement them.

## Round 1. Company

1. Company name and one-liner.
2. Value proposition and the primary problem you solve.
3. Customer: B2B, B2C or both?
4. Markets you sell in today.
5. Stage (pre-revenue, first customers, repeatable sales, scaling).

## Round 2. Customers

1. Up to 3 ICPs. For each one, cover:
   - who they are, and who you are NOT for
   - their top 3 pains, with your value proposition for each pain
   - the buying trigger
   - where they hang out
   - the buyer and the champions
2. Real customers or pilots you have. For each one, give the name, segment, deal size and what you learned.
3. Acquisition channels you use now or want to test. For each, give new customers per month, CAC and whether it is your primary channel, if known.
4. Your funnel stages, with a definition for each, the cohort and observation window, the volume per stage and the target conversion, if known.

## Round 3. Execution

1. 12-week program start date. This becomes `Settings` > First period start date.
2. 3 to 6 OKRs. For each KR, give the focus area, metric and unit, baseline, target (a number) and owner.
3. The biggest bottleneck right now, why it matters, and the action as "owner: action".
4. The metrics you already track and their latest values. These become historical references, not weekly actuals.
5. Experiments already running or planned.
6. Monthly cash data you can share (opening balance, cash in and cash out per month, currency), or "later".

## Mapping answers to the builder JSON

| Answer | JSON key |
|---|---|
| Company basics | `company.*` |
| ICPs | `icps[]` (keys in `room_schema.ICP_FIELDS`) |
| Customers and pilots | `icp_validation[]` |
| Channels | `channels[]` |
| Funnel | `funnel.cohort`, `funnel.window`, `funnel.stages[]` |
| OKRs | `okrs[]` |
| Bottleneck | `bottlenecks[]` with `week` |
| Metrics already tracked | `kpis.top`, `kpis.why`, `kpis.action`, with `historical` for latest values |
| Experiments | `experiments[]` |
| Cash | `finance.*`; cash out as a negative number |
| Program start | `settings.start_date` (YYYY-MM-DD) |

When you sort metrics into the KPIs sections:

- **Top Level** answers "what happened": revenue, customers, GMV. Use at most 3, and mark exactly one as `north_star`.
- **Why** explains the change: conversion rates, retention, CAC. Use at most 5.
- **Action** counts controllable weekly activities: outbound touches, demos, posts. Use at most 7.

If the founder gives more than the maximum, ask them which ones to keep. Do not drop metrics silently.

When an experiment hypothesis does not follow the format, rewrite it into the format and show the founder the new version:

> Because we observed [evidence], we believe [change] for [segment] will move [metric] from [baseline] to [target] within [days].

Keep any part the founder did not give you as TBD.
