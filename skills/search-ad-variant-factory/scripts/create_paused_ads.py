#!/usr/bin/env python3
"""Build the Google Ads API request that adds the checked responsive search ads as PAUSED ads. Dry run by default.

Usage:
  python3 create_paused_ads.py --ads <ads.json> --facts <facts.md> [--voice <brand-voice.md>] \
      --customer-id 1234567890 --ad-group-id <id> [--ad-group-id <id> ...]          # dry run: prints the request
  ... --validate-only                                     # sends with validateOnly: Google checks it, nothing is made
  ... --apply --confirm-customer-id 1234567890            # creates the ads, PAUSED, after the owner's yes

Standard library only. One --ad-group-id per ad group in the ads file, in the same order.
The dry run prints the request and sends nothing. --validate-only and --apply need these environment variables
(never typed into the chat, never printed): GOOGLE_ADS_CLIENT_ID, GOOGLE_ADS_CLIENT_SECRET,
GOOGLE_ADS_REFRESH_TOKEN; and GOOGLE_ADS_LOGIN_CUSTOMER_ID if a manager account is used.
Every ad is created with status PAUSED. There is no option to change that.
The ads are checked with check_ads.py first; any FAIL stops the run.
Exit code: 0 = done (or dry run printed), 1 = refused or the API returned an error, 2 = bad input.
"""
import argparse, json, os, subprocess, sys, urllib.error, urllib.parse, urllib.request

API_VERSION = "v26"   # latest in the Google Ads API reference on 5 Dec 2026
TOKEN_URL = "https://www.googleapis.com/oauth2/v3/token"
HERE = os.path.dirname(os.path.abspath(__file__))
ENV = ["GOOGLE_ADS_CLIENT_ID", "GOOGLE_ADS_CLIENT_SECRET", "GOOGLE_ADS_REFRESH_TOKEN"]


def build_body(ads, customer_id, ad_group_ids, validate_only):
    ops = []
    for i, g in enumerate(ads["ad_groups"]):
        ag = ad_group_ids[i]
        rsa = {"headlines": [], "descriptions": []}
        for key in ("headlines", "descriptions"):
            for it in g[key]:
                a = {"text": it["text"]}
                if it.get("pin"):
                    a["pinnedField"] = it["pin"]
                rsa[key].append(a)
        if g.get("path1"):
            rsa["path1"] = g["path1"]
            if g.get("path2"):
                rsa["path2"] = g["path2"]
        ops.append({"create": {
            "adGroup": "customers/%s/adGroups/%s" % (customer_id, ag),
            "status": "PAUSED",
            "ad": {"finalUrls": [g.get("final_url") or ads.get("final_url")], "responsiveSearchAd": rsa},
        }})
    body = {"operations": ops}
    if validate_only:
        body["validateOnly"] = True
    return body


def access_token():
    data = urllib.parse.urlencode({"grant_type": "refresh_token", "client_id": os.environ["GOOGLE_ADS_CLIENT_ID"],
                                   "client_secret": os.environ["GOOGLE_ADS_CLIENT_SECRET"],
                                   "refresh_token": os.environ["GOOGLE_ADS_REFRESH_TOKEN"]}).encode()
    with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=data), timeout=30) as r:
        return json.load(r)["access_token"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ads", required=True)
    ap.add_argument("--facts", required=True)
    ap.add_argument("--voice")
    ap.add_argument("--customer-id", required=True)
    ap.add_argument("--ad-group-id", action="append", default=[])
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--confirm-customer-id")
    a = ap.parse_args()

    cid = a.customer_id.replace("-", "").strip()
    if not cid.isdigit() or len(cid) != 10:
        sys.exit("The customer ID should be the 10 digits shown at the top of Google Ads (123-456-7890).")
    try:
        ads = json.load(open(a.ads, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("Could not read the ads file: %s" % e, file=sys.stderr); sys.exit(2)
    groups = ads.get("ad_groups", [])
    if len(a.ad_group_id) != len(groups) or not all(x.isdigit() for x in a.ad_group_id):
        print("Give one numeric --ad-group-id per ad group in the ads file (%d), in order." % len(groups),
              file=sys.stderr); sys.exit(2)

    cmd = [sys.executable, os.path.join(HERE, "check_ads.py"), "--facts", a.facts, "--ads", a.ads]
    if a.voice:
        cmd += ["--voice", a.voice]
    chk = subprocess.run(cmd, capture_output=True, text=True)
    if chk.returncode != 0:
        print(chk.stdout, end="")
        print("Not sent: the ad text has a FAIL. Fix it and check again.", file=sys.stderr); sys.exit(1)

    body = build_body(ads, cid, a.ad_group_id, a.validate_only)
    url = "https://googleads.googleapis.com/%s/customers/%s/adGroupAds:mutate" % (API_VERSION, cid)
    sending = a.apply or a.validate_only

    if not sending:
        print("DRY RUN: nothing sent. This request would add %d ad(s), every one PAUSED:" % len(body["operations"]))
        print("POST " + url)
        print(json.dumps(body, indent=2, ensure_ascii=False))
        return
    if a.apply and (a.confirm_customer_id or "").replace("-", "") != cid:
        print("Not sent: --apply needs --confirm-customer-id repeating the customer ID, after the owner's yes.",
              file=sys.stderr); sys.exit(1)
    missing = [k for k in ENV if not os.environ.get(k)]
    if missing:
        print("Not sent: set these environment variables first (do not paste them into the chat): %s"
              % ", ".join(missing), file=sys.stderr); sys.exit(1)

    headers = {"Content-Type": "application/json", "Authorization": "Bearer " + access_token()}
    if os.environ.get("GOOGLE_ADS_LOGIN_CUSTOMER_ID"):
        headers["login-customer-id"] = os.environ["GOOGLE_ADS_LOGIN_CUSTOMER_ID"].replace("-", "")
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        print("Google Ads API error %d:\n%s" % (e.code, e.read().decode("utf-8", "replace")[:3000]), file=sys.stderr)
        sys.exit(1)
    if a.validate_only:
        print("Google checked the request and returned no error. Nothing was created.")
    else:
        names = [x.get("resourceName", "") for x in res.get("results", [])]
        print("Created %d ad(s), all PAUSED. Nothing will show until the owner enables them in Google Ads:" % len(names))
        for n in names:
            print("  " + n)


if __name__ == "__main__":
    main()
