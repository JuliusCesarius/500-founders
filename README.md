# 500-founders

Claude plugins for startup founders in the growth phase. The skills are grouped into plugins by area, so you install only the ones you need.

## Purpose

Growth-phase founders rarely lack ideas. The usual problems are different:

- The goals, metrics, experiments and cash numbers live in separate places.
- Experiments are chosen by enthusiasm rather than evidence.
- Results get read loosely and are never logged, so the team repeats tests and argues from memory instead of data.

These plugins give Claude a fixed working method for that problem. Everything revolves around one shared Google Sheet, the **Growth Room**, which is the single source of truth for:

- strategy and ICPs
- 12-week OKRs
- this week's bottleneck
- KPIs
- the experiments engine
- cash and runway

Every skill reads the Growth Room before it answers, cites the tab and row behind each claim, and writes back only after you approve the exact cells.

A few rules apply to every skill:

- **Evidence over enthusiasm.** Figures come from the sheet or your data. Anything else is labeled `HYPOTHESIS`, `ESTIMATE` or `TBD`, never invented.
- **Code for arithmetic, the model for judgment.** Totals, conversion rates, sample sizes, ICE scores and statistical reads are computed by bundled Python scripts. Claude handles interviewing, interpreting, writing and deciding.
- **Read-only by default.** Writes are previewed cell by cell (old → new). They only add rows or fill empty cells, unless a skill's job is to change a specific field, such as the scores. Formula cells are never overwritten.
- **One variable per experiment, one bottleneck per week, and accounts counted rather than mentions.**

## Plugins

### `growth`

The Growth Room and the weekly experiment loop around it.

| Skill | Use it to |
|---|---|
| `growth:help-me` | Guided tutor: asks what you need, teaches one concept at a time with your own data, and walks you through the process. Start here if you're new. |
| `growth:assess-room` | Rate each area of the Growth Room (Missing to Compounding) and recommend the next skill. |
| `growth:init-room` | Build the Growth Room from a founder interview, or validate an existing one. |
| `growth:map-impact` | Map a KR to the people whose behavior must change, and the tests that would change it. |
| `growth:productize-delivery` | Split delivery into product, repeatable service, customer-side and custom work, then decide what to automate or charge for. |
| `growth:find-bottleneck` | Find this week's biggest funnel drop and try to disprove it before acting on it. |
| `growth:generate-ideas` | Generate and classify 15 experiment ideas for one behavior, then pick the top 3. |
| `growth:shape-hypothesis` | Turn one idea into a testable experiment: hypothesis, metrics, comparison, sample size and stop rules. |
| `growth:score-experiments` | Rescore experiments with skeptic ICE anchors, then pick what runs next. |
| `growth:build-asset` | Draft the one asset a test needs (copy, outreach, page, script, offer) plus a clean A/B variant. |
| `growth:design-concierge` | Design a Wizard of Oz or Concierge test before building anything. |
| `growth:read-results` | Read a finished experiment honestly, decide what to do next, and log the learning. |
| `growth:prep-weekly-review` | Prepare a one-page weekly review focused on decisions, not status. |
| `growth:tag-feedback` | Turn feedback from every channel into themes, counted by account and linked to goals. |
| `growth:plan-tracking` | Define the smallest set of events that measures every KPI and behavior (15 at most). |

A typical week uses them in this order:

```
prep-weekly-review → find-bottleneck → generate-ideas → shape-hypothesis → score-experiments → build-asset / design-concierge → read-results
```

`map-impact`, `productize-delivery`, `tag-feedback` and `plan-tracking` feed that loop when a goal, a delivery problem, a pile of feedback or a measurement gap needs attention.

More plugins for other areas will be added later.

## Install (Claude Code)

```bash
claude plugin marketplace add JuliusCesarius/500-founders
```

```bash
claude plugin install growth@500-founders
```

The skills that build, read or check the workbook run Python 3 with `openpyxl`:

```bash
pip install openpyxl
```

## Getting started

Connect Google Drive (and Google Sheets, if available) in Claude, then ask:

> Help me get started

or go straight to:

> Set up our Growth Room

> Validate our Growth Room: <Google Sheet link>

Without a connector, Claude builds the Growth Room as an `.xlsx` file. Upload it to Drive and open it with Google Sheets. In later sessions, attach an `.xlsx` export of the sheet.

## Repository layout

```
.claude-plugin/marketplace.json        the marketplace (one marketplace, several plugins)
plugins/<area>/.claude-plugin/         plugin manifest
plugins/<area>/skills/<skill>/         SKILL.md + references/ + scripts/ + assets/
plugins/growth/skills/init-room/references/schema.md   the Growth Room contract every growth skill relies on
```

Naming rule: plugin names are short area names, and skill names do not repeat the plugin. A skill is invoked as `growth:init-room`, not `500-founders-growth:growth-room-builder`.

## Your data

The skills work on your own Growth Room and the files or tools you connect. They do not send your data anywhere else. The feedback skill removes personal data (emails, phone numbers, IDs, names you list) before tagging. Review any output before sharing it outside your team.

## License

Released under the [MIT License](LICENSE). You may use, copy, modify, merge, publish, distribute, sublicense and sell copies of this software. The only condition is that every copy, or every substantial portion of it, keeps the copyright and permission notice.

The software is provided "as is", without warranty of any kind. The skills support decisions; they do not make them. Results, statistical reads and recommendations depend on the data you provide. Treat them as input to your own judgment, not as financial, legal or investment advice.

Copyright (c) 2026 Jules Avila.
