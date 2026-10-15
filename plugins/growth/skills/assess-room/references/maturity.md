# Maturity rules

`scripts/assess_room.py` applies these rules. Each area takes the highest level whose condition holds.

| Area | Missing | Draft | Working | Compounding |
|---|---|---|---|---|
| Strategy | No one-liner or no ICP A | ICP is only a hypothesis: no real customer or pilot in the validation table | At least 1 real customer, but fewer than 3 matching an ICP or no funnel targets | 3 or more ICP-matching customers and funnel stages with Target % |
| Goals | No KRs | A KR lacks a numeric target or an owner | Every KR has a target and an owner; some baselines are TBD | Every KR has baseline, target and owner |
| Measurement | No KPI rows | KPI rows, but no top-level actual for last week | Top-level actuals logged last week | Top and Why metrics logged 4 weeks in a row, plus a Tracking Plan |
| Focus | No bottleneck ever logged | This week has no bottleneck with "owner: action" | This week is logged; fewer than 2 past weeks assessed (Solved?) | Weekly bottlenecks with owners and at least 2 assessed outcomes |
| Experiments | None | Experiments exist, none Live or Done | Some Live, or fewer than 2 Done with a Result | 2 or more Done with a Result |
| Learning loop | Impact Map empty | Impacts exist, but none Active or no experiment linked to an Impact ID | Experiments linked to Active impacts; no tagged feedback | Impacts, experiments and feedback linked |
| Cash | No monthly data | Data stops before the last closed month | Current through the last closed month | (Working is the top level for cash) |

The overall maturity is the average level across areas, scaled to 0–100%.

## Next-skill gates, in priority order

| Priority | Condition | Skill |
|---|---|---|
| 0 | The sheet does not match the schema | `init-room`: Mode A to build it, Mode B to fix it |
| 1 | Strategy Missing, or Goals Missing or Draft | `init-room` |
| 2 | Live experiments past their read-out date | `read-results` |
| 2 | KRs exist but the Impact Map is empty | `map-impact` |
| 3 | Measurement Missing or Draft, or behaviors marked NOT TRACKED | `plan-tracking` |
| 4 | Focus Missing or Draft | `find-bottleneck` |
| 5 | A bottleneck exists but no experiment is Planning or Live | `generate-ideas` |
| 6 | Planning experiments without a number in the hypothesis | `shape-hypothesis` |
| 7 | Planning experiments without Impact, Confidence and Ease | `score-experiments` |
| 8 | Live experiments with no check-in in 7 days, or a new program week | `prep-weekly-review` |
| 9 | No feedback tagged in the last 30 days | `tag-feedback` |

## Judgment the script cannot make

Mention these only when the sheet shows them:

| Situation | Skill |
|---|---|
| This week's bottleneck has experiments, but none would actually move it | `generate-ideas` |
| The top-ranked experiment is ready to launch but has no asset in its notes | `build-asset` |
| The experiment needs a service done by hand before anything is built | `design-concierge` |
| Delivery (onboarding, go-live) is what slows the KR, according to the bottleneck history | `productize-delivery` |

## Loop position

| Phase | Skills |
|---|---|
| Setup | `init-room` |
| Foundations | `map-impact`, `plan-tracking` |
| Weekly loop | `prep-weekly-review` → `find-bottleneck` → `generate-ideas` → `shape-hypothesis` → `score-experiments` → `build-asset` / `design-concierge` → `read-results` |
| Feeders | `tag-feedback`, `productize-delivery`, used when needed |
