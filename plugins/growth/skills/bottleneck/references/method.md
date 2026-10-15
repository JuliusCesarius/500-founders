# Bottleneck method

## Step 2. Disproof checks

Run every check before concluding. Any failed check makes the bottleneck **UNCONFIRMED** until the missing data arrives.

| Check | Script flag (`funnel_drop.py`) | Judgment needed |
|---|---|---|
| Denominator changes: the definition, source or tracking changed | A stage has records in only one of the two periods. | Did the KPI definition text or the Funnel Map stage definition change? Did a tool or form change in those weeks? Ask if unknown. |
| Segment or channel mix: one ICP or channel drives the change | "mix: … share moved", or "the drop is concentrated in …" (records mode with `--by`) | If the drop sits in one segment, restate the bottleneck for that segment, for example "Lead→Demo for ICP B", rather than for the whole funnel. In series mode, check the Growth Engine channels and any per-channel KPI rows. |
| One large account or outlier | "one week holds X% of the window volume", or "one account holds X% of the converted amount" | Remove the outlier mentally and check whether the drop still holds. Report both readings. |
| Sample too small | "small sample: based on N units" (below 30) | Always state N. Below about 30, confidence is low at best. |
| Timing: seasonality, holidays, a launch, a stage longer than the window | "timing: median lag … vs a N-day window" (records mode) | Check for holidays or launches in the window. If the stage takes longer than the window, the recent cohort has not had time to convert. Widen `--weeks` or wait. |

**Confidence**

| Level | When |
|---|---|
| High | Every check passes, N ≥ 30, and the drop shows up both in the gap to target and in the change against the prior period. |
| Medium | One soft concern (N between 30 and 60, or a mild mix shift), or only one of the two rankings shows the drop. |
| Low | Any failed check, or Target % is TBD and there is no prior period. |

**Two equal candidates:** pick the stage closer to the KR in the funnel and say why.

## Step 3. Explain it

| Stage type | Actor whose behavior is usually stalling |
|---|---|
| Reply, demo booking | Buyer or champion |
| Activation, usage | End user |
| Security, procurement, legal stages | Blocker |
| Slow follow-up, missing assets | Our team |

Cite the evidence row: an ICP field, an ICP Validation Table learning, an Impact Map row, or a past bottleneck. Without one, mark the actor `HYPOTHESIS`.

**KR at risk.** Say what the stage's conversion means for the KR's number, using only numbers from the sheet. For example: "At 14.4% Lead→Demo and 40% Demo→Pilot, 150 leads/month yield ~9 pilots vs a KR target of 12." If any input is TBD, the impact is TBD.

**Past weeks.** Look for the same stage or actor in earlier Bottlenecks rows:
- A repeat whose Solved? is No or Partly means last time's action did not work. Choose a different action, or a higher rung.
- A repeat whose Solved? is "Not assessed" means assess it first.

## Step 4. Action rules

- Choose one action, with one owner, doable this week.
- Use the lowest rung that could move the stage. Usually that is rung 1 (talk to 5 stalled prospects) or rung 2 (do it by hand) before any build.
- If measurement failed the checks, the action is to fix tracking first: define the stage, add the KPIs row, or start the events export.
- Write the action as "owner: action". The owner must be a name or role that appears in the sheet.

## Hypothesis format for output D

> Because we observed [stage conversion now vs prior or target, with n and source], we believe [action] for [actor/segment] will move [stage conversion] from [current] to [target or TBD] within [days or TBD].
