# Tracking plan method

## Events

- **Name format:** `object_action`, in the past tense, lower snake case. Examples: `trip_created`, `receipt_uploaded`, `invite_sent`, `demo_held`, `pilot_started`.
- **Scope:** an event exists only if a needed metric uses it. Start from the metric formulas and work backward to the events.
- **One event per state change**, not per screen view. Use page views only when a metric genuinely needs them, such as landing-page tests.
- **Prefer events the system of record already emits**, such as CRM stage changes, billing webhooks and database status changes.

## Required properties (every event)

| Property | Notes |
|---|---|
| `account_id` | Required on every event. |
| `user_id` | Required on every event. |
| `user_role` | Use the Impact Map actor type where it applies. |
| `plan` | Required on every event. |
| `icp` | A, B, C or none, as in Core Strategy. |
| `partner_or_channel` | Required on every event. |
| `experiment_id` and `variant` | Only when the user was exposed to an experiment. Use the Experiments Engine `#` and A/B. |
| `timestamp` | In UTC. |

Add event-specific properties only when a formula needs them, for example `route_id` to count distinct routes, or `amount` for revenue.

## Formulas

| Part | Rule |
|---|---|
| Numerator and denominator | Written with event names, for example `count distinct account_id with pilot_started` / `count distinct account_id with demo_held`. Counts (#) have no denominator. |
| Window | Per week, per month, or within N days of a starting event. Weekly KPIs use the Settings interval. |
| Cohort | For conversion metrics, which units enter the denominator: for example "accounts whose demo_held falls in the week". Cohort-based is better than window-based when stages take days. |
| KR / Impact ID | Link every formula to a KR, an Impact ID, or both. A metric that serves neither is a candidate to drop. |

## Where events fire

| Where | Use for | Why |
|---|---|---|
| server | Anything with money or status: payments, plan changes, pilots, contracts, deletions | Reliable, cannot be blocked by ad blockers, matches billing and the database. |
| client | UI behavior with no server trace: clicks, views, form starts | Only when there is no server equivalent. |
| CRM | Sales stages: demo held, proposal sent, closed | The CRM is the source of truth for the sales funnel. |
| partner | Actions that happen in a partner's system | Received through a webhook or import. |

## Quality rules

- **Test accounts:** flag them with an `is_test` account property, or an internal email domain, and exclude them in every formula.
- **Duplicates:** use an idempotency key, such as an event_id or an entity id plus the status. Count distinct entities, not raw events, for stage metrics.
- **Backfills:** load historical events with their original timestamp and `backfilled=true`. Never mix backfills into the weekly checks for the backfilled weeks.
- **Weekly check:** for each event, compare the week's count with the source of truth (the database, billing or the CRM). If the difference is over 5%, the owner investigates before any experiment is read on that metric.

## Gaps and order

1. Events that unblock **Live** experiments. A live test with an untracked target metric cannot be read.
2. Events behind **this week's bottleneck**.
3. Events for the **KR metrics** with the biggest gap.
4. Everything else, if it fits within the 15-event budget.

For each Impact Map behavior that remains NOT TRACKED, give the smallest fix: a CRM field, a form field, a server log line, or a weekly manual count with an owner. A manual count is a valid first step.
