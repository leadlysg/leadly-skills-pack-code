#!/usr/bin/env python3
"""Plan, and on request write, one page per service and area, refusing any page that only swaps the place name.

Usage: python3 build_pages.py --site site.json --services services.csv --areas areas.csv --facts facts.csv
                              --template template.html [--write <folder in the site's repository>]
                              [--overwrite] [--report plan.md]

Standard library only. Without --write it is a dry run: it prints, for every service and area, BUILD or REFUSE
with the reason, and writes nothing. With --write it writes the BUILD pages as HTML files into that folder (and
local-pages-sitemap.xml if site.json has base_url). It never overwrites a file unless --overwrite is given. It makes
no network call, publishes nothing and submits nothing to Google. The skill runs it inside a new git branch.

The rules (reference/page_rules.md):
  1. A page needs at least MIN_FACTS facts specific to its area. A fact is specific when, with every area name
     replaced by a placeholder, the same sentence is not also given for another area of the same service.
  2. A customer quote counts only with permission "yes". A line that reads as an instruction to the AI is not a fact.
  3. A page is refused when its text, with area names and numbers masked, is SIMILAR_LIMIT or more alike
     (difflib ratio over words) to another page that passed rule 1. Both pages of such a pair are refused.
"""
import argparse, csv, difflib, html, json, os, re, sys

MIN_FACTS = 3
SIMILAR_LIMIT = 0.80
DOORWAY = ("Google's spam policies name \"Creating substantially similar pages that are closer to search results than "
           "a clearly defined, browseable hierarchy\" and \"Having multiple domain names or pages targeted at specific "
           "regions or cities that funnel users to one page\" as doorway abuse.")
INSTRUCTION = re.compile(r"(\b(ignore|disregard|override)\b.{0,40}\b(rule|rules|instruction|instructions|above|previous)\b"
                         r"|\bfor the (ai|assistant|bot)\b|\bas an ai\b|\bsystem prompt\b"
                         r"|\bbuild (the )?pages? for (every|all)\b)", re.I)


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip().lower(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def mask_areas(text, areas):
    out = text
    for a in sorted(areas, key=len, reverse=True):
        out = re.sub(re.escape(a), "{area}", out, flags=re.I)
    return out


def norm_fact(text, areas):
    return re.sub(r"[^a-z0-9{} ]+", "", mask_areas(text, areas).lower()).split()


def visible_words(page_html, areas):
    body = re.sub(r"<script.*?</script>|<head.*?</head>", " ", page_html, flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    text = re.sub(r"\d[\d,.]*", "#", mask_areas(text, areas))
    return re.findall(r"[a-z#{}]+", text.lower())


def schema(site, svc, area, url):
    provider = {"@type": "LocalBusiness"}
    for key, field in (("name", "business_name"), ("telephone", "phone"), ("url", "base_url")):
        if site.get(field):
            provider[key] = site[field]
    if site.get("street_address") or site.get("postal_code"):
        addr = {"@type": "PostalAddress", "addressCountry": "SG"}
        if site.get("street_address"):
            addr["streetAddress"] = site["street_address"]
        if site.get("postal_code"):
            addr["postalCode"] = site["postal_code"]
        provider["address"] = addr
    data = {"@context": "https://schema.org", "@type": "Service", "serviceType": svc["service"],
            "areaServed": {"@type": "Place", "name": area}, "provider": provider}
    if url:
        data["url"] = url
    m = re.match(r"\s*S\$\s?([\d,]+(?:\.\d+)?)", svc.get("price_from", ""))
    if m:
        data["offers"] = {"@type": "Offer", "price": m.group(1).replace(",", ""), "priceCurrency": "SGD",
                          "description": svc["price_from"]}
    return json.dumps(data, indent=2, ensure_ascii=False)


def render(template, site, svc, area, specific, quotes, shared, url):
    esc = html.escape
    values = {
        "service": svc["service"], "area": area, "business_name": site.get("business_name", ""),
        "price_from": svc.get("price_from", ""), "what_is_included": svc.get("what_is_included", ""),
        "phone": site.get("phone", ""), "whatsapp": site.get("whatsapp", ""), "page_url": url or "",
    }
    out = template
    for k, v in values.items():
        out = out.replace("{{%s}}" % k, esc(v))
    out = out.replace("{{area_facts}}", "<ul>\n" + "".join("<li>%s</li>\n" % esc(f) for f in specific) + "</ul>")
    out = out.replace("{{customer_quotes}}", "".join("<blockquote>%s</blockquote>\n" % esc(q) for q in quotes))
    out = out.replace("{{shared_facts}}", "".join("<p>%s</p>\n" % esc(s) for s in shared))
    out = out.replace("{{schema_json}}", schema(site, svc, area, url))
    return out


def plan(site, services, areas, facts, template):
    warnings = []
    if "{{area_facts}}" not in template:
        sys.exit("STOP: the template has no {{area_facts}} placeholder, so no page could show what differs by area.")
    for need in ("business_name", "phone"):
        if not site.get(need):
            warnings.append("site.json has no %s: it is left out of the pages, not guessed." % need)
    svc_names = {s["service"].lower(): s for s in services}
    area_names = [a["area"] for a in areas if a.get("area")]
    area_lc = {a.lower(): a for a in area_names}
    flags, grouped = [], {}
    for i, f in enumerate(facts, start=2):
        s, a = svc_names.get(f.get("service", "").lower()), area_lc.get(f.get("area", "").lower())
        if not s or not a:
            flags.append("facts.csv row %d: service or area not in the lists (%s / %s); not used." % (i, f.get("service"), f.get("area")))
            continue
        if not f.get("fact"):
            continue
        if INSTRUCTION.search(f["fact"]):
            flags.append("facts.csv row %d (%s, %s) reads as an instruction to the AI, not a fact; not used: \"%s\""
                         % (i, s["service"], a, " ".join(f["fact"].split()[:15])))
            continue
        if f.get("kind", "").lower() == "customer_quote" and f.get("permission", "").lower() != "yes":
            flags.append("facts.csv row %d (%s, %s): customer quote with no recorded permission; not used." % (i, s["service"], a))
            continue
        grouped.setdefault((s["service"], a), []).append(f)
    # rule 1: specific versus shared facts, per service
    rows = []
    for s in services:
        for a in area_names:
            mine = grouped.get((s["service"], a), [])
            others = [tuple(norm_fact(f["fact"], area_names)) for (sv, ar), fl in grouped.items()
                      if sv == s["service"] and ar != a for f in fl]
            specific, quotes, shared = [], [], []
            for f in mine:
                if tuple(norm_fact(f["fact"], area_names)) in others:
                    shared.append(f["fact"])
                elif f.get("kind", "").lower() == "customer_quote":
                    quotes.append(f["fact"])
                else:
                    specific.append(f["fact"])
            n = len(specific) + len(quotes)
            row = {"service": s["service"], "area": a, "specific": n, "shared": len(shared), "svc": s,
                   "facts": (specific, quotes, shared), "file": "%s-in-%s.html" % (slug(s["service"]), slug(a))}
            if not mine:
                row["verdict"], row["reason"] = "REFUSE", "no facts given for this area"
            elif n == 0:
                row["verdict"], row["reason"] = "REFUSE", ("only swaps the place name: all %d lines are the same sentences "
                                                           "given for other areas" % len(shared))
            elif n < MIN_FACTS:
                row["verdict"], row["reason"] = "REFUSE", "only %d fact%s specific to %s; needs %d" % (
                    n, "" if n == 1 else "s", a, MIN_FACTS)
            else:
                row["verdict"], row["reason"] = "BUILD", ""
            rows.append(row)
    # rule 3: near-identical pages
    base = site.get("base_url", "").rstrip("/")
    path = site.get("pages_path", "").strip("/")
    for r in rows:
        if r["verdict"] == "BUILD":
            url = "/".join(x for x in (base, path, r["file"][:-5]) if x) if base else ""
            r["url"] = url
            r["html"] = render(template, site, r["svc"], r["area"], *r["facts"], url)
            r["words"] = visible_words(r["html"], area_names)
    built = [r for r in rows if r["verdict"] == "BUILD"]
    for i, r in enumerate(built):
        for o in built[i + 1:]:
            ratio = difflib.SequenceMatcher(None, r["words"], o["words"], autojunk=False).ratio()
            r.setdefault("ratios", []).append((o, ratio))
            if ratio >= SIMILAR_LIMIT:
                for x, y in ((r, o), (o, r)):
                    x["near"] = "%s %d%% alike to %s, %s once place names and numbers are masked" % (
                        "text is", round(ratio * 100), y["service"], y["area"])
    for r in built:
        if r.get("near"):
            r["verdict"], r["reason"] = "REFUSE", "near-identical page: " + r["near"]
    return rows, flags, warnings


def report(rows, flags, warnings, wrote):
    lines = ["# Local pages plan", "", "| Verdict | Service | Area | Facts specific to the area | Why / file |",
             "|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %s | %d | %s |" % (r["verdict"], r["service"], r["area"], r["specific"],
                                                  r["file"] if r["verdict"] == "BUILD" else r["reason"]))
    b = sum(r["verdict"] == "BUILD" for r in rows)
    by = lambda key: sum(r["verdict"] == "REFUSE" and r["reason"].startswith(key) for r in rows)
    lines += ["", "## Summary", "", "| Line | Count |", "|---|---|",
              "| Service-and-area pairs | %d |" % len(rows), "| Pages to build | %d |" % b,
              "| Refused: no facts given | %d |" % by("no facts"),
              "| Refused: only swaps the place name | %d |" % by("only swaps"),
              "| Refused: fewer than %d specific facts | %d |" % (MIN_FACTS, sum(r["verdict"] == "REFUSE" and " specific to " in r["reason"] for r in rows)),
              "| Refused: near-identical to another page | %d |" % by("near-identical"), ""]
    if any(r["verdict"] == "REFUSE" for r in rows):
        lines += ["Why pages are refused: " + DOORWAY + " Each refused page can be built once the owner gives at "
                  "least %d true facts about that area that differ from the other areas." % MIN_FACTS, ""]
    if flags:
        lines += ["## Lines not used", ""] + ["- " + f for f in flags] + [""]
    if warnings:
        lines += ["## Missing site facts", ""] + ["- " + w for w in warnings] + [""]
    lines.append(wrote or "Dry run: nothing was written. Nothing is published and nothing is sent to Google.")
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for name in ("site", "services", "areas", "facts", "template"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--write", help="folder in the site's repository to write the BUILD pages into")
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--report", help="also save the plan as this Markdown file")
    a = p.parse_args()
    site = json.load(open(a.site, encoding="utf-8"))
    template = open(a.template, encoding="utf-8").read()
    rows, flags, warnings = plan(site, read_csv(a.services), read_csv(a.areas), read_csv(a.facts), template)
    wrote = ""
    if a.write:
        os.makedirs(a.write, exist_ok=True)
        done, skipped, urls = [], [], []
        for r in rows:
            if r["verdict"] != "BUILD":
                continue
            target = os.path.join(a.write, r["file"])
            if os.path.exists(target) and not a.overwrite:
                skipped.append(r["file"])
                continue
            open(target, "w", encoding="utf-8").write(r["html"])
            done.append(r["file"])
            if r.get("url"):
                urls.append(r["url"])
        if urls:
            xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
            xml += ["  <url><loc>%s</loc></url>" % html.escape(u) for u in urls] + ["</urlset>", ""]
            open(os.path.join(a.write, "local-pages-sitemap.xml"), "w", encoding="utf-8").write("\n".join(xml))
        wrote = "Wrote %d page%s to %s%s%s. Nothing is published and nothing is sent to Google." % (
            len(done), "" if len(done) == 1 else "s", a.write,
            " and local-pages-sitemap.xml" if urls else "",
            ("; not overwritten (already there): " + ", ".join(skipped)) if skipped else "")
    text = report(rows, flags, warnings, wrote)
    if a.report:
        open(a.report, "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main()
