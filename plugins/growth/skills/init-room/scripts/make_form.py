#!/usr/bin/env python3
"""Render an inline elicitation form (Claude apps' visual widget) from a JSON spec.

Usage:
    python make_form.py spec.json [--lang es] [--omit name1,name2] [--options field=A|B|C]

Prints an HTML fragment that follows the host's locked elicitation structure:
the .elicit form, header, body of .elicit-group blocks, and Skip/Continue
footer. The host wires the toggles, the "Other" reveal, file upload and
submit, so the output has no script and no style block. Pass it unchanged to
the widget tool. Answers come back as the user's next message.

--room   room.json from read_room.py; fills groups that declare "options_from"
         (krs, experiments, bottleneck_weeks, impact_ids, owners, icps, customers)
--omit   drop fields you already inferred (ask only what is unknown)
--options  replace a field's options with inferred candidates, for example
           --options "company_name=DashOne|Loopr|Brigate" (turns a text field into pills)
See references/asking.md for the spec format and when to use this.
"""

import argparse
import html
import json
import sys

HEADER_ICON = ('<svg viewBox="0 0 20 20" fill="currentColor"><path d="M11.586 2a1.5 1.5 0 0 1 1.06.44l2.914 2.914a1.5 1.5 0 0 1 .44 1.06V16.5a1.5 1.5 0 0 1-1.5 1.5h-9a1.5 1.5 0 0 1-1.492-1.347L4 16.5v-13A1.5 1.5 0 0 1 5.5 2zM5.5 3a.5.5 0 0 0-.5.5v13a.5.5 0 0 0 .5.5h9a.5.5 0 0 0 .5-.5V7h-2.5A1.5 1.5 0 0 1 11 5.5V3zm7.04 10.304a.5.5 0 0 1 .92.392c-.295.69-.871 1.304-1.66 1.304-.487 0-.892-.234-1.2-.574-.309.34-.713.574-1.2.574-.486 0-.892-.233-1.2-.574-.31.34-.714.574-1.2.574a.5.5 0 0 1 0-1c.212 0 .52-.18.74-.696l.034-.067a.5.5 0 0 1 .886.067c.221.516.528.696.74.696.213 0 .52-.18.74-.696l.035-.067a.5.5 0 0 1 .885.067c.22.516.527.696.74.696s.519-.18.74-.696m0-4a.5.5 0 0 1 .92.392c-.295.69-.871 1.304-1.66 1.304-.487 0-.892-.234-1.2-.574-.309.34-.713.574-1.2.574-.486 0-.892-.233-1.2-.574-.31.34-.714.574-1.2.574a.5.5 0 0 1 0-1c.212 0 .52-.18.74-.696l.034-.067a.5.5 0 0 1 .886.067c.221.516.528.696.74.696.213 0 .52-.18.74-.696l.035-.067a.5.5 0 0 1 .885.067c.22.516.527.696.74.696s.519-.18.74-.696M12 5.5a.5.5 0 0 0 .5.5h2.293L12 3.207z"/></svg>')
UPLOAD_ICON = ('<svg viewBox="0 0 20 20" fill="currentColor"><path d="M16.5 13a.5.5 0 0 1 .5.5v2a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 3 15.5v-2a.5.5 0 0 1 1 0v2a.5.5 0 0 0 .5.5h11a.5.5 0 0 0 .5-.5v-2a.5.5 0 0 1 .5-.5M10 3a.5.5 0 0 1 .374.168l4 4.5.059.082a.5.5 0 0 1-.732.65l-.075-.068L10.5 4.814V13.5a.5.5 0 0 1-1 0V4.814L6.374 8.332a.5.5 0 0 1-.748-.664l4-4.5.08-.071A.5.5 0 0 1 10 3"/></svg>')
CARD_STYLE = ("border-radius:12px; padding:14px 16px; display:flex; gap:12px; align-items:flex-start; "
              "text-align:left; min-width:180px; box-shadow:0 1px 2px rgba(0,0,0,0.04)")
MAX_GROUPS = 6

# Form chrome per language. The spec can override any key at its top level
# ("title", "other_label", "other_placeholder", "file_placeholder", "skip_label",
# "submit_label", "sr_text"). Question text and options are the spec's own
# content: for a non-English founder, render a translated copy of the spec.
LOCALES = {
    "en": {"title": "{subject} details", "other_label": "Other", "other_placeholder": "Tell me more",
           "file_placeholder": "or paste the key details here", "skip_label": "Skip", "submit_label": "Continue",
           "choose_file": "Choose file", "sr_text": "{subject} form: {n} questions to answer before continuing."},
    "es": {"title": "Detalles: {subject}", "other_label": "Otro", "other_placeholder": "Cuéntame más",
           "file_placeholder": "o pega aquí los datos clave", "skip_label": "Omitir", "submit_label": "Continuar",
           "choose_file": "Elegir archivo", "sr_text": "Formulario {subject}: {n} preguntas antes de continuar."},
    "pt": {"title": "Detalhes: {subject}", "other_label": "Outro", "other_placeholder": "Conte mais",
           "file_placeholder": "ou cole aqui os dados principais", "skip_label": "Pular", "submit_label": "Continuar",
           "choose_file": "Escolher arquivo", "sr_text": "Formulário {subject}: {n} perguntas antes de continuar."},
}


def e(s):
    return html.escape(str(s), quote=True)


def opt_list(group):
    out = []
    for o in group.get("options", []):
        out.append(o if isinstance(o, dict) else {"value": o})
    return out


def render_group(g, L):
    other_label = L["other_label"]
    name, q, t = g["name"], g["question"], g.get("type", "text")
    lines = ['<div class="elicit-group">', '<label class="elicit-question">%s</label>' % e(q)]
    if t in ("text", "textarea"):
        ph = g.get("placeholder", "")
        rows = ' rows="2"' if t == "text" else ""
        lines.append('<textarea class="elicit-textarea" data-name="%s" placeholder="%s"%s></textarea>' % (e(name), e(ph), rows))
    elif t == "date":
        lines.append('<input type="date" class="elicit-date" data-name="%s">' % e(name))
    elif t == "range":
        lines.append('<div style="display:flex; align-items:center; gap:12px">'
                     '<span style="font-size:13px; color:var(--text-secondary)">%s</span>'
                     '<input type="range" data-name="%s" min="%s" max="%s" step="%s" value="%s" style="flex:1">'
                     '<span style="font-size:13px; color:var(--text-secondary)">%s</span></div>' % (
                         e(g.get("low", g.get("min", 0))), e(name), e(g.get("min", 0)), e(g.get("max", 10)),
                         e(g.get("step", 1)), e(g.get("value", g.get("min", 0))), e(g.get("high", g.get("max", 10)))))
    elif t == "file":
        lines += ['<div class="elicit-files" data-name="%s">' % e(name),
                  '<label class="elicit-dropzone">', UPLOAD_ICON, '<span>%s</span>' % e(L["choose_file"]),
                  '<input type="file" multiple>', '</label>', '</div>',
                  '<textarea class="elicit-textarea" data-name="%s_text" placeholder="%s"></textarea>' % (
                      e(name), e(g.get("placeholder", L["file_placeholder"])))]
    elif t in ("pills", "cards"):
        multi = "true" if g.get("multi") else "false"
        lines.append('<div class="elicit-pills" data-name="%s" data-multi="%s">' % (e(name), multi))
        for o in opt_list(g):
            v = o["value"]
            if t == "cards":
                icon = '<i class="ti %s" style="font-size:20px" aria-hidden="true"></i>' % e(o["icon"]) if o.get("icon") else ""
                sub = '<br><span style="font-size:11px; color:var(--text-muted)">%s</span>' % e(o["subtitle"]) if o.get("subtitle") else ""
                lines.append(
                    '<button type="button" class="elicit-pill" data-value="%s" style="%s">%s'
                    '<span><span style="font-size:13px; font-weight:500">%s</span>%s</span></button>' % (
                        e(v), CARD_STYLE, icon, e(o.get("label", v)), sub))
            else:
                lines.append('<button type="button" class="elicit-pill" data-value="%s">%s</button>' % (e(v), e(o.get("label", v))))
        if g.get("other", True):
            lines.append('<button type="button" class="elicit-pill" data-value="Other" data-other>%s</button>' % e(other_label))
        lines.append('</div>')
        if g.get("other", True):
            lines.append('<input type="text" class="elicit-other" data-for="%s" placeholder="%s" hidden>' % (
                e(name), e(g.get("other_placeholder", L["other_placeholder"]))))
    else:
        raise ValueError("Unknown type %s for %s" % (t, name))
    lines.append('</div>')
    return "\n".join(lines)


MAX_OPTIONS = 8


def options_from(src, room):
    """Options for a choice group, read from room.json (read_room.py output).
    src: {"source": "krs|experiments|bottleneck_weeks|impact_ids|owners|icps|customers",
          "status": ["Planning"] (experiments only), "kr": "KR2" (impact_ids only)}"""
    kind = src["source"]
    out = []
    if kind == "krs":
        for k in room.get("krs", []):
            out.append({"value": k.get("kr_id") or k.get("Key Result (KR1, KR2...)"),
                        "label": str(k.get("Key Result (KR1, KR2...)"))[:40],
                        "subtitle": "Target %s | owner %s" % (k.get("Target Outcome (W12)"), k.get("Owner") or "TBD")})
    elif kind == "experiments":
        st = src.get("status")
        for x in room.get("experiments", []):
            if st and x.get("Status") not in st:
                continue
            out.append({"value": "#%s" % x.get("#"), "label": "#%s %s" % (x.get("#"), str(x.get("Experiment Name") or "")[:32]),
                        "subtitle": "%s | %s" % (x.get("Status") or "-", x.get("Target Metric") or "no target metric")})
    elif kind == "bottleneck_weeks":
        for b in reversed(room.get("bottlenecks", {}).get("rows", [])):
            out.append({"value": b.get("Week"), "label": b.get("Week"), "subtitle": str(b.get("Biggest Bottleneck"))[:45]})
    elif kind == "impact_ids":
        for r in room.get("impact_map", {}).get("rows", []):
            if src.get("kr") and str(r.get("Goal (KR#)")).upper() != src["kr"].upper():
                continue
            out.append({"value": r.get("Impact ID"), "label": "%s %s" % (r.get("Impact ID"), r.get("Actor")),
                        "subtitle": str(r.get("Behavior change"))[:45]})
    elif kind == "owners":
        seen = []
        for v in [k.get("Owner") for k in room.get("krs", [])] + [x.get("Owner") for x in room.get("experiments", [])]:
            if v and v not in seen:
                seen.append(v)
        out = [{"value": v} for v in seen]
    elif kind == "icps":
        out = [{"value": i["label"], "subtitle": str(i.get("icp"))[:45]} for i in room.get("core_strategy", {}).get("icps", [])]
    elif kind == "customers":
        out = [{"value": c.get("Customer / Partner"), "subtitle": str(c.get("Segment") or "")[:45]}
               for c in room.get("core_strategy", {}).get("icp_validation", [])]
    else:
        raise ValueError("Unknown options source %s" % kind)
    if len(out) > MAX_OPTIONS:
        sys.stderr.write("Note: %s has %d options; showing the first %d, the rest go through 'Other'.\n" % (kind, len(out), MAX_OPTIONS))
        out = out[:MAX_OPTIONS]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--room", help="room.json from read_room.py, for groups with options_from")
    ap.add_argument("--omit", default="")
    ap.add_argument("--options", action="append", default=[])
    ap.add_argument("--lang", default="en", help="form chrome language: %s" % ", ".join(sorted(LOCALES)))
    ap.add_argument("--other-label", help="override the Other option label")
    args = ap.parse_args()
    spec = json.load(open(args.spec))
    omit = {x.strip() for x in args.omit.split(",") if x.strip()}
    overrides = {}
    for o in args.options:
        k, v = o.split("=", 1)
        overrides[k.strip()] = [x.strip() for x in v.split("|") if x.strip()]
    room = json.load(open(args.room)) if args.room else None
    groups = []
    for g in spec["groups"]:
        if g["name"] in omit:
            continue
        if g.get("options_from"):
            if room is None:
                sys.exit('Group "%s" reads its options from the Growth Room: pass --room room.json.' % g["name"])
            opts = options_from(g["options_from"], room)
            if not opts:
                sys.stderr.write('Note: no options found for "%s" in the Growth Room; it becomes a text question.\n' % g["name"])
                g = dict(g, type="text")
            else:
                g = dict(g, options=list(g.get("options", [])) + opts)
        if g["name"] in overrides:
            g = dict(g, type="pills" if g.get("type") not in ("pills", "cards") else g["type"], options=overrides[g["name"]],
                     other=g.get("other", True))
        if g.get("type") in ("pills", "cards") and not g.get("options"):
            sys.exit('Group "%s" has no options: fill them with --options "%s=A|B|C" (they come from your analysis).' % (g["name"], g["name"]))
        groups.append(g)
    if not groups:
        sys.exit("Nothing left to ask: every field was omitted. Skip the form and proceed with what you inferred.")
    if len(groups) > MAX_GROUPS:
        sys.exit("%d questions; split the form (max %d per form)." % (len(groups), MAX_GROUPS))
    choice = [g for g in groups if g.get("type") in ("pills", "cards")]
    if len(choice) >= 3 and not any(g.get("type") == "cards" for g in choice):
        sys.stderr.write("Note: 3+ choice groups and none are cards; consider making one a cards group.\n")
    L = dict(LOCALES.get(args.lang, LOCALES["en"]))
    for k in L:
        if spec.get(k):
            L[k] = spec[k]
    if args.other_label:
        L["other_label"] = args.other_label
    fill = {"subject": spec["subject"], "n": len(groups)}
    out = ['<h2 class="sr-only">%s</h2>' % e(L["sr_text"].format(**fill)),
           '<form class="elicit">',
           '<div class="elicit-header">', HEADER_ICON, '<span>%s</span>' % e(L["title"].format(**fill)), '</div>',
           '<div class="elicit-body">']
    out += [render_group(g, L) for g in groups]
    out += ['</div>', '<div class="elicit-footer">',
            '<button type="button" class="elicit-skip">%s</button>' % e(L["skip_label"]),
            '<button type="button" class="elicit-submit">%s</button>' % e(L["submit_label"]),
            '</div>', '</form>']
    print("\n".join(out))


if __name__ == "__main__":
    main()
