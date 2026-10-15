#!/usr/bin/env python3
"""Lint a test asset and its variant: length limits, banned phrases, hook
slots, claims to back up, and whether A and B differ in only one place.

Usage:
    python asset_lint.py --type outreach A.txt B.txt
    python asset_lint.py --type landing A.html B.html
    python asset_lint.py --utm https://example.com/page --campaign exp-12 --source email

Types: landing, outreach, demo-script, offer, proposal, in-product, calculator, invite.
Text, Markdown and HTML are accepted (HTML tags are stripped for word counts).

Outreach: the first line may be "Subject: ..."; the rest is the body. Every
outreach asset must keep a [HOOK] slot for a human-written trigger line.
Landing / offer / calculator: the first heading (# or <h1>) is the hero.
"""

import argparse
import difflib
import re
import sys

BANNED = ["unlock", "seamless", "revolutionize", "revolutionise", "game-changer", "game changer", "cutting-edge",
          "cutting edge", "leverage", "synergy", "best-in-class", "world-class", "next-gen", "supercharge",
          "empower", "disrupt", "frictionless", "robust solution", "state-of-the-art"]
LIMITS = {"subject_chars": 50, "outreach_words": 120, "hero_words": 20}
HERO_TYPES = {"landing", "offer", "calculator"}


def strip_html(t):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I)
    return re.sub(r"<[^>]+>", " ", t)


def word_count(t):
    return len(re.findall(r"\b[\w'’-]+\b", strip_html(t)))


def split_outreach(text):
    lines = text.strip().splitlines()
    subject = None
    if lines and lines[0].lower().startswith("subject:"):
        subject = lines[0].split(":", 1)[1].strip()
        lines = lines[1:]
    return subject, "\n".join(lines).strip()


def hero(text):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S | re.I)
    if m:
        return strip_html(m.group(1)).strip()
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def lint(path, kind):
    text = open(path).read()
    issues, info = [], []
    low = strip_html(text).lower()
    for b in BANNED:
        if re.search(r"\b%s\b" % re.escape(b), low):
            issues.append('Generic phrase "%s".' % b)
    if kind == "outreach":
        subject, body = split_outreach(text)
        if subject is not None:
            info.append("Subject: %d chars." % len(subject))
            if len(subject) >= LIMITS["subject_chars"]:
                issues.append("Subject line is %d chars; keep it under %d." % (len(subject), LIMITS["subject_chars"]))
        n = word_count(body.replace("[HOOK]", ""))
        info.append("Body: %d words (excluding [HOOK])." % n)
        if n >= LIMITS["outreach_words"]:
            issues.append("Outreach body is %d words; keep it under %d." % (n, LIMITS["outreach_words"]))
        if "[HOOK]" not in text:
            issues.append("No [HOOK] slot; outreach needs one per account for a human-written trigger line.")
    if kind in HERO_TYPES:
        h = hero(text)
        if h is None:
            issues.append("No hero found (first '# ' heading or <h1>).")
        else:
            n = word_count(h)
            info.append('Hero: "%s" (%d words).' % (h, n))
            if n >= LIMITS["hero_words"]:
                issues.append("Hero is %d words; keep it under %d." % (n, LIMITS["hero_words"]))
    ctas = re.findall(r"\[CTA[^\]]*\]|<button[^>]*>.*?</button>|<a [^>]*class=\"[^\"]*cta", text, re.I | re.S)
    if len(ctas) > 1:
        issues.append("%d calls to action found; use one." % len(ctas))
    # Any sentence with a number is a claim someone must be able to back up.
    claims = [c for c in re.split(r"(?<=[.!?])\s+|\n", strip_html(text)) if re.search(r"\d", c) and not c.lower().startswith("subject:")]
    seen = set()
    for c in claims:
        c = c.strip()
        if c and c not in seen:
            seen.add(c)
            info.append('Claim to back up with a sheet row or source: "%s"' % c[:120])
    return issues, info


def diff(a_path, b_path):
    a = strip_html(open(a_path).read()).split()
    b = strip_html(open(b_path).read()).split()
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    hunks = []
    for op in sm.get_opcodes():
        if op[0] == "equal":
            continue
        # Merge changes separated by 3 or fewer unchanged words: one edit, not two.
        if hunks and op[1] - hunks[-1][2] <= 3:
            prev = hunks[-1]
            hunks[-1] = ("replace", prev[1], op[2], prev[3], op[4])
        else:
            hunks.append(op)
    out = []
    for tag, i1, i2, j1, j2 in hunks:
        out.append('%s: A "%s" -> B "%s"' % (tag, " ".join(a[i1:i2])[:80], " ".join(b[j1:j2])[:80]))
    return hunks, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--type")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--utm", help="base URL to build A/B tracking links for")
    ap.add_argument("--campaign")
    ap.add_argument("--source", default="outreach")
    args = ap.parse_args()

    if args.utm:
        sep = "&" if "?" in args.utm else "?"
        for v in ("a", "b"):
            print("Version %s: %s%sutm_source=%s&utm_medium=experiment&utm_campaign=%s&utm_content=%s" % (
                v.upper(), args.utm, sep, args.source, args.campaign or "experiment", v))
        if not args.files:
            return
    if not args.type or not args.files:
        ap.error("--type and at least one file are required")

    bad = False
    for label, path in zip("AB", args.files):
        issues, info = lint(path, args.type)
        print("## Version %s (%s)" % (label, path))
        for i in info:
            print("- " + i)
        for i in issues:
            print("- FIX: " + i)
        bad = bad or bool(issues)
        print()
    if len(args.files) == 2:
        hunks, lines = diff(*args.files)
        print("## A vs B")
        if not hunks:
            print("- FIX: A and B are identical.")
            bad = True
        else:
            for l in lines:
                print("- " + l)
            if len(hunks) > 1:
                print("- CHECK: A and B differ in %d places; confirm they are all the same variable (for example the CTA in two spots)." % len(hunks))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
