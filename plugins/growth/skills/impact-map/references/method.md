# Impact mapping method

All facts come from `room.json`, the output of `read_room.py`. Cite each one as "Tab row N", using the `_row` field.

## Step 1. Actors

List at most 6 actors. Tag each one with exactly one type:

| Type | Who |
|---|---|
| Buyer | Signs or pays. |
| Champion | Pushes it inside the customer. |
| End user | Uses the product. |
| Blocker | Security, IT, legal, procurement or a regulator. Can stop or slow the deal. |
| Our team | Internal. Use only when a team behavior is the real constraint. |

Where to find them:

- ICP CLARITY, "Decision Maker/Buyer" field: buyers and champions.
- ICP Validation Table, Evidence/Learnings column: who actually showed up in deals.
- Bottlenecks rows.
- Funnel stages.

**Evidence:** cite the tab and row for each actor. If no row supports it, write `HYPOTHESIS`.

**Blockers:** always look for at least one. If the sheet mentions none, add the most likely one for the ICP (for example IT security for a B2B tool that touches customer data), mark it `HYPOTHESIS`, and raise it in Step 5.

## Step 2. Behaviors

Give each actor 1 to 2 behavior changes.

**Form.** Each behavior must be observable: a verb that someone else could watch happen.

| Good | Bad (and why) |
|---|---|
| "Books a demo within 7 days of first reply" | "Trusts us more" (a feeling) |
| "Shares route data in week 1" | "Uses the new dashboard" (a feature, not a behavior) |
| "Approves the pilot without a security review" | |

**Metric.** Pick the metric that shows the behavior, in this order:

1. A metric on the KPIs tab.
2. A KPI Directory metric.
3. A Funnel Map stage.

If none exists, write `NOT TRACKED`.

**Current value.** Fill it as follows:

| Source | What to write |
|---|---|
| KPIs, latest actual | `kpis[].last_actual`: the value, the period label and the cell |
| KPIs, no actual | `historical_reference`, written as "Historical reference: X" |
| Funnel stage | Its volume or conversion, with the row |
| Anything else | `TBD` |

## Step 3. Link what exists

1. Map every row in `experiments` and every row in `bottlenecks.rows` to the behavior it targets.
2. Use the experiment's Target Metric, Metric It May Impact and Hypothesis, and the bottleneck's text. Judge by meaning, not by matching words.
3. List the orphans: experiments that move no behavior on this map. For each, recommend keep, re-scope or drop, with one line on why. An orphan here may belong to another KR. If so, say which one.

Flag two situations:

- **A behavior with 3 or more experiments.** Their results will be hard to attribute. Suggest which ones to pause.
- **A behavior with no experiment.** Step 4 fills it.

An experiment whose `KR #` or `Impact ID` is already filled with a different value is a conflict. Report it; do not re-link it silently.

## Step 4. New deliverables

Only add deliverables for behaviors that have no experiment. Give each such behavior 2 to 3 deliverables.

**Deliverable types:** copy, campaign, sales asset, process, form, internal tool, data migration, integration, feature.

**Rung.** For each deliverable, give the lowest rung of the build ladder that can test it:

| Rung | Approach |
|---|---|
| 1 | Talk |
| 2 | By hand |
| 3 | Existing tools |
| 4 | AI prototype |
| 5 | Limited release |
| 6 | Full build |

**Engineering.** For each deliverable, say whether engineering is needed (yes or no). This maps to the "Product Work Required?" column.

**TEST FIRST.** Mark one deliverable per behavior as TEST FIRST. Pick the lowest rung, and break ties by the shortest time to a signal.

**Tracking.** For every `NOT TRACKED` metric, add a tracking deliverable: how to count it and where (the KPIs row to add, or the funnel stage to define).

**Baseline.** If the map is DRAFT, deliverable #1 is "Set the W0 baseline for KR#". It must say which number to measure and where.

Turn every TEST FIRST deliverable into a new Experiments Engine row (output C).

## Step 5. Challenge the map

Look for:

- **Missing actors**, especially blockers.
- **Impacts that are really features.** "End user uses feature X" is a deliverable, not an impact.
- **Deliverables that change no behavior on the map.**
- **Behaviors that cannot be measured.**
- **Contradictions in the sheet:**
  - The ICP hypothesis vs. the ICP Validation Table, for example customers marked NO or PARTIAL that make up most of the revenue.
  - The KR vs. the current bottleneck: the bottleneck blocks a different KR than the one being mapped.
  - A channel marked Primary that has no experiment and no actuals.
  - Actor evidence that is only `HYPOTHESIS` for the buyer.

Rank the challenges by how much they would change the map if they turn out to be true, and report the top 5.

## Output C template (one row per TEST FIRST deliverable)

Write a `room_write.py` plan block:

```json
{"tab": "Experiments Engine", "rows": [{
  "Experiment Name": "<deliverable, short>",
  "Metric It May Impact": "<behavior metric>",
  "KR #": "KR2",
  "Impact ID": "IM-03",
  "Recommended By": "Impact map",
  "Decision": "Discuss",
  "Hypothesis": "Because we observed <evidence or TBD>, we believe <deliverable> for <actor/segment> will move <metric> from <current value or TBD> to <target or TBD> within <days or TBD>.",
  "Target Metric": "<metric>",
  "Predicted Results": "<TBD unless the sheet supports a number>",
  "Status": "Planning",
  "Product Work Required?": "Yes|No|Unsure",
  "What Needs to Ship?": "<only if engineering is needed>",
  "Next Step": "<rung N: first concrete action>",
  "Product Status": "Not Started"
}]}
```

Leave Owner empty unless the sheet names one for this work (for example the KR owner). Leave Launch Date empty.
