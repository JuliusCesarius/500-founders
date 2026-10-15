# Concepts

Teach one concept at a time:

1. Give the definition.
2. Show the example, built from the founder's data or their context answers. The placeholders in [brackets] are for their data, never for invented numbers.
3. Name the common mistake.
4. Name the skill that applies the concept.
5. Ask one check question.

## Strategy

**ICP (Ideal Customer Profile)**
- **Definition:** the customer you win most easily and keep longest. It includes who they are NOT.
- **Example:** "[company size] [industry] in [region] who [trigger]."
- **Common mistake:** describing everyone who might buy.
- **Skill:** `init-room`.
- **Check:** "Which is an ICP: 'SMBs' or 'Regional distributors with 20–100 vans opening a new depot'?"

**Value proposition and pain**
- **Definition:** the outcome the buyer pays for, in their words, tied to a specific pain.
- **Common mistake:** listing features instead of outcomes.
- **Skill:** `init-room`, `build-asset`.

**Buying trigger**
- **Definition:** the event that makes a customer start looking now, such as a new hire, a regulation or an expansion.
- **Why it matters:** it decides when to reach out.

**ICP validation**
- **Definition:** checking the ICP against real customers (YES / PARTIAL / NO).
- **Common mistake:** keeping the ICP when most revenue comes from "NO" customers.

## Goals and metrics

**OKR / KR**
- **Definition:** an Objective (direction) plus Key Results (numbers that prove it), over 12 weeks.
- **Common mistake:** a KR that is an output ("launch the feature") instead of an outcome ("6 paying customers").
- **Skill:** `init-room`.
- **Check:** "Output or outcome: 'Ship onboarding v2'?"

**Baseline (W0) and target (W12)**
- **Definition:** where the metric starts and where it must be by week 12.
- **Rule:** without a baseline, progress can't be judged, so a TBD baseline is the first thing to fix.

**North Star, Top, Why and Action metrics**

| Kind | What it is | How many |
|---|---|---|
| Top | What happened (revenue, customers) | Max 3; one is the North Star |
| Why | Why it happened (conversion, retention) | Max 5 |
| Action | What the team controls weekly (touches, demos) | Max 7 |

**Funnel and conversion**
- **Definition:** stages from first touch to value. Conversion = volume at a stage / volume at the previous stage, for the same cohort and window.
- **Common mistake:** mixing sources or time windows across stages.

**Tracking event**
- **Definition:** a logged action named `object_action` (`demo_held`) that feeds a metric formula.
- **Rule:** at most 15 events.
- **Skill:** `plan-tracking`.

## Focus and experiments

**Bottleneck**
- **Definition:** the one stage where you lose the most progress toward the KR this week, proven with data and checked against outliers, sample size and mix.
- **Rule:** one per week.
- **Skill:** `find-bottleneck`.

**Impact Map**
- **Definition:** for a KR, who must change behavior (buyer, champion, end user, blocker) and the observable behavior that shows it.
- **Common mistake:** writing a feature as an impact.
- **Skill:** `map-impact`.

**Hypothesis**
- **Template:** "Because we observed [evidence], we believe [change] for [segment] will move [metric] from [baseline] to [target] within [days]."
- **Rule:** one variable per test.
- **Skill:** `shape-hypothesis`.

**Build ladder**
- **Definition:** the cheapest way to test an idea.

  | Rung | Approach |
  |---|---|
  | 1 | Talk |
  | 2 | By hand |
  | 3 | Existing tools |
  | 4 | AI prototype |
  | 5 | Limited release |
  | 6 | Full build |
- **Rule:** start as low as the question allows.

**ICE**
- **Definition:** Impact, Confidence, Ease, each scored 1–10 against anchors.
- **Rules:** a score above 7 needs evidence; product work caps Ease at 6.
- **Common mistake:** scoring with enthusiasm.
- **Skill:** `score-experiments`.

**Comparison and sample size**
- **Definition:** a control group, holdout, matched cohort, or before vs. after. Sample size decides whether the read is directional or confident. Under 30 units, any result is anecdotal.
- **Skill:** `shape-hypothesis`, `read-results`.

**Wizard of Oz / Concierge**
- **Definition:** deliver the experience by hand (with AI help) before building it.
  - Concierge: the customer knows a person is helping, so you learn the job.
  - Wizard of Oz: it looks automated, so you test the value.
- **Skill:** `design-concierge`.

**Read-out**
- **Definition:** Supported, Partially supported, Disproved or Inconclusive, judged against rules set before launch.
- **Rule:** a disproved test is a result, not a failure.
- **Skill:** `read-results`.

## Business

**Productization labels**
- **Definition:** each delivery step is PRODUCT, REPEATABLE SERVICE, CUSTOMER-SIDE or CUSTOM. A step that changes from customer to customer is CUSTOM.
- **Skill:** `productize-delivery`.

**Runway and burn**
- **Definition:** runway = cash / average monthly net burn over the last 3 months. Cash out is negative, and forecasts are not actuals.
- **Skill:** `prep-weekly-review`.

**Feedback by account**
- **Definition:** count distinct accounts, not mentions, and flag feedback from outside the ICP.
- **Skill:** `tag-feedback`.
