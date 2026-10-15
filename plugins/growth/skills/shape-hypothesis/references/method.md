# Experiment design method

## Technique: the cheapest rung that answers the question

| Rung | Technique | Answers |
|---|---|---|
| 1 Talk | Interviews, a pitch test in calls, a smoke-test message | Do they care? What words do they use? |
| 2 By hand | Wizard of Oz or concierge: a person, plus Claude, does by hand what the product would do | Does the outcome change the behavior? |
| 3 Existing tools | No-code, email tools, forms, spreadsheets, Zapier | Does it work repeatedly, without us in the loop? |
| 4 AI prototype | A working prototype on an LLM, behind a human review | Can it be automated at acceptable quality? |
| 5 Limited release | Real product to a subset of customers | Does it hold up across segments? |
| 6 Full build | Everyone | Only after rung 5 supports it. |

Always say why the rung below is not enough, and why the rung above is not needed.

## Metrics

| Metric | Rule | Example |
|---|---|---|
| Target | The behavior from the Impact Map, defined as numerator / denominator over a window. | "Accounts uploading at least once a week / active pilot accounts, per week" |
| Outcome | The KR metric from Founder Console that the behavior should move. It reads slower; do not use it to judge this test. | |
| Guardrail | One thing that must not get worse, with its limit. Write it as a stop rule. | "Analyst hours per account ≤ 2 per week"; "unsubscribe rate ≤ 1%" |

## Comparison

| Design | When | Fair if |
|---|---|---|
| Control group (A/B) | You have enough volume and can split randomly. | The split is random, and both groups share the same sender, timing, segment and price. |
| Holdout | You roll out to most units but keep a few untouched. | The holdout is picked at random before launch. |
| Matched cohort | You cannot randomize (for example, all new pilots get it). | Compare against a past cohort of the same segment and size, and say what else changed. |
| Before vs. after | Very few units (pilots, accounts). | The same units are compared over equal windows, and other changes are logged. It is the weakest design, so say so. |

## Sample and window

- Run `scripts/sample_size.py`. Do not eyeball it.
- **Directional read**: alpha 0.20. Good enough to decide whether to iterate.
- **Confident read**: alpha 0.05. Good enough to implement broadly.
- Under 30 units, any result is anecdotal. Pair it with qualitative evidence: what each account did, and why.
- If the window runs past week 12, choose one of these options. Do not stretch the read-out past the program.
  - narrow the target (a bigger expected lift)
  - raise the volume
  - accept a directional read

## Success and stop rules

Decide all three outcomes before launch:

| Outcome | Rule | Example |
|---|---|---|
| Implement | The target metric reaches ≥ the target, with the guardrail intact. | |
| Iterate | The metric moves in the right direction but stays below the target, or the qualitative signal is strong. | "Moved by 3–6 pp" |
| Discard | No movement, or the metric got worse. | |
| Stop early | The guardrail breaks, or there is customer harm. | |

## Hypothesis and Predicted Results

- **Hypothesis**: the exact sentence format from the SKILL, citing the tab and row for the evidence.
- **Predicted Results**: the target value and the read type. Example: "18% reply rate (directional read, n=319 per group)".
- If the baseline is TBD, both the Predicted Results and the target in the hypothesis stay TBD. The first step is then to measure the baseline.

## What could make the test lie (output B)

| Risk | Typical cause | Prevention |
|---|---|---|
| Confounders | A launch, a holiday, or a sender change in the same window | Hold the other variables constant and log any changes. |
| Selection | Best accounts get the treatment | Randomize, or match. |
| Novelty | A first-week spike | Read the full window, not day 3. |
| Measurement | The tracking event changed mid-test | Freeze the metric definition before launch. |
