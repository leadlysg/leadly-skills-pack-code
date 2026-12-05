#!/usr/bin/env python3
"""Make a Google review link and a printable QR code for one business.

Usage (one of):
  python3 review_link.py --link "<the link from Business Profile, Get more reviews>"   [--out review]
  python3 review_link.py --place-id <PLACE_ID> [--out review]
  python3 review_link.py --name "Business" --area "Toa Payoh" --use-api [--pick N]   [--out review]
  python3 review_link.py --name "Business" --area "Toa Payoh" --from-json saved.json [--pick N]

--use-api calls Google's Places API (Text Search), which is billed to the owner's Google Cloud account. It reads
the key from the environment variable GOOGLE_PLACES_API_KEY and never prints it. Pass --use-api only after the
owner has said yes. Writes <out>/review-link.txt and <out>/review-qr.png (needs: pip install "qrcode[pil]").
Exit codes: 0 done, 2 the owner must pick one of several places, 3 nothing to work from yet.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urlsplit

REVIEW = "https://search.google.com/local/writereview?placeid={}"
TEXT_SEARCH = "https://places.googleapis.com/v1/places:searchText"
FIELDS = "places.id,places.displayName,places.formattedAddress,places.googleMapsLinks"
PLACE_ID = re.compile(r"^[A-Za-z0-9_-]{16,}$")

FINDER = """No Place ID yet. Two free ways to get the link, no key needed:
  1. If you manage the business on Google: open your Business Profile, choose "Read reviews", then
     "Get more reviews", and copy the link. Run again with --link "<that link>".
  2. Otherwise: open Google's Place ID Finder,
     https://developers.google.com/maps/documentation/places/web-service/place-id
     type the business name, pick the right pin, and copy the Place ID.
     Run again with --place-id <that ID>."""


def from_link(text):
    """Return (link, place_id or None) for a pasted link, or stop with a plain reason."""
    text = text.strip()
    if not re.match(r"^https://", text):
        sys.exit("STOP  that is not a full https:// link. Copy the whole link and try again.")
    parts = urlsplit(text)
    pid = (parse_qs(parts.query).get("placeid") or [None])[0]
    host = parts.netloc.lower()
    if "maps.app.goo.gl" in host:
        sys.exit("STOP  that is a map share link, not a review link. Use Business Profile's Get more reviews link,"
                 " or the Place ID Finder.")
    if not (host.endswith("google.com") or host == "g.page" or host.endswith(".g.page")):
        sys.exit(f"STOP  {host} is not a Google address. A review link starts with https://g.page/ or "
                 "https://search.google.com/.")
    return text, pid


def search(name, area, use_api, from_json):
    if from_json:
        data = json.load(open(from_json, encoding="utf-8"))
    else:
        key = os.environ.get("GOOGLE_PLACES_API_KEY", "")
        if not use_api or not key:
            print("NOTE  " + ("GOOGLE_PLACES_API_KEY is not set." if not key else
                              "The Places API is billed; run with --use-api only after the owner says yes."))
            print(FINDER)
            sys.exit(3)
        body = json.dumps({"textQuery": f"{name} {area} Singapore", "regionCode": "SG", "pageSize": 5}).encode()
        req = urllib.request.Request(TEXT_SEARCH, data=body, method="POST", headers={
            "Content-Type": "application/json", "X-Goog-Api-Key": key, "X-Goog-FieldMask": FIELDS})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.load(r)
        except urllib.error.HTTPError as e:
            sys.exit(f"STOP  Google refused the search (HTTP {e.code}). Check the key has the Places API (New) "
                     "switched on and billing set up. The key itself is not shown.")
        except urllib.error.URLError:
            sys.exit("STOP  could not reach Google. Check the internet connection, or use the Place ID Finder.")
    return [{"id": p.get("id", ""), "name": (p.get("displayName") or {}).get("text", ""),
             "address": p.get("formattedAddress", ""),
             "google_link": (p.get("googleMapsLinks") or {}).get("writeAReviewUri", "")}
            for p in data.get("places", [])]


def write(out, link, name, pid, note):
    os.makedirs(out, exist_ok=True)
    lines = [f"Business: {name or '(not given)'}"]
    if pid:
        lines.append(f"Place ID: {pid}")
    lines += [f"Review link: {link}", f"How it was made: {note}",
              "Test it before printing: open the link on a phone signed in to Google; the review box should open.",
              "Google: customers must be signed in to leave a review, and offering anything in return for a review",
              "is not allowed."]
    open(os.path.join(out, "review-link.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    try:
        import qrcode
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=20, border=4)
        qr.add_data(link)
        qr.make(fit=True)
        qr.make_image().save(os.path.join(out, "review-qr.png"))
        print(f"\nQR code: {out}/review-qr.png (print it at least 3 cm wide)")
    except ImportError:
        print('\nQR code NOT made: install the qrcode package with  pip install "qrcode[pil]"  and run again')


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--link")
    p.add_argument("--place-id")
    p.add_argument("--name", default="")
    p.add_argument("--area", default="")
    p.add_argument("--use-api", action="store_true")
    p.add_argument("--from-json")
    p.add_argument("--pick", type=int)
    p.add_argument("--out", default="review")
    a = p.parse_args()

    if a.link:
        link, pid = from_link(a.link)
        write(a.out, link, a.name, pid, "the owner's own link, copied from Google")
        return
    if a.place_id:
        pid = a.place_id.strip()
        if "placeid=" in pid or pid.startswith("http"):
            link, pid = from_link(pid)
        if not pid or not PLACE_ID.match(pid):
            sys.exit(f"STOP  '{a.place_id}' does not look like a Place ID (letters, numbers, - and _ only, "
                     "with no spaces). Copy it again from the Place ID Finder.")
        write(a.out, REVIEW.format(pid), a.name, pid, "built from the Place ID in the writereview form")
        return
    if not a.name:
        print(FINDER)
        sys.exit(3)

    found = search(a.name, a.area, a.use_api, a.from_json)
    if not found:
        sys.exit(f"STOP  Google found no place for '{a.name} {a.area}'. Check the spelling or use the Place ID Finder.")
    if len(found) > 1 and not a.pick:
        print(f"Google found {len(found)} places. Which one is yours? Run again with --pick N.")
        for i, f in enumerate(found, 1):
            print(f"  {i}. {f['name']} — {f['address']}")
        sys.exit(2)
    i = (a.pick or 1) - 1
    if not 0 <= i < len(found):
        sys.exit(f"STOP  --pick must be from 1 to {len(found)}.")
    f = found[i]
    if f["google_link"]:
        write(a.out, f["google_link"], f["name"], f["id"], "Google's own writeAReviewUri from the Places API")
    else:
        write(a.out, REVIEW.format(f["id"]), f["name"], f["id"], "built from the Place ID in the writereview form")


if __name__ == "__main__":
    main()
