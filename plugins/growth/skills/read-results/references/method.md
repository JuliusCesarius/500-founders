# Read-out method

## Validity checks

| Check | How | Pass when |
|---|---|---|
| Denominator or tracking changes | Compare the metric definition in Target Metric with what the export counts. Ask if any tracking, form or tool changed during the test window. | Same definition and source for both groups through the whole window. |
| Segment or channel mix | Script: mix differences of 20 pp or more between the groups. | Groups are similar, or the per-segment split shows the same direction in each segment. |
| Outliers or one large account | Script: one unit holds more than 30% of the total; the mean is shown without it. | The conclusion holds without that unit. |
| Sample size | Script: read strength. | Confident needs at least 30 per group and p < 0.05. Directional is enough to iterate, not to implement broadly. |
| Novelty or timing | Look for holidays, launches or partner changes in the window. Compare the first week with the last week of the test if the data has dates. | The effect does not fade over the window, and nothing external lines up with it. |
| Other simultaneous changes | Check Live experiments in the same window on the same metric (`related_experiments.py`), plus pricing, team or product changes. | Nothing else plausibly moved the target metric. |

Any check marked "fail" lowers the result by at least one level, for example from Supported to Partially supported or Inconclusive. Any check marked "unknown" must appear in C (line 2).

## Result

Judge the result against the success rule written before launch. If there was none, judge against Predicted Results and say so.

| Result | When |
|---|---|
| Supported | The target metric met the success rule, the read is confident or directional with no failed checks, and the guardrail held. |
| Partially supported | The metric moved in the predicted direction but fell short of the rule, or it worked in one segment only. |
| Disproved | No movement, or movement opposite to the prediction, with an adequate sample. |
| Inconclusive | The sample was too small, the comparison was broken, or tracking failed. Disproved needs data; Inconclusive means the data is not enough. |

## Decision

| Decision | Write |
|---|---|
| Implement | What must ship, the owner (from the sheet), whether engineering is needed (Product Work Required?), and the guardrail to keep watching. |
| Iterate | The one variable to change and why. Add a new Experiments Engine row for it. |
| Discard | The learning that saves future work, in one sentence other skills can find later (for example "Pain-first subject lines do not lift replies for ICP B"). |
| Investigate | The data needed, who gets it, and by when. |

## Effect on the KR

Use the KR's baseline, target and latest value from Founder Console and KPIs.

Example: "The reply lift of +6.5 pp at the current 400 touches/week adds ~26 replies/week. At the Funnel Map's 40% reply→demo conversion, that is ~10 demos/week against a KR2 target of 5."

Every number in the calculation must come from the sheet or the results. If one is missing, the effect is TBD.

## Notes format

Append to Notes / Learnings / Decision; never replace what is there:

> Tested: [variable, groups, n, window]. Happened: [target change with interval and read strength; guardrail]. Next: [decision and owner].
