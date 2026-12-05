#!/usr/bin/env python3
"""Check a page's JSON-LD structured data against Google's documented properties. Standard library only.

Usage: python3 check_structured_data.py <url-or-html-file> [--fix-out fixed.jsonld] [--json]

Reads the HTML as served (no JavaScript is run), finds every <script type="application/ld+json"> block, checks it is
valid JSON, and checks LocalBusiness (and its subtypes), Organization and FAQPage items against the properties listed
in ../reference/google_properties.md. Prints a report. With --fix-out, writes a corrected block in which every missing
required property is a "FILL IN" placeholder: it never invents a value.
Exit code: 0 = PASS, 1 = FAIL, 2 = could not read the page.
"""
import json, os, re, sys, urllib.request, urllib.error
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
TYPES = json.load(open(os.path.join(HERE, "schema_types.json")))
LOCAL = set(TYPES["LocalBusiness"])
ORG = set(TYPES["OrganizationOther"])

ADDRESS_PARTS = ["streetAddress", "addressLocality", "addressRegion", "postalCode", "addressCountry"]
LB_RECOMMENDED = ["telephone", "url", "geo", "openingHoursSpecification", "priceRange"]
ORG_RECOMMENDED = ["name", "url", "logo", "address", "telephone", "email", "sameAs", "description"]


class Grab(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks, self._in, self._buf = [], False, []
        self.microdata = self.rdfa = False
        self.iframes = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "itemscope" in a or "itemtype" in a:
            self.microdata = True
        if "typeof" in a or "vocab" in a:
            self.rdfa = True
        if tag == "iframe" and a.get("src"):
            self.iframes.append(a["src"])
        if tag == "script" and (a.get("type") or "").strip().lower() == "application/ld+json":
            self._in, self._buf = True, []

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._in:
            self.blocks.append("".join(self._buf))
            self._in = False


def fetch(src):
    if os.path.exists(src):
        return open(src, encoding="utf-8", errors="replace").read(), src
    req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0 (structured-data check)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace"), r.geturl()


def types_of(item):
    t = item.get("@type", [])
    return [t] if isinstance(t, str) else [x for x in t if isinstance(x, str)]


def items_in(data):
    """Top-level items, unwrapping lists and @graph."""
    out = []
    for d in (data if isinstance(data, list) else [data]):
        if isinstance(d, dict) and "@graph" in d and isinstance(d["@graph"], list):
            out += [g for g in d["@graph"] if isinstance(g, dict)]
        elif isinstance(d, dict):
            out.append(d)
    return out


def blank(v):
    return v is None or (isinstance(v, str) and not v.strip()) or v == [] or v == {}


def check_local(item):
    fails, missing_rec, notes = [], [], []
    if blank(item.get("name")):
        fails.append("name is missing (required)")
    addr = item.get("address")
    if blank(addr):
        fails.append("address is missing (required)")
    elif isinstance(addr, str):
        fails.append("address is plain text; Google expects a PostalAddress object with its parts")
    elif isinstance(addr, dict):
        gone = [p for p in ADDRESS_PARTS if blank(addr.get(p))]
        if gone:
            notes.append("address parts not given (Google asks for as many as possible): " + ", ".join(gone))
    for p in LB_RECOMMENDED:
        if blank(item.get(p)):
            missing_rec.append(p)
    tel = item.get("telephone")
    if isinstance(tel, str) and tel.strip() and not tel.strip().startswith("+"):
        notes.append("telephone '%s' has no country code; Google asks for it (for Singapore: +65)" % tel.strip())
    geo = item.get("geo")
    if isinstance(geo, dict):
        for k in ("latitude", "longitude"):
            v = str(geo.get(k, ""))
            if v and len(v.split(".")[-1]) < 5:
                notes.append("geo.%s has fewer than 5 decimal places" % k)
    if not [t for t in types_of(item) if t in LOCAL and t != "LocalBusiness"]:
        notes.append("type is plain LocalBusiness; Google asks for the most specific subtype (for example HVACBusiness, Plumber)")
    return fails, missing_rec, notes


def check_org(item):
    return [], [p for p in ORG_RECOMMENDED if blank(item.get(p))], []


def check_faq(item):
    fails = []
    qs = item.get("mainEntity")
    qs = qs if isinstance(qs, list) else ([qs] if isinstance(qs, dict) else [])
    if not qs:
        fails.append("FAQPage has no mainEntity questions")
    for i, q in enumerate(qs, 1):
        if not isinstance(q, dict) or "Question" not in types_of(q):
            fails.append("question %d is not a Question" % i); continue
        if blank(q.get("name")):
            fails.append("question %d has no name (the question text)" % i)
        a = q.get("acceptedAnswer")
        if not isinstance(a, dict) or blank(a.get("text")):
            fails.append("question %d has no acceptedAnswer with text" % i)
    return fails, [], ["Google stopped showing FAQ rich results on 7 May 2026; this is a schema.org shape check only"]


def fill(item, kind):
    """Copy of the item with FILL IN placeholders for missing required properties. Never invents values."""
    fixed = json.loads(json.dumps(item))
    fixed.setdefault("@context", "https://schema.org")
    if kind == "local":
        if blank(fixed.get("name")):
            fixed["name"] = "FILL IN: business name exactly as shown on the page"
        addr = fixed.get("address")
        if not isinstance(addr, dict):
            old = addr if isinstance(addr, str) else None
            addr = {"@type": "PostalAddress"}
        for p in ADDRESS_PARTS:
            if blank(addr.get(p)):
                addr[p] = "SG" if p == "addressCountry" else "FILL IN: " + p
        if not isinstance(item.get("address"), dict) and isinstance(item.get("address"), str):
            addr["streetAddress"] = "FILL IN: split from '%s'" % item["address"]
        fixed["address"] = addr
    if kind == "faq":
        qs = fixed.get("mainEntity")
        for q in (qs if isinstance(qs, list) else [qs] if isinstance(qs, dict) else []):
            if isinstance(q, dict):
                q.setdefault("@type", "Question")
                if blank(q.get("name")):
                    q["name"] = "FILL IN: the question exactly as shown on the page"
                a = q.get("acceptedAnswer")
                if not isinstance(a, dict) or blank(a.get("text")):
                    q["acceptedAnswer"] = {"@type": "Answer", "text": "FILL IN: the answer exactly as shown on the page"}
    return fixed


def starter(url):
    return {"@context": "https://schema.org", "@type": "FILL IN: most specific LocalBusiness subtype, e.g. HVACBusiness",
            "name": "FILL IN: business name exactly as shown on the page",
            "address": {"@type": "PostalAddress", "streetAddress": "FILL IN", "addressLocality": "Singapore",
                        "postalCode": "FILL IN", "addressCountry": "SG"},
            "telephone": "FILL IN: +65 number shown on the page", "url": url}


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip()); return 2
    src, fix_out, as_json = argv[1], None, "--json" in argv
    if "--fix-out" in argv:
        fix_out = argv[argv.index("--fix-out") + 1]
    try:
        html, final = fetch(src)
    except (urllib.error.URLError, OSError, ValueError) as e:
        print("COULD NOT READ the page: %s. Nothing was checked." % e); return 2
    g = Grab(); g.feed(html)
    result = {"page": final, "blocks": [], "verdict": "PASS", "fixes": []}
    lines = ["Page: " + final, "JSON-LD blocks found: %d" % len(g.blocks)]
    if not g.blocks:
        result["verdict"] = "FAIL"
        lines.append("FAIL  No JSON-LD structured data in the HTML as served.")
        if g.microdata or g.rdfa:
            lines.append("NOTE  The page uses %s markup, which this check does not read. Use Google's Rich Results Test."
                         % ("microdata" if g.microdata else "RDFa"))
        lines.append("NOTE  Markup added by JavaScript after the page loads is not seen here; the Rich Results Test renders the page.")
        result["fixes"].append(starter(final if final.startswith("http") else "FILL IN: page URL"))
    for n, raw in enumerate(g.blocks, 1):
        rec = {"block": n, "valid_json": True, "items": []}
        try:
            data = json.loads(raw)
        except ValueError as e:
            rec["valid_json"] = False
            result["verdict"] = "FAIL"
            snippet = raw.strip().splitlines()[max(0, e.lineno - 2):e.lineno] if hasattr(e, "lineno") else []
            lines.append("FAIL  Block %d is not valid JSON: %s" % (n, e))
            for s in snippet:
                lines.append("        near: " + s.strip()[:100])
            repaired = re.sub(r",\s*([}\]])", r"\1", raw.replace("“", '"').replace("”", '"'))
            try:
                data = json.loads(repaired)
                lines.append("        Repaired by removing a stray comma or curly quotes; the repaired block is checked below and")
                lines.append("        goes into the fix whatever the result.")
                rec["repaired"] = True
                result["fixes"].append(data)
            except ValueError:
                lines.append("        Could not repair it safely. Common causes: a comma before } or ], curly quotes, a missing comma.")
                result["blocks"].append(rec); continue
        for item in items_in(data):
            ts = types_of(item)
            if any(t in LOCAL for t in ts):
                kind, (f, r, notes) = "local", check_local(item)
            elif any(t in ORG or t == "Organization" for t in ts):
                kind, (f, r, notes) = "org", check_org(item)
            elif "FAQPage" in ts:
                kind, (f, r, notes) = "faq", check_faq(item)
            else:
                kind, f, r, notes = "other", [], [], ["type %s is not covered by this check; use the Rich Results Test" % "/".join(ts or ["(none)"])]
            verdict = ("WARN" if kind == "faq" else "FAIL") if f else "PASS"
            if f:
                if kind != "faq":  # Google has no FAQ requirements since May 2026, so a broken FAQ shape only warns
                    result["verdict"] = "FAIL"
                if rec.get("repaired") and result["fixes"] and result["fixes"][-1] is data:
                    result["fixes"].pop()
                result["fixes"].append(fill(item, kind))
            rec["items"].append({"type": ts, "kind": kind, "verdict": verdict, "fails": f,
                                 "missing_recommended": r, "notes": notes})
            lines.append("%s  Block %d: %s" % (verdict, n, "/".join(ts) or "(no @type)"))
            for x in f: lines.append("        required: " + x)
            if r: lines.append("        recommended, not given: " + ", ".join(r))
            for x in notes: lines.append("        note: " + x)
        result["blocks"].append(rec)
    lines.append("")
    lines.append("RESULT: %s (this check, not Google's verdict; confirm with https://search.google.com/test/rich-results)" % result["verdict"])
    if fix_out and result["fixes"]:
        fx = result["fixes"][0] if len(result["fixes"]) == 1 else result["fixes"]
        with open(fix_out, "w", encoding="utf-8") as fh:
            fh.write('<script type="application/ld+json">\n' + json.dumps(fx, indent=2, ensure_ascii=False) + "\n</script>\n")
        lines.append("Corrected block written to %s (replace every FILL IN with facts from the page)." % fix_out)
    print(json.dumps(result, indent=2, ensure_ascii=False) if as_json else "\n".join(lines))
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
