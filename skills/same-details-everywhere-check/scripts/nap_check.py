#!/usr/bin/env python3
"""Compare a business's name, address and phone number across its website and the pages the owner names.

Usage:
  python3 nap_check.py --name "Business Name" --area "Ang Mo Kio" \
      --source "Website=https://..." [--source "Label=https://..." ...] \
      [--text "Facebook page=pasted.txt" ...] [--browser] [--places] [--json]

--source  a page to fetch (URL or local HTML file). The first --source is taken as the owner's own website.
--text    text the owner copied from a page that could not be fetched (a Google or Facebook listing), saved to a file.
--browser render pages with Playwright (pip install playwright && python3 -m playwright install chromium).
--places  also look the business up with the Google Places API (New). Only runs when GOOGLE_PLACES_API_KEY is set in
          the environment; each call is billed to the owner's Google Cloud account.
Standard library only unless --browser is used. Exit code: 0 = all match, 1 = mismatches, 2 = nothing could be read.
"""
import json, os, re, sys, urllib.request, urllib.error
from html.parser import HTMLParser

LEGAL = r"\b(pte\.?\s*ltd\.?|private limited|llp|ltd\.?|enterprise)\b"
STREET_WORDS = {"rd": "road", "st": "street", "ave": "avenue", "av": "avenue", "dr": "drive", "cres": "crescent",
                "ctr": "centre", "center": "centre", "blvd": "boulevard", "ln": "lane", "pl": "place", "cl": "close",
                "hts": "heights", "ind": "industrial", "nth": "north", "sth": "south", "jln": "jalan", "lor": "lorong",
                "bt": "bukit", "upp": "upper", "bldg": "building", "pk": "park", "sq": "square", "tg": "tanjong",
                "e": "east", "w": "west", "n": "north", "s": "south", "c'wealth": "commonwealth"}
BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "footer", "header", "address",
         "td", "dd", "dt", "article"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.jsonld, self.meta, self.h1, self.title, self.links = [], [], {}, [], "", []
        self._skip = self._ld = self._h1 = self._title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript-ignore"):
            self._skip = True
            self._ld = tag == "script" and (a.get("type") or "").lower() == "application/ld+json"
            if self._ld:
                self.jsonld.append("")
        if tag in BLOCK:
            self.text.append("\n")
        if tag == "h1":
            self._h1 = True; self.h1.append("")
        if tag == "title":
            self._title = True
        if tag == "meta" and a.get("property") in ("og:site_name", "og:title"):
            self.meta[a["property"]] = a.get("content", "")
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = self._ld = False
        if tag in BLOCK:
            self.text.append("\n")
        if tag == "h1":
            self._h1 = False
        if tag == "title":
            self._title = False

    def handle_data(self, d):
        if self._ld:
            self.jsonld[-1] += d
        elif not self._skip:
            self.text.append(d)
            if self._h1: self.h1[-1] += d
            if self._title: self.title += d


def norm_phone(raw):
    d = re.sub(r"\D", "", raw)
    if len(d) == 10 and d.startswith("65"):
        d = d[2:]
    if len(d) == 8 and d[0] in "3689":
        return "+65 %s %s" % (d[:4], d[4:])
    return None


PHONE_RE = re.compile(r"(?<![\d#-])(?:\+?65[\s-]?)?[3689]\d{3}[\s-]?\d{4}(?![\d-])")
POSTAL_RE = re.compile(r"(?:Singapore|S|SG)\s*\(?\s*(\d{6})\s*\)?", re.I)


def phones(text, links):
    found = [norm_phone(m.group(0)) for m in PHONE_RE.finditer(text)]
    for h in links:
        m = re.match(r"(?:tel:|https?://wa\.me/|https?://api\.whatsapp\.com/send\?phone=)([+\d\s-]+)", h)
        if m:
            found.append(norm_phone(m.group(1)))
    return sorted(set(p for p in found if p))


def norm_street(s):
    s = re.sub(r"[^\w\s']", " ", s.lower())
    return " ".join(STREET_WORDS.get(w, w) for w in s.split())


def parse_address(seg, postal):
    seg = re.sub(r"^\s*(address|addr|location|our office|find us)\s*[:\-]\s*", "", seg, flags=re.I)
    seg = POSTAL_RE.sub("", seg)
    unit = None
    m = re.search(r"(?:#|\bunit\s*#?\s*)(\d{1,2})\s*-\s*(\d{1,4}[A-Z]?)", seg, re.I)
    if m:
        unit = "#%02d-%s" % (int(m.group(1)), m.group(2).upper())
        seg = seg[:m.start()] + " " + seg[m.end():]
    m = re.match(r"\s*(?:blk|block)?\.?\s*(\d+[A-Za-z]?)\b\s*(.*)", seg, re.I)
    number, street = (m.group(1).upper(), m.group(2)) if m else (None, seg)
    street = re.split(r",|\bsingapore\b", street, flags=re.I)[0]
    return {"postal code": postal, "unit": unit, "block or number": number,
            "street": norm_street(street) or None, "as shown": None}


def addresses(text):
    out = []
    for line in text.splitlines():
        for m in POSTAL_RE.finditer(line):
            seg = line[:m.end()].strip()
            a = parse_address(seg, m.group(1)); a["as shown"] = re.sub(r"\s+", " ", seg)
            out.append(a)
    return out


def core_name(n):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s&]", " ", re.sub(LEGAL, " ", n.lower()))).strip()


def from_jsonld(blocks):
    names, tels, addrs = [], [], []
    for raw in blocks:
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for it in items:
            if not isinstance(it, dict):
                continue
            if it.get("name"): names.append(str(it["name"]))
            if it.get("telephone"): tels.append(str(it["telephone"]))
            ad = it.get("address")
            if isinstance(ad, dict):
                line = " ".join(str(ad.get(k, "")) for k in ("streetAddress", "addressLocality")) + " Singapore " + str(ad.get("postalCode", ""))
                addrs += addresses(line)
            elif isinstance(ad, str):
                addrs += addresses(ad)
    return names, tels, addrs


def fetch(src, browser=False):
    if os.path.exists(src):
        return open(src, encoding="utf-8", errors="replace").read()
    if browser:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            sys.exit("--browser needs Playwright: pip install playwright && python3 -m playwright install chromium")
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(); pg.goto(src, wait_until="networkidle", timeout=30000)
            html = pg.content(); b.close(); return html
    req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0 (details check)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace")


def read_source(label, src, is_text, browser):
    rec = {"source": label, "where": src, "read": True, "names": [], "phones": [], "addresses": [], "name_on_page": False}
    try:
        raw = open(src, encoding="utf-8", errors="replace").read() if is_text else fetch(src, browser)
    except (urllib.error.URLError, OSError, ValueError) as e:
        rec.update(read=False, why=str(e)); return rec
    if is_text:
        text, links, names = raw, [], [raw.strip().splitlines()[0].strip()] if raw.strip() else []
        jn, jt, ja = [], [], []
    else:
        p = Page(); p.feed(raw)
        text = re.sub(r"[ \t\xa0]+", " ", "".join(p.text))
        links = p.links
        jn, jt, ja = from_jsonld(p.jsonld)
        names = jn + [h.strip() for h in p.h1 if h.strip()] + [v for v in p.meta.values() if v]
        if len(text.strip()) < 150 and not p.jsonld:
            rec.update(read=False, why="almost no text in the page as served; it may need a browser (--browser) or block automated reading")
            return rec
    rec["text"] = text
    rec["names"] = sorted(set(n.strip() for n in names if n.strip()))
    rec["phones"] = sorted(set(phones(text, links) + [x for x in (norm_phone(t) for t in jt) if x]))
    seen, addrs = set(), []
    for a in ja + addresses(text):
        key = (a["postal code"], a["unit"], a["block or number"], a["street"])
        if key not in seen:
            seen.add(key); addrs.append(a)
    rec["addresses"] = addrs
    return rec


def places(name, area):
    key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not key:
        return {"source": "Google (Places API)", "read": False, "why": "GOOGLE_PLACES_API_KEY is not set; skipped"}
    body = json.dumps({"textQuery": "%s %s Singapore" % (name, area)}).encode()
    req = urllib.request.Request("https://places.googleapis.com/v1/places:searchText", data=body, method="POST", headers={
        "Content-Type": "application/json", "X-Goog-Api-Key": key,
        "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.internationalPhoneNumber"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            res = json.load(r).get("places", [])
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {"source": "Google (Places API)", "read": False, "why": "request failed: %s" % getattr(e, "code", e)}
    if not res:
        return {"source": "Google (Places API)", "read": False, "why": "no place found for that name and area"}
    top = res[0]
    txt = "%s\n%s\n%s" % (top.get("displayName", {}).get("text", ""), top.get("formattedAddress", ""), top.get("internationalPhoneNumber", ""))
    return {"source": "Google (Places API, first match: check it is yours)", "where": "places:searchText", "read": True,
            "names": [top.get("displayName", {}).get("text", "")], "phones": phones(txt, []),
            "addresses": addresses(txt), "text": txt, "name_on_page": True}


def compare(name, recs):
    read = [r for r in recs if r["read"]]
    site = read[0] if read and read[0] is recs[0] else None
    want = core_name(name)
    out = {"mismatches": [], "minor": [], "not_found": [], "unread": [r for r in recs if not r["read"]]}
    for r in read:
        r["name_on_page"] = want in core_name(r.get("text", ""))
        for n in r["names"]:
            c = core_name(n)
            if c == want and n.strip().lower() != name.strip().lower():
                out["minor"].append("%s shows the name as '%s' (only the legal ending or punctuation differs)" % (r["source"], n))
            elif c != want and want.split() and want.split()[0] in c.split():
                out["mismatches"].append(("name", "%s shows the name as '%s', not '%s'" % (r["source"], n, name)))
        if not r["names"] and not r["name_on_page"]:
            out["not_found"].append("%s: the name '%s' was not found" % (r["source"], name))
    # phones
    if site and site["phones"]:
        for r in read[1:]:
            extra = [p for p in r["phones"] if p not in site["phones"]]
            for p in extra:
                out["mismatches"].append(("phone", "%s shows %s, which is not on your website (website: %s)" % (r["source"], p, ", ".join(site["phones"]))))
            if not r["phones"]:
                out["not_found"].append("%s: no phone number found" % r["source"])
    else:
        if site: out["not_found"].append("%s: no phone number found" % site["source"])
        allp = {}
        for r in read:
            for p in r["phones"]: allp.setdefault(p, []).append(r["source"])
        if len(allp) > 1:
            out["mismatches"].append(("phone", "the pages show different numbers: " + "; ".join("%s (%s)" % (p, ", ".join(s)) for p, s in allp.items())))
    # addresses: compare each part across every source that shows an address
    with_addr = [r for r in read if r["addresses"]]
    for r in read:
        if not r["addresses"]:
            out["not_found"].append("%s: no address found%s" % (r["source"], " (not a mismatch: the listings cannot be checked against your website)" if r is site else ""))
    for part in ("postal code", "unit", "block or number", "street"):
        vals = {}
        for r in with_addr:
            a = r["addresses"][0]
            if a[part]: vals.setdefault(a[part], []).append(r["source"])
        if len(vals) > 1:
            out["mismatches"].append(("address", "%s differs: %s" % (part, "; ".join("'%s' (%s)" % (v, ", ".join(s)) for v, s in vals.items()))))
    for r in with_addr:
        if len(r["addresses"]) > 1:
            out["minor"].append("%s shows %d addresses; the first was compared: %s" % (r["source"], len(r["addresses"]), r["addresses"][0]["as shown"]))
    return out


def main():
    args = sys.argv[1:]
    if not args or "-h" in args or "--help" in args:
        print(__doc__.strip()); return 2
    def opt(flag):
        return [args[i + 1] for i, a in enumerate(args) if a == flag and i + 1 < len(args)]
    name, area = (opt("--name") or [""])[0], (opt("--area") or [""])[0]
    if not name:
        sys.exit("--name is required")
    recs = [read_source(*s.split("=", 1), False, "--browser" in args) for s in opt("--source")]
    recs += [read_source(*s.split("=", 1), True, False) for s in opt("--text")]
    if "--places" in args:
        recs.append(places(name, area))
    res = compare(name, recs)
    if "--json" in args:
        for r in recs: r.pop("text", None)
        print(json.dumps({"sources": recs, **res}, indent=2)); return 0 if not res["mismatches"] else 1
    print("Details check for %s (%s)\n" % (name, area or "area not given"))
    print("| Source | Name | Phone | Address |\n|---|---|---|---|")
    for r in recs:
        if not r["read"]:
            print("| %s | could not read | | %s |" % (r["source"], r["why"])); continue
        a = r["addresses"][0]["as shown"] if r["addresses"] else "not found"
        nm = "; ".join(r["names"]) or ("name found in text" if r["name_on_page"] else "not found")
        print("| %s | %s | %s | %s |" % (r["source"], nm, ", ".join(r["phones"]) or "not found", a))
    print("\nMISMATCHES (%d)" % len(res["mismatches"]))
    for kind, m in res["mismatches"]: print("- [%s] %s" % (kind, m))
    if res["minor"]:
        print("\nWORTH A LOOK (not counted as mismatches)")
        for m in res["minor"]: print("- " + m)
    if res["not_found"]:
        print("\nNOT FOUND (a blank is not a mismatch)")
        for m in res["not_found"]: print("- " + m)
    if res["unread"]:
        print("\nCOULD NOT READ (nothing is assumed about these)")
        for r in res["unread"]: print("- %s: %s" % (r["source"], r["why"]))
    if not [r for r in recs if r["read"]]:
        return 2
    return 0 if not res["mismatches"] else 1


if __name__ == "__main__":
    sys.exit(main())
