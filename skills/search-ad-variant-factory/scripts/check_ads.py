#!/usr/bin/env python3
"""Check responsive search ad text against Google's limits and against the owner's own facts, then write a file
for Google Ads Editor.

Usage:
  python3 check_ads.py --facts <facts.md> --ads <ads.json> [--voice <brand-voice.md>] [--csv <out.csv>] [--json]

Standard library only. Reads files, writes files, makes no network call.
  --facts  the source facts: one fact per line starting "- " (taken from the owner's site or product list)
  --ads    the ad text to check (format in reference/output_format.md)
  --voice  the brand voice file; bullets under a heading "Never use" are banned words or marks
  --csv    write the Google Ads Editor import file, only when nothing FAILs
Exit code: 0 = no FAIL, 1 = at least one FAIL (no CSV written), 2 = a file could not be read.

Limits (Google Ads Help, "About responsive search ads", read 5 Dec 2026): headline up to 30 characters, description
up to 90, each display path up to 15; 3 to 15 headlines, 2 to 4 descriptions; every character in a double-width
language (Chinese, Japanese, Korean) counts as 2. Pins: HEADLINE_1-3, DESCRIPTION_1-2 (Google Ads API guide).
"""
import argparse, csv, json, re, sys, unicodedata

HEAD_MAX, DESC_MAX, PATH_MAX = 30, 90, 15
HEAD_COUNT, DESC_COUNT = (3, 15), (2, 4)
HEAD_PINS = {"HEADLINE_1", "HEADLINE_2", "HEADLINE_3"}
DESC_PINS = {"DESCRIPTION_1", "DESCRIPTION_2"}
THIN_FACTS = 8   # fewer facts than this: the source is "thin"; write only what the facts carry, never pad to 15

# Words that make a claim. A line may use one only if the same word is in the source facts.
CLAIM_WORDS = [
    "best", "no.1", "no. 1", "#1", "number one", "top", "leading", "cheapest", "lowest", "cheap", "affordable",
    "guarantee", "guaranteed", "warranty", "award", "award-winning", "certified", "licensed", "accredited",
    "specialist", "specialists", "expert", "experts", "trusted", "free", "discount", "sale", "promo", "promotion",
    "fastest", "same-day", "same day", "24/7", "years", "rated", "reviews", "official", "no obligation",
]
PHONE = re.compile(r"(?<!\d)(?:\+?65[\s-]?)?[3689]\d{3}[\s-]?\d{4}(?!\d)")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def width(text):
    """Characters as Google counts them: double-width (East Asian wide or full-width) count as 2."""
    return sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in text)


def read_facts(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    return [l[2:].strip() for l in lines if l.startswith("- ") and l[2:].strip()]


def read_never(path):
    if not path:
        return []
    out, on = [], False
    for l in open(path, encoding="utf-8").read().splitlines():
        if l.startswith("#"):
            on = "never use" in l.lower()
        elif on and l.startswith("- "):
            out.append(l[2:].strip().strip('"').strip("`"))
    return [w for w in out if w]


def digits(s):
    return {n.replace(",", "") for n in NUMBER.findall(s)}


def has_word(text, word):
    if re.fullmatch(r"[a-z]+", word):
        return re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", text) is not None
    return word in text


def check_line(kind, text, facts_text, fact_digits, never, findings, warnings, where):
    low = text.lower()
    limit = HEAD_MAX if kind == "headline" else DESC_MAX
    w = width(text)
    if not text.strip():
        findings.append("%s: empty %s" % (where, kind))
        return
    if w > limit:
        findings.append("%s: %s is %d characters, the limit is %d: '%s'" % (where, kind, w, limit, text))
    phones = PHONE.findall(text)
    if phones:
        findings.append("%s: phone number in ad text (Google's editorial policy does not allow it): '%s'" % (where, text))
    rest = PHONE.sub(" ", text)
    for n in sorted(digits(rest)):
        if n not in fact_digits:
            findings.append("%s: the number '%s' is not in the source facts (invented price, offer or claim?): '%s'"
                            % (where, n, text))
    if "%" in rest and not any("%" in f for f in facts_text):
        findings.append("%s: a percentage, and the source facts give none: '%s'" % (where, text))
    src = " ".join(facts_text).lower()
    for cw in CLAIM_WORDS:
        if has_word(low, cw) and not has_word(src, cw):
            findings.append("%s: the claim '%s' is not in the source facts: '%s'" % (where, cw, text))
    for bad in never:
        if bad and (has_word(low, bad.lower()) if re.fullmatch(r"[A-Za-z]+", bad) else bad.lower() in low):
            findings.append("%s: the brand voice file says never use '%s': '%s'" % (where, bad, text))
    if re.search(r"([!?.])\1", text):
        warnings.append("%s: repeated punctuation may be disapproved (editorial policy): '%s'" % (where, text))
    caps = [t for t in re.findall(r"[A-Za-z]{4,}", text) if t.isupper() and t not in " ".join(facts_text)]
    if caps:
        warnings.append("%s: word in capitals (%s) may be disapproved (editorial policy): '%s'"
                        % (where, ", ".join(caps), text))


def check_group(g, facts, never, gi):
    findings, warnings = [], []
    name = g.get("ad_group") or "ad group %d" % (gi + 1)
    heads = g.get("headlines") or []
    descs = g.get("descriptions") or []
    fd = set()
    for f in facts:
        fd |= digits(f)
    for k, (items, lo_hi, kind, pins) in {"H": (heads, HEAD_COUNT, "headline", HEAD_PINS),
                                         "D": (descs, DESC_COUNT, "description", DESC_PINS)}.items():
        lo, hi = lo_hi
        if not lo <= len(items) <= hi:
            findings.append("%s: %d %ss; a responsive search ad needs %d to %d" % (name, len(items), kind, lo, hi))
        seen = {}
        for i, it in enumerate(items):
            text = it.get("text", "") if isinstance(it, dict) else str(it)
            where = "%s %s%d" % (name, k, i + 1)
            check_line(kind, text, facts, fd, never, findings, warnings, where)
            key = re.sub(r"\W+", " ", text.lower()).strip()
            if key in seen:
                warnings.append("%s: same text as %s%d: '%s'" % (where, k, seen[key] + 1, text))
            seen.setdefault(key, i)
            pin = it.get("pin") if isinstance(it, dict) else None
            if pin and pin not in pins:
                findings.append("%s: pin '%s' is not allowed for a %s (allowed: %s)"
                                % (where, pin, kind, ", ".join(sorted(pins))))
    p1, p2 = g.get("path1", "") or "", g.get("path2", "") or ""
    for label, p in (("path 1", p1), ("path 2", p2)):
        if width(p) > PATH_MAX:
            findings.append("%s: %s is %d characters, the limit is %d: '%s'" % (name, label, width(p), PATH_MAX, p))
        if re.search(r"\s", p):
            warnings.append("%s: %s has a space; use a hyphen: '%s'" % (name, label, p))
    if p2 and not p1:
        findings.append("%s: path 2 is set without path 1" % name)
    url = g.get("final_url", "")
    if not re.match(r"https?://", url or ""):
        findings.append("%s: no final URL (the page the ad opens)" % name)
    return {"ad_group": name, "campaign": g.get("campaign", ""), "headlines": len(heads), "descriptions": len(descs),
            "findings": findings, "warnings": warnings}


def editor_rows(groups):
    cols = ["Campaign", "Ad group"] + ["Headline %d" % i for i in range(1, 16)] + \
           ["Headline %d position" % i for i in range(1, 16)] + ["Description %d" % i for i in range(1, 5)] + \
           ["Description %d position" % i for i in range(1, 5)] + ["Path 1", "Path 2", "Final URL", "Status"]
    rows = []
    for g in groups:
        r = {c: "" for c in cols}
        r.update({"Campaign": g.get("campaign", ""), "Ad group": g.get("ad_group", ""), "Path 1": g.get("path1", ""),
                  "Path 2": g.get("path2", ""), "Final URL": g.get("final_url", ""), "Status": "Paused"})
        for i, h in enumerate(g.get("headlines", [])):
            r["Headline %d" % (i + 1)] = h["text"]
            if h.get("pin"):
                r["Headline %d position" % (i + 1)] = h["pin"].split("_")[1]
        for i, d in enumerate(g.get("descriptions", [])):
            r["Description %d" % (i + 1)] = d["text"]
            if d.get("pin"):
                r["Description %d position" % (i + 1)] = d["pin"].split("_")[1]
        rows.append(r)
    return cols, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--facts", required=True)
    ap.add_argument("--ads", required=True)
    ap.add_argument("--voice")
    ap.add_argument("--csv")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        facts = read_facts(a.facts)
        never = read_never(a.voice)
        ads = json.load(open(a.ads, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("Could not read a file: %s" % e, file=sys.stderr)
        sys.exit(2)
    groups = ads.get("ad_groups", [])
    for g in groups:
        g.setdefault("final_url", ads.get("final_url", ""))
        g.setdefault("campaign", ads.get("campaign", ""))
    results = [check_group(g, facts, never, i) for i, g in enumerate(groups)]
    notes = ["%d source facts read" % len(facts)]
    if len(facts) < THIN_FACTS:
        notes.append("thin source: %d facts, fewer than %d. Write only what the facts carry; do not pad to 15 "
                     "headlines. Prices, years, reviews or offers the owner confirms in writing would add facts"
                     % (len(facts), THIN_FACTS))
    if not facts:
        results.append({"ad_group": "-", "findings": ["no source facts (no lines starting '- '): nothing can be "
                        "checked against; write no ad until the owner gives a source"], "warnings": []})
    if not groups:
        results.append({"ad_group": "-", "findings": ["no ad groups in the ads file"], "warnings": []})
    fail = any(r["findings"] for r in results)
    out = {"verdict": "FAIL" if fail else "PASS", "notes": notes, "ad_groups": results, "csv": None}
    if a.csv and not fail:
        cols, rows = editor_rows(groups)
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        out["csv"] = a.csv
        notes.append("Editor file written with Status 'Paused': %s" % a.csv)
    elif a.csv:
        notes.append("Editor file NOT written: fix every FAIL first")
    if a.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print("Verdict: %s" % out["verdict"])
        for n in notes:
            print("NOTE  " + n)
        for r in results:
            print("\n%s (%s headlines, %s descriptions)" % (r["ad_group"], r.get("headlines", 0), r.get("descriptions", 0)))
            for f in r["findings"]:
                print("FAIL  " + f)
            for w_ in r["warnings"]:
                print("WARN  " + w_)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
