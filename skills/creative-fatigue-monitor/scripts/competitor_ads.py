#!/usr/bin/env python3
"""Optional: read competitors' current Meta ads through Adyntel, for ideas when writing replacement briefs.

Usage:
  python3 competitor_ads.py --domain example-competitor.sg            # dry run: prints the request, sends nothing
  python3 competitor_ads.py --domain example-competitor.sg --apply    # one call; uses Adyntel credits
  python3 competitor_ads.py --facebook-url https://www.facebook.com/<page> [--country SG] [--apply]

Standard library only. Reads ADYNTEL_API_KEY and ADYNTEL_EMAIL from the environment; never prints the key.
Without --apply nothing is sent. Each page of results uses Adyntel credits from the owner's own Adyntel account, so the
skill passes --apply only after the owner has seen that and said yes. One call, one page; no automatic paging.
Request shape is from docs.adyntel.com (ad-libraries/meta and authorization), read 5 Dec 2026; not run on a live account.
"""
import argparse, json, os, sys, urllib.error, urllib.request

ENDPOINT = "https://api.adyntel.com/facebook"


def main():
    p = argparse.ArgumentParser()
    who = p.add_mutually_exclusive_group(required=True)
    who.add_argument("--domain", help="the competitor's website domain")
    who.add_argument("--facebook-url", help="the competitor's Facebook page link")
    p.add_argument("--country", help="two-letter country code, for example SG (value format not checked)")
    p.add_argument("--apply", action="store_true", help="send the request (uses credits)")
    p.add_argument("--out", help="save the raw answer to this file")
    a = p.parse_args()
    body = {"api_key": os.environ.get("ADYNTEL_API_KEY", ""), "email": os.environ.get("ADYNTEL_EMAIL", "")}
    if a.domain:
        body["company_domain"] = a.domain
    else:
        body["facebook_url"] = a.facebook_url
    if a.country:
        body["country_code"] = a.country
    shown = dict(body, api_key="***" if body["api_key"] else "(ADYNTEL_API_KEY not set)",
                 email="(set)" if body["email"] else "(ADYNTEL_EMAIL not set)")
    if not a.apply:
        print("DRY RUN. Nothing sent. This would POST to %s:\n%s" % (ENDPOINT, json.dumps(shown, indent=1)))
        print("It uses Adyntel credits from your own account for each page of ads returned. Say yes to send it.")
        return
    if not body["api_key"] or not body["email"]:
        sys.exit("Not sent: ADYNTEL_API_KEY and ADYNTEL_EMAIL must both be set in the environment.")
    req = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        sys.exit("Adyntel returned HTTP %d: %s" % (e.code, e.read().decode("utf-8", "replace")[:300].replace(body["api_key"], "***")))
    if status == 204 or not raw.strip():
        print("No ads found (HTTP %d)." % status); return
    data = json.loads(raw)
    if a.out:
        with open(a.out, "w") as fh:
            json.dump(data, fh, indent=1)
    ads = data.get("results") or []
    print("%s ads reported; %d in this page; more pages: %s" % (data.get("number_of_ads", "?"), len(ads),
                                                               "yes" if data.get("continuation_token") not in (None, "null") else "no"))
    for ad in ads[:30]:
        snap = ad.get("snapshot") or {}
        text = ((snap.get("body") or {}).get("text") if isinstance(snap.get("body"), dict) else snap.get("body")) or ""
        print("- %s  %s" % (ad.get("ad_archive_id", "?"), str(text).replace("\n", " ")[:160]))
    print("These are other businesses' ads: use them for ideas about angle and format, never copy their words or claims.")


if __name__ == "__main__":
    main()
