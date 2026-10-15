#!/usr/bin/env python3
"""Clean raw feedback and count tagged themes by distinct account.

Step 0, clean:
    python feedback_prep.py clean raw.csv --room room.json [--keep-accounts] [--names names.txt] > items.json

    raw.csv columns: date, channel, account, text (optional: source_id).
    - Removes emails, phone numbers, URLs, long ID-like numbers, and any name
      listed in names.txt (one per line). Account names are replaced with
      "Account 1", "Account 2"... unless --keep-accounts (the mapping is
      printed to stderr only, so it never lands in the output).
    - Removes duplicates: the same account with near-identical text across
      channels (word overlap >= 0.8) keeps the earliest item.
    - Assigns FB IDs continuing from the Feedback Log (room.json next_id).
    - Keeps the original wording: "text" is the redacted original, never
      rewritten. Names not in names.txt can survive: review before sharing.

Step 2, themes (after the agent tags each item and adds "theme"):
    python feedback_prep.py themes tagged.json --room room.json

    tagged.json: the items from "clean" with these fields added:
      actor_type, icp (A/B/C/none), type, impact_id ("none"), experiment_row ("none"),
      excerpt (a verbatim substring of text), theme
    Prints the tagged table, themes ranked by distinct accounts (an account
    counts once per theme), ICP split, non-ICP share, and checks: excerpts
    that are not verbatim, unknown Impact IDs or experiment rows.
"""

import argparse
import csv
import json
import re
import sys
from collections import defaultdict

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
URL = re.compile(r"https?://\S+")
LONG_ID = re.compile(r"\b(?=[A-Za-z0-9-]*\d)[A-Za-z0-9-]{10,}\b")


def words(t):
    return set(re.findall(r"[a-z0-9]+", t.lower()))


def redact(text, names):
    text = EMAIL.sub("[email]", text)
    text = URL.sub("[link]", text)
    text = PHONE.sub("[phone]", text)
    text = LONG_ID.sub("[id]", text)
    for n in names:
        if n:
            text = re.sub(r"\b%s\b" % re.escape(n), "[name]", text, flags=re.I)
    return text


def clean(args):
    room = json.load(open(args.room)) if args.room else {}
    start = int(str(room.get("feedback_log", {}).get("next_id", "FB-001")).split("-")[1])
    names = [l.strip() for l in open(args.names)] if args.names else []
    rows = list(csv.DictReader(open(args.csv, newline="")))
    rows.sort(key=lambda r: r.get("date") or "")
    alias, kept, dropped = {}, [], []
    for r in rows:
        acct = (r.get("account") or "").strip() or "unknown"
        if not args.keep_accounts:
            if acct not in alias:
                alias[acct] = "Account %d" % (len(alias) + 1)
        text = redact((r.get("text") or "").strip(), names + ([] if args.keep_accounts else [a for a in alias if a != "unknown"]))
        dup = None
        for k in kept:
            if k["_acct"] == acct:
                a, b = words(k["text"]), words(text)
                if a and b and len(a & b) / float(len(a | b)) >= 0.8:
                    dup = k
                    break
        if dup:
            dup["also_in_channels"].append(r.get("channel"))
            dropped.append(text[:60])
            continue
        kept.append({"_acct": acct, "date": r.get("date"), "channel": r.get("channel"),
                     "account": acct if args.keep_accounts else alias[acct], "text": text, "also_in_channels": []})
    for i, k in enumerate(kept):
        k["fb_id"] = "FB-%03d" % (start + i)
        del k["_acct"]
    if alias:
        sys.stderr.write("Account aliases (keep private, not in output):\n")
        for a, b in alias.items():
            sys.stderr.write("  %s = %s\n" % (b, a))
    sys.stderr.write("%d items kept, %d duplicates removed.\n" % (len(kept), len(dropped)))
    print(json.dumps(kept, indent=2))


def themes(args):
    room = json.load(open(args.room)) if args.room else {}
    items = json.load(open(args.tagged))
    impact_ids = {str(r.get("Impact ID")) for r in room.get("impact_map", {}).get("rows", [])}
    exp_rows = {str(e.get("_row")) for e in room.get("experiments", [])} | {str(e.get("#")) for e in room.get("experiments", [])}
    issues = []
    accounts = {i["account"] for i in items}
    for i in items:
        ex = i.get("excerpt") or ""
        if ex and ex not in i.get("text", ""):
            issues.append("%s: excerpt is not a verbatim part of the original text." % i["fb_id"])
        imp = str(i.get("impact_id") or "none")
        if imp != "none" and imp not in impact_ids:
            issues.append("%s: Impact ID %s is not on the Impact Map." % (i["fb_id"], imp))
        er = str(i.get("experiment_row") or "none")
        if er != "none" and er not in exp_rows:
            issues.append("%s: experiment row %s does not exist." % (i["fb_id"], er))
        if not i.get("theme"):
            issues.append("%s: no theme." % i["fb_id"])

    out = ["## A. Tagged list", "",
           "| FB ID | Date | Channel | Account | Actor type | ICP | Type | Impact ID | Experiment row # | Short excerpt |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for i in items:
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            i["fb_id"], i.get("date"), i.get("channel") + ("; also " + ", ".join(i["also_in_channels"]) if i.get("also_in_channels") else ""),
            i["account"], i.get("actor_type"), i.get("icp"), i.get("type"), i.get("impact_id") or "none",
            i.get("experiment_row") or "none", (i.get("excerpt") or "").replace("|", "/")))

    by = defaultdict(list)
    for i in items:
        by[i.get("theme") or "untagged"].append(i)
    ranked = []
    for th, its in by.items():
        accts = {}
        for i in its:
            accts.setdefault(i["account"], i)
        icp = defaultdict(int)
        for a, i in accts.items():
            icp[i.get("icp") or "none"] += 1
        links = sorted({str(i.get("impact_id")) for i in its if str(i.get("impact_id") or "none") != "none"})
        ranked.append({"theme": th, "accounts": len(accts), "share": len(accts) / float(len(accounts)) if accounts else 0,
                       "icp": dict(icp), "example": next((i.get("excerpt") for i in its if i.get("excerpt")), ""),
                       "impact_ids": links, "non_icp_share": icp.get("none", 0) / float(len(accts))})
    ranked.sort(key=lambda r: -r["accounts"])
    out += ["", "## B. Themes (distinct accounts; %d accounts in total)" % len(accounts), "",
            "| Theme | Accounts | % of accounts | ICP split | Example | Impact IDs tagged | Non-ICP share |", "|---|---|---|---|---|---|---|"]
    for r in ranked:
        out.append("| %s | %d | %.0f%% | %s | %s | %s | %.0f%%%s |" % (
            r["theme"], r["accounts"], r["share"] * 100, ", ".join("%s: %d" % kv for kv in sorted(r["icp"].items())),
            (r["example"] or "")[:90].replace("|", "/"), ", ".join(r["impact_ids"]) or "none",
            r["non_icp_share"] * 100, " (FLAG: mostly non-ICP)" if r["non_icp_share"] > 0.5 else ""))
    out += ["", "Confirming metric, KR link and 'suggests new experiment?' are judgment: add them from the sheet.", "",
            "## Checks"] + (["- " + x for x in issues] or ["- none"])
    print("\n".join(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("clean")
    c.add_argument("csv")
    c.add_argument("--room")
    c.add_argument("--keep-accounts", action="store_true")
    c.add_argument("--names")
    t = sub.add_parser("themes")
    t.add_argument("tagged")
    t.add_argument("--room")
    args = ap.parse_args()
    if args.cmd == "clean":
        clean(args)
    elif args.cmd == "themes":
        themes(args)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
