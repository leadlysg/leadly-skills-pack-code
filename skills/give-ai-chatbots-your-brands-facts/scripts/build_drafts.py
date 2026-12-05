#!/usr/bin/env python3
"""Read a small business website and draft llms.txt and FAQPage JSON-LD from the facts on it. Standard library only.

Usage: python3 build_drafts.py <site-url> [--max-pages 8] [--out-dir drafts]

Reads the start page and up to --max-pages pages on the same site (about, services, prices, contact and FAQ pages
first). Skips text hidden from visitors. Writes three files to --out-dir:
  facts.md          every fact found, with the page it came from, and the gaps
  llms.txt          a draft in the llmstxt.org format, built only from those facts
  faq-jsonld.html   one FAQPage block per page that shows questions and answers, copied word for word
Nothing is invented: a fact that is not on the site is listed as a gap and left out of the drafts.
Exit code: 0 = drafts written, 2 = the start page could not be read.
"""
import json, os, re, sys, urllib.request, urllib.error, urllib.parse
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
QTAGS = {"h2", "h3", "h4", "h5", "dt", "summary", "strong", "b"}
PRIORITY = ["about", "service", "price", "pricing", "rate", "faq", "question", "contact", "area", "location", "hour"]


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = self.desc = self.site_name = ""
        self.h1, self.blocks, self.links, self.jsonld, self.mailto, self.tel = [], [], [], [], [], []
        self._stack, self._hidden_depth, self._cur, self._tag, self._in_title, self._skip, self._ld = [], 0, [], None, False, False, False

    def _is_hidden(self, a):
        st = (a.get("style") or "").replace(" ", "").lower()
        return "hidden" in a or a.get("aria-hidden") == "true" or "display:none" in st or "visibility:hidden" in st

    def _flush(self):
        t = re.sub(r"\s+", " ", "".join(self._cur)).strip()
        if t and self._tag:
            self.blocks.append((self._tag, t))
        self._cur = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "template"):
            self._skip = True
            self._ld = tag == "script" and (a.get("type") or "").lower() == "application/ld+json"
            if self._ld: self.jsonld.append("")
            return
        if tag == "meta":
            if (a.get("name") or "").lower() == "description": self.desc = a.get("content", "").strip()
            if a.get("property") == "og:site_name": self.site_name = a.get("content", "").strip()
        if tag == "title": self._in_title = True
        if tag == "a" and a.get("href"):
            h = a["href"]
            if h.startswith("mailto:"): self.mailto.append(h[7:].split("?")[0])
            elif h.startswith("tel:"): self.tel.append(h[4:])
            else: self.links.append(h)
        if tag in VOID:
            return
        hidden = self._is_hidden(a)
        self._stack.append((tag, hidden))
        if hidden: self._hidden_depth += 1
        if tag in ("p", "li", "h1", "h2", "h3", "h4", "h5", "dt", "dd", "summary", "td", "address") and not self._hidden_depth:
            self._flush(); self._tag = tag

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template"):
            self._skip = self._ld = False; return
        if tag == "title": self._in_title = False
        if tag in VOID: return
        while self._stack:
            t, hidden = self._stack.pop()
            if hidden: self._hidden_depth -= 1
            if t == tag: break
        if tag == self._tag:
            self._flush(); self._tag = None

    def handle_data(self, d):
        if self._ld: self.jsonld[-1] += d; return
        if self._skip or self._hidden_depth: return
        if self._in_title: self.title += d
        if self._tag:
            self._cur.append(d)
            if self._tag == "h1": pass

    def close(self):
        super().close(); self._flush()
        self.h1 = [t for g, t in self.blocks if g == "h1"]


def fetch(url):
    if os.path.exists(url):
        return open(url, encoding="utf-8", errors="replace").read(), url
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (llms.txt draft)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        if "html" not in (r.headers.get("Content-Type") or "html"):
            raise ValueError("not an HTML page")
        return r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace"), r.geturl()


def norm_phone(raw):
    d = re.sub(r"\D", "", raw)
    if len(d) == 10 and d.startswith("65"): d = d[2:]
    return "+65 %s %s" % (d[:4], d[4:]) if len(d) == 8 and d[0] in "3689" else None


def same_site(a, b):
    return urllib.parse.urlsplit(a).netloc == urllib.parse.urlsplit(b).netloc


def crawl(start, max_pages):
    pages, queue, seen, errors = [], [start], {start.split("#")[0]}, []
    while queue and len(pages) < max_pages:
        url = queue.pop(0)
        try:
            html, final = fetch(url)
        except (urllib.error.URLError, OSError, ValueError) as e:
            errors.append((url, str(e)))
            if not pages: return pages, errors
            continue
        p = Page(); p.feed(html); p.close(); p.url = final
        pages.append(p)
        found = []
        for h in p.links:
            u = urllib.parse.urljoin(final, h).split("#")[0]
            if u.startswith("http") and same_site(u, start) and u not in seen and not re.search(r"\.(pdf|jpg|png|zip|docx?)$", u, re.I):
                seen.add(u); found.append(u)
        found.sort(key=lambda u: min([i for i, w in enumerate(PRIORITY) if w in u.lower()] or [99]))
        queue += found
    return pages, errors


def facts_from(pages):
    f = {"name": [], "summary": [], "phones": {}, "emails": {}, "addresses": {}, "hours": {}, "prices": {}, "areas": {}, "faqs": {}}
    for p in pages:
        for raw in p.jsonld:
            try:
                d = json.loads(raw)
            except ValueError:
                continue
            for it in (d if isinstance(d, list) else [d]):
                if isinstance(it, dict) and it.get("name") and it.get("@type") != "FAQPage":
                    f["name"].append((str(it["name"]), p.url, "structured data"))
        if p.site_name: f["name"].append((p.site_name, p.url, "site name tag"))
        if p is pages[0]:
            if p.desc: f["summary"].append((p.desc, p.url, "meta description"))
            first = next((t for g, t in p.blocks if g == "p" and len(t) > 40), None)
            if first: f["summary"].append((first, p.url, "first paragraph"))
            if p.h1: f["name"].append((p.h1[0], p.url, "main heading"))
            if p.title: f["name"].append((re.split(r"\s[|\-–]\s", p.title.strip())[0], p.url, "page title"))
        text_blocks = [t for g, t in p.blocks]
        for t in p.tel + text_blocks:
            for m in re.finditer(r"(?<![\d#-])(?:\+?65[\s-]?)?[3689]\d{3}[\s-]?\d{4}(?![\d-])", t):
                n = norm_phone(m.group(0))
                if n: f["phones"].setdefault(n, p.url)
        for t in p.mailto + text_blocks:
            for m in re.finditer(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", t):
                f["emails"].setdefault(m.group(0).lower(), p.url)
        for g, t in p.blocks:
            if re.search(r"(?:Singapore|S|SG)\s*\(?\d{6}\)?", t): f["addresses"].setdefault(t, p.url)
            if re.search(r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\b.*\d\s*(am|pm|:\d\d)", t, re.I): f["hours"].setdefault(t, p.url)
            if re.search(r"S\$\s?\d", t) and g != "dd" and not t.endswith("?"): f["prices"].setdefault(t, p.url)
            if re.search(r"\b(we (serve|cover|come to)|serving|islandwide|island-wide|all of singapore)\b", t, re.I): f["areas"].setdefault(t, p.url)
        for i, (g, t) in enumerate(p.blocks):
            if g in QTAGS and t.endswith("?") and i + 1 < len(p.blocks) and p.blocks[i + 1][0] in ("p", "dd", "li"):
                f["faqs"].setdefault(p.url, []).append((t, p.blocks[i + 1][1]))
    return f


def pick_name(f):
    order = ["structured data", "site name tag", "main heading", "page title"]
    for kind in order:
        for n, u, k in f["name"]:
            if k == kind and n.strip():
                return re.sub(r"\s+(pte\.?\s*ltd\.?|llp)$", "", n.strip(), flags=re.I), u, k
    return None, None, None


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__.strip()); return 2
    start = a[0]
    max_pages = int(a[a.index("--max-pages") + 1]) if "--max-pages" in a else 8
    out = a[a.index("--out-dir") + 1] if "--out-dir" in a else "drafts"
    pages, errors = crawl(start, max_pages)
    if not pages:
        print("COULD NOT READ the start page (%s). Nothing was drafted." % (errors[0][1] if errors else "unknown"))
        return 2
    f = facts_from(pages)
    os.makedirs(out, exist_ok=True)
    name, name_src, name_kind = pick_name(f)
    summary = f["summary"][0] if f["summary"] else None
    gaps = []
    for key, label in [("phones", "phone number"), ("emails", "email address"), ("addresses", "address with a postal code"),
                       ("hours", "opening hours"), ("prices", "prices in S$"), ("areas", "the areas served")]:
        if not f[key]: gaps.append(label)
    if not name: gaps.insert(0, "business name")
    if not summary: gaps.append("a one-line summary (no meta description or opening paragraph)")
    if not f["faqs"]: gaps.append("questions and answers shown on the site (so no FAQ block can be drafted)")

    # facts.md
    L = ["# Facts found on %s" % start, "", "Pages read: %d. Each fact is quoted as the site shows it, with its page." % len(pages), ""]
    L += ["- Name: %s (%s, %s)" % (name, name_kind, name_src) if name else "- Name: GAP"]
    if summary: L.append("- Summary: \"%s\" (%s, %s)" % summary)
    for key, label in [("phones", "Phone"), ("emails", "Email"), ("addresses", "Address"), ("hours", "Hours"), ("prices", "Price"), ("areas", "Areas served")]:
        for v, u in f[key].items(): L.append("- %s: %s (%s)" % (label, v, u))
    for u, qa in f["faqs"].items():
        for q, ans in qa: L.append("- Q&A on %s: \"%s\" -> \"%s\"" % (u, q, ans))
    L += ["", "## Gaps (not on the site, so left out of the drafts)", ""] + ["- " + g for g in gaps or ["none"]]
    if errors:
        L += ["", "## Pages that could not be read", ""] + ["- %s: %s" % e for e in errors]
    L += ["", "## Pages read", ""] + ["- %s" % p.url for p in pages]
    open(os.path.join(out, "facts.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

    # llms.txt (llmstxt.org v2.1: H1 name, blockquote summary, optional details, H2 file lists)
    T = ["# %s" % (name or "FILL IN: business name"), ""]
    if summary: T += ["> %s" % summary[0], ""]
    det = []
    if f["phones"]: det.append("- Phone: " + ", ".join(f["phones"]))
    if f["emails"]: det.append("- Email: " + ", ".join(f["emails"]))
    for v in list(f["addresses"])[:1]: det.append("- Address: " + v)
    for v in list(f["hours"])[:2]: det.append("- Hours: " + v)
    for v in list(f["areas"])[:1]: det.append("- Areas served: " + v)
    if det: T += det + [""]
    qa_text = {ans for qa in f["faqs"].values() for _, ans in qa}
    prices = [v for v in f["prices"] if v not in qa_text][:8]
    if prices: T += ["### Prices", ""] + ["- " + v for v in prices] + [""]
    T += ["## Pages", ""]
    for p in pages:
        label = (re.split(r"\s[|\-–]\s", p.title.strip())[0] if p.title.strip() else p.url)
        note = p.desc or next((t for g, t in p.blocks if g == "p" and len(t) > 30), "")
        T.append("- [%s](%s)%s" % (label, p.url, (": " + note) if note else ""))
    open(os.path.join(out, "llms.txt"), "w", encoding="utf-8").write("\n".join(T) + "\n")

    # FAQ JSON-LD, one block per page that shows Q&As, copied word for word
    blocks = []
    for u, qa in f["faqs"].items():
        data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in qa]}
        blocks.append("<!-- Paste on %s only: the questions must stay visible on that page. -->\n"
                      "<script type=\"application/ld+json\">\n%s\n</script>" % (u, json.dumps(data, indent=2, ensure_ascii=False)))
    open(os.path.join(out, "faq-jsonld.html"), "w", encoding="utf-8").write(
        "\n\n".join(blocks) + "\n" if blocks else "<!-- No questions and answers are shown on the site, so no FAQ block was drafted. -->\n")

    print("Read %d page(s). Name: %s. Q&As found: %d. Gaps: %s." % (
        len(pages), name or "GAP", sum(len(v) for v in f["faqs"].values()), ", ".join(gaps) or "none"))
    print("Wrote %s/facts.md, %s/llms.txt, %s/faq-jsonld.html" % (out, out, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
