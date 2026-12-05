#!/usr/bin/env python3
"""Make one tagged link (GA4 UTM format) and one QR code PNG per channel.

Usage: python3 make_links.py --url https://example.com/page --campaign "Year End Promo" \
           --channels "Facebook ads, Instagram post, Flyer, Newsletter" [--out links]

A channel the script does not know needs its medium given: "Carousell listing=referral".
Writes <out>/links.csv and <out>/qr/<channel>.png. Needs the qrcode package for the PNGs
(pip install "qrcode[pil]"); without it, the links are still written and the script says so.
No network calls.
"""
import argparse
import csv
import os
import re
import sys
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Channel words -> (utm_source, utm_medium). Mediums chosen so GA4's default channel groups sort them:
# paid-social matches the paid regex ^(.*cp.*|ppc|retargeting|paid.*)$; social, email and sms are listed values.
# Print channels (qr-code) fall into Unassigned in GA4's default groups; they still show by source and medium.
KNOWN = [
    (r"\b(facebook|fb)\b.*\b(ad|ads|boost|boosted|sponsored)\b", ("facebook", "paid-social")),
    (r"\b(instagram|ig)\b.*\b(ad|ads|boost|boosted|sponsored)\b", ("instagram", "paid-social")),
    (r"\btiktok\b.*\b(ad|ads|spark)\b", ("tiktok", "paid-social")),
    (r"\blinkedin\b.*\b(ad|ads|sponsored)\b", ("linkedin", "paid-social")),
    (r"\byoutube\b.*\b(ad|ads)\b", ("youtube", "paid-video")),
    (r"\bgoogle\b.*\b(ad|ads|search)\b", ("google", "cpc")),
    (r"\b(facebook|fb)\b", ("facebook", "social")),
    (r"\b(instagram|ig)\b", ("instagram", "social")),
    (r"\btiktok\b", ("tiktok", "social")),
    (r"\blinkedin\b", ("linkedin", "social")),
    (r"\byoutube\b", ("youtube", "social")),
    (r"\bwhatsapp\b", ("whatsapp", "social")),
    (r"\btelegram\b", ("telegram", "social")),
    (r"\b(newsletter|email|e-mail|edm|mailchimp)\b", ("newsletter", "email")),
    (r"\bsms\b", ("sms", "sms")),
    (r"\b(flyer|flyers|leaflet|letterbox)\b", ("flyer", "qr-code")),
    (r"\b(poster|banner|bunting|standee)\b", ("poster", "qr-code")),
    (r"\b(namecard|name card|business card)\b", ("namecard", "qr-code")),
    (r"\b(brochure)\b", ("brochure", "qr-code")),
    (r"\b(car decal|van|lorry)\b", ("vehicle", "qr-code")),
]
UTM_KEYS = ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_id", "utm_term",
            "utm_source_platform", "utm_creative_format", "utm_marketing_tactic")
CLICK_IDS = ("gclid", "fbclid", "msclkid", "ttclid", "gbraid", "wbraid", "dclid")  # one person's click; never reuse


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return re.sub(r"-{2,}", "-", s)


def classify(raw):
    name, _, override = raw.partition("=")
    name = name.strip()
    low = re.sub(r"[^a-z0-9 ]+", " ", name.lower())
    if override.strip():
        first = slug(name).split("-")[0] or "other"
        return name, first, slug(override), None
    for pat, (src, med) in KNOWN:
        m = re.search(pat, low)
        if m:
            return name, src, med, None
    return name, None, None, f'"{name}" is not a channel I know. Give its medium, for example "{name}=referral".'


def tag(url, source, medium, campaign, content):
    parts = urlsplit(url)
    kept = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in UTM_KEYS + CLICK_IDS]
    q = kept + [("utm_source", source), ("utm_medium", medium), ("utm_campaign", campaign), ("utm_content", content)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path or "/", urlencode(q), parts.fragment))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--url", required=True)
    p.add_argument("--campaign", required=True)
    p.add_argument("--channels", required=True, help="comma-separated; 'name=medium' for one the script does not know")
    p.add_argument("--out", default="links")
    a = p.parse_args()

    url = a.url.strip()
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
        print(f"NOTE  no http(s) at the start; using {url}")
    parts = urlsplit(url)
    if "." not in parts.netloc or " " in url:
        sys.exit(f"STOP  '{a.url}' does not look like a web address. Give the full landing page link.")
    if any(k.lower() in UTM_KEYS for k, _ in parse_qsl(parts.query)):
        print("NOTE  the link already had utm_ tags; they were replaced, other parts of the link were kept")
    if any(k.lower() in CLICK_IDS for k, _ in parse_qsl(parts.query)):
        print("NOTE  the link had a click ID (gclid, fbclid ...) from someone's earlier click; it was removed")

    campaign = slug(a.campaign)
    if not campaign:
        sys.exit("STOP  the campaign name is empty after tidying. Give a name such as 'year-end-promo'.")

    rows, problems, seen = [], [], set()
    for raw in [c for c in a.channels.split(",") if c.strip()]:
        name, source, medium, problem = classify(raw)
        if problem:
            problems.append(problem)
            continue
        content = slug(name)
        if content in seen:
            print(f"NOTE  '{name}' is listed twice; made once")
            continue
        seen.add(content)
        rows.append({"channel": name, "utm_source": source, "utm_medium": medium, "utm_campaign": campaign,
                     "utm_content": content, "link": tag(url, source, medium, campaign, content),
                     "qr_file": f"qr/{content}.png"})

    os.makedirs(os.path.join(a.out, "qr"), exist_ok=True)
    try:
        import qrcode
        for r in rows:
            img = qrcode.make(r["link"], error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
            img.save(os.path.join(a.out, r["qr_file"]))
        qr_note = f"{len(rows)} QR codes in {a.out}/qr/"
    except ImportError:
        for r in rows:
            r["qr_file"] = ""
        qr_note = 'QR codes NOT made: install the qrcode package with  pip install "qrcode[pil]"  and run again'

    with open(os.path.join(a.out, "links.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["channel"])
        w.writeheader()
        w.writerows(rows)

    for r in rows:
        print(f"OK    {r['channel']}: {r['link']}")
    for msg in problems:
        print(f"ASK   {msg}")
    print(f"\n{len(rows)} links in {a.out}/links.csv; {qr_note}")
    sys.exit(2 if problems else 0)


if __name__ == "__main__":
    main()
