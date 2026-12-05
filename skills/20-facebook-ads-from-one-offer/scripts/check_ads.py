#!/usr/bin/env python3
"""Check 20 ad versions against the offer file and Meta's text guidance, then write a draft import sheet.

Usage: python3 check_ads.py ads.csv facts.txt [--count 20] [--meta-out meta-import-draft.csv]
                            [--link URL] [--campaign NAME] [--ad-set NAME] [--image FILE] [--page-id ID]

ads.csv columns: ad, angle, primary_text, headline, description, call_to_action
facts.txt: the facts taken from the offer file, one per line (no instructions, no wishes).
Prints PASS, WARN or FAIL per check and exits 1 on any FAIL. Standard library only. No network.
"""
import argparse
import csv
import os
import re
import sys

# Meta's guidance (see reference/meta_ads_text_and_import.md for the pages and the dates read).
LIMITS = {"primary_text": 125, "headline": 40, "description": 25}
HEADLINE_FEED = 27  # Facebook Feed image ads recommend a 27-character headline; longer is a warning.

# Button text in Ads Manager -> value in the import sheet, as listed on Meta's help page.
CTA_IMPORT = {
    "learn more": "LEARN_MORE", "sign up": "SIGN_UP", "book now": "BOOK_TRAVEL",
    "download": "DOWNLOAD", "see details": "SEE_DETAILS", "shop now": "SHOP_NOW", "watch more": "WATCH_MORE",
}

# Claims that need proof. They may appear in an ad only if facts.txt states them.
CLAIM_WORDS = ["best", "#1", "no. 1", "number one", "cheapest", "lowest price", "guarantee", "guaranteed",
               "award", "award-winning", "certified", "accredited", "100%", "free", "limited time",
               "only today", "last chance", "trusted by", "rated", "5-star", "five-star"]

NUM = re.compile(r"(?:S?\$\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?%|\d[\d,]*(?:\.\d+)?)")
COLS = ["ad", "angle", "primary_text", "headline", "description", "call_to_action"]

fails = 0


def report(level, msg):
    global fails
    print(f"{level:5} {msg}")
    if level == "FAIL":
        fails += 1


def norm_num(s):
    return re.sub(r"[S$,\s]", "", s).rstrip("%").lstrip("0") or "0"


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("ads")
    p.add_argument("facts")
    p.add_argument("--count", type=int, default=20)
    p.add_argument("--meta-out")
    p.add_argument("--link", default="")
    p.add_argument("--campaign", default="")
    p.add_argument("--ad-set", default="")
    p.add_argument("--image", default="")
    p.add_argument("--page-id", default="")
    a = p.parse_args()

    offer = open(a.facts, encoding="utf-8-sig").read()
    offer_l = offer.lower()
    offer_nums = {norm_num(m) for m in NUM.findall(offer)}
    rows = list(csv.DictReader(open(a.ads, newline="", encoding="utf-8-sig")))
    header = [h.strip().lower() for h in (rows[0].keys() if rows else [])]

    missing = [c for c in COLS if c not in header]
    report("FAIL" if missing else "PASS", f"columns present{': missing ' + ', '.join(missing) if missing else ''}")
    if missing:
        sys.exit(1)
    rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items()} for r in rows]

    report("PASS" if len(rows) == a.count else "FAIL", f"{len(rows)} ads (expected {a.count})")

    seen = {}
    for r in rows:
        n = r["ad"] or "?"
        for col, lim in LIMITS.items():
            L = len(r[col])
            if L == 0 and col != "description":
                report("FAIL", f"ad {n}: {col} is empty")
            elif L > lim:
                report("FAIL", f"ad {n}: {col} is {L} characters (Meta's guidance: {lim})")
        if HEADLINE_FEED < len(r["headline"]) <= LIMITS["headline"]:
            report("WARN", f"ad {n}: headline is {len(r['headline'])} characters; Facebook Feed shows about {HEADLINE_FEED}")
        cta = r["call_to_action"].lower()
        if cta not in CTA_IMPORT:
            report("WARN", f"ad {n}: call to action '{r['call_to_action']}' has no import value on Meta's page; pick it by hand in Ads Manager")
        text = " ".join([r["primary_text"], r["headline"], r["description"]])
        for m in NUM.findall(text):
            if norm_num(m) not in offer_nums:
                report("FAIL", f"ad {n}: '{m.strip()}' is not in facts.txt (invented number or price?)")
        tl = text.lower()
        for w in CLAIM_WORDS:
            if re.search(r"(?<![a-z-])" + re.escape(w) + r"(?![a-z-])", tl) and w not in offer_l:
                report("FAIL", f"ad {n}: claim '{w}' is not in facts.txt")
        key = (r["primary_text"].lower(), r["headline"].lower())
        if key in seen:
            report("FAIL", f"ad {n}: same text as ad {seen[key]}")
        seen[key] = n
        if not r["angle"]:
            report("FAIL", f"ad {n}: no angle given")

    angles = {r["angle"].lower() for r in rows if r["angle"]}
    report("PASS" if len(angles) >= 5 else "FAIL", f"{len(angles)} different angles (at least 5)")

    if a.meta_out:
        write_meta(rows, a)

    print(f"\n{'FAILED' if fails else 'ALL CHECKS PASSED'}: {fails} fail(s)")
    sys.exit(1 if fails else 0)


def write_meta(rows, a):
    # Column names from Meta's help pages; not tested on a real import (marked not checked).
    cols = ["Campaign Name", "Ad Set Name", "Ad Name", "Ad Status", "Creative Type", "Link Object ID",
            "Body", "Title", "Link Description", "Link", "Call to Action", "Image"]
    os.makedirs(os.path.dirname(os.path.abspath(a.meta_out)), exist_ok=True)
    with open(a.meta_out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([a.campaign, a.ad_set, f"{r['ad']} {r['angle']}"[:35], "Off", "Page post ad",
                        f"o:{a.page_id}" if a.page_id else "", r["primary_text"], r["headline"],
                        r["description"], a.link, CTA_IMPORT.get(r["call_to_action"].lower(), ""), a.image])
    for what, val in (("--link", a.link), ("--campaign", a.campaign), ("--ad-set", a.ad_set),
                      ("--image", a.image), ("--page-id", a.page_id)):
        if not val:
            report("WARN", f"import draft: {what} not given, so that column is blank; fill it before importing")
    report("PASS", f"import draft written to {a.meta_out} (format not checked on a real import)")


if __name__ == "__main__":
    main()
