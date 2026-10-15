# Mode B checks

`scripts/validate_growth_room.py` runs everything marked **[script]**. Everything marked **[judgment]** is yours: read the cells before you decide.

## 1. Structure check

Give the exact tab and cell for every problem.

- **[script]** Missing, renamed or reordered tabs.
- **[script]** Missing, renamed or reordered columns and section titles.
- **[script]** Formula cells overwritten with typed values: funnel conversion and gap, Mid-Program Progress Score, KPIs period header, ICE Score and Priority Tier, net and closing cash, Runway Summary, and the whole "KPIs with % change" tab.
- **[script]** Error values: `#VALUE!`, `#REF!`, `#DIV/0!`, `#N/A`, `#NAME?`, `#NUM!`, `#ERROR!`. Cached values only exist in files exported from Google Sheets or Excel. A freshly built file has none.
- **[script]** Missing dropdowns.

## 2. Completeness check

Score each tab as Complete, Partial or Empty.

| Tab | Complete when | Who checks |
|---|---|---|
| Core Strategy | The one-liner and at least 1 ICP are filled, and the validation table has at least 1 real customer or pilot. | script |
| Founder Console | Every KR has a metric, a numeric target and an owner. List the KRs whose baseline is TBD. | script |
| Bottlenecks | This week's row is filled and its action has an owner ("owner: action"). The current week comes from Settings!B2. | script |
| KPIs | Top Level has at most 3 metrics, Why at most 5 and Action at most 7, and last week has actuals. | script |
| Experiments Engine | Every row has a hypothesis with a number, a target metric and an owner, and every Live row had a Last Check-in in the past 7 days. | script |
| Financial Control | The last closed month has cash in and cash out actuals. | script |

## 3. Quality check

| Check | Who | How to judge |
|---|---|---|
| KRs that are outputs (tasks, features shipped) instead of outcomes | script hint + judgment | Verbs like "launch" or "build" are only a signal. Flag it if the KR's number measures activity done by the team rather than a change in customer or business behavior. Suggest an outcome KR that the output would serve. |
| Metrics on KPIs that no KR or experiment uses | script hint + judgment | The script matches names as text. Confirm by meaning: "Demos held" can serve "KR2. Demos per week". |
| KRs with no metric on KPIs | script hint + judgment | Same as above. If it is truly missing, suggest the KPI row, with its section and definition. |
| Experiments not linked to any KR or bottleneck | judgment | Compare Target Metric and Metric It May Impact with the KR metrics and the current bottleneck. |
| Two Live experiments on the same target metric | script | Their results cannot be attributed. Suggest which one to pause. |
| The current bottleneck has no experiment attacking it | script hint + judgment | Look for a non-Done experiment whose target metric or hypothesis addresses the bottleneck. |
| Primary channels with no experiment and no actuals | script hint + judgment | Check Growth Engine "New customers / month" and the experiments. |
| Historical references entered as weekly actuals | script | Text in weekly cells. A number that matches a "Historical reference" in the definition is a judgment call. |
| Forecasts entered as cash actuals | script + judgment | The script catches text such as "forecast" or "budget". Also ask about months after today that hold values. |

## 4. Output

**A. Health table**

| Tab | Status | Issues found | Most important fix |
|---|---|---|---|

**B. Fix list**, ranked by impact on decisions. A broken formula that feeds runway outranks a missing KPI definition. Each item gives the tab, the cell or row, the problem, and the suggested value or wording. Use TBD when only the founder knows.

**C. Questions for the founder**: at most 8, and only for data you cannot infer from the sheet or the files.

**D. "Write it"**: list the exact cells as `Tab!Cell: old → new` and wait for the OK. Never delete founder data.
