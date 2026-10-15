# 500-founders

Claude plugins for founders in the growth phase. The skills are split into plugins by area, so you install only what you need.

| Plugin | What it covers | Skills |
|---|---|---|
| `growth` | The Growth Room, one Google Sheet that holds strategy, OKRs, bottlenecks, KPIs, experiments and cash, plus the skills that read it | `growth:room` (P0), `growth:impact-map` (P1), `growth:productize` (P2), `growth:bottleneck` (P3), `growth:ideas` (P4), `growth:hypothesis` (P5), `growth:score` (P6), `growth:asset` (P7), `growth:concierge` (P8), `growth:readout` (P9), `growth:weekly-review` (P10), `growth:feedback` (P11), `growth:tracking` (P12) |

More plugins for other areas will be added later.

## Install (Claude Code)

```bash
claude plugin marketplace add JuliusCesarius/500-founders
```

```bash
claude plugin install growth@500-founders
```

## Use

Start with the Growth Room, because every other growth skill reads it:

> Set up our Growth Room

> Validate our Growth Room: <Google Sheet link>

The skills that build or check the workbook run Python with `openpyxl`:

```bash
pip install openpyxl
```

## Layout

```
.claude-plugin/marketplace.json     one marketplace, several plugins
plugins/<area>/.claude-plugin/      plugin manifest
plugins/<area>/skills/<skill>/      SKILL.md + references/ + scripts/ + assets/
```

Naming rule: plugin names are short area names (`growth`) and skill names do not repeat the plugin, so a skill is invoked as `growth:room`, not `500-founders-growth:growth-room-builder`.

## License

MIT
