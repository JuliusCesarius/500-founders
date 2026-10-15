# Productization method

## Step 2. Labels

| Label | Means | Evidence |
|---|---|---|
| PRODUCT | The same for every customer and already done by software. | Zero or near-zero of our hours for every customer. |
| REPEATABLE SERVICE | The same work every time, done by people. | Similar steps and hours across customers (within about 1.5x). |
| CUSTOMER-SIDE | Work the customer must do. Often the real source of delay. | Access, data, approvals or people on the customer's side. Mostly waiting time on our end. |
| CUSTOM | Different for each customer. | The step exists for only one customer, or its scope or hours change a lot between customers. |

**The variation between customers is the evidence.**

- If a step appears for one customer only, it is CUSTOM, or it is missing from the other customers' maps. Ask which.
- If the team calls a step "standard" but its hours vary 3x, label it CUSTOM and say why.
- With data for only one customer, labels are provisional. Mark them provisional and ask for a second customer.

## Step 4. AI and automation candidates

A step qualifies only if all four conditions hold:

1. **Repeated**: it happens for every customer, or most of them.
2. **Clear rules**: someone could write the steps down.
3. **Digital inputs**: files, forms, APIs or emails, not a site visit or a phone negotiation.
4. **Errors catchable**: a human review can catch errors before they reach the customer.

List each qualifying step as:

`Step | What AI or automation would do | What the human still reviews | Hours saved per customer | Calendar days saved | Lowest build ladder rung to test it`

- **Hours saved** must come from the step's measured hours. Saving more than the step's current hours is impossible. If the step's hours are TBD, savings are TBD.
- **Calendar days saved**: only count the days of our own work. Customer waiting time does not shrink because we automated our side.

**Build ladder.** Pick the lowest rung that can test the automation; usually 2 or 3 before 4.

| Rung | Approach |
|---|---|
| 1 | Talk |
| 2 | By hand |
| 3 | Existing tools |
| 4 | AI prototype |
| 5 | Limited release |
| 6 | Full build |

## Step 5. Packaging decision

Sort the steps into four short lists:

- **Turn into product**: steps to move into software (scales with code). Choose steps that are REPEATABLE SERVICE today and pass the Step 4 test.
- **Standardize as a fixed-scope service**: steps to package with a fixed price and a fixed timeline (scales with people). Choose REPEATABLE SERVICE steps that fail the automation test.
- **Price as custom**: steps to quote separately. Give each a rule for when to say no, for example: "Custom integrations over X hours only for deals over Y. Otherwise decline." Use only X and Y values the data supports; otherwise write TBD.
- **Shift to the customer, with support**: customer-side steps we can speed up with templates, checklists or a guided flow. Examples: a data-request checklist sent at signature, or a pre-filled access request for IT.

## Step 6. Challenge it

- **PRODUCT steps that still need people every time.** The script lists them.
- **Custom work hidden inside the standard price.** Look for CUSTOM hours with "Charged separately?" set to No, compared with the deal size.
- **Delays blamed on the wrong side.** Look for customer-side delays we treat as our own problem, and the reverse. Check the script's "delay owner" against the steps.
- **Whether delivery effort is really the growth bottleneck.** Compare it with the current row of the Bottlenecks tab and the funnel:
  - If deals are not closing, faster delivery will not move the KR. Say so.
  - If signed customers wait weeks to reach value, delivery is likely the bottleneck. In that case, write the output E row.

## Hypothesis format for output D

> Because we observed [delivery evidence with source], we believe [packaging or automation change] for [ICP or segment] will move [calendar days to go-live or delivery hours per customer] from [current value from the totals] to [target or TBD] within [days or TBD].
