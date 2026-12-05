#!/usr/bin/env python3
"""Optional last step: look in HubSpot for the test enquiry, by the owner's email. Read only. Standard library only.

Usage: python3 crm_check_hubspot.py <owner's email used in the test>

Reads the token from the environment variable HUBSPOT_ACCESS_TOKEN (a private app token with read access to
contacts). Never prints it. Calls HubSpot's CRM search endpoint, as documented at
https://developers.hubspot.com/docs/api-reference/search/guide (read 5 Dec 2026). NOT CHECKED against a real account.
Exit code: 0 = found, 1 = not found, 2 = could not check.
"""
import json, os, sys, urllib.request, urllib.error

URL = "https://api.hubapi.com/crm/objects/2026-09/contacts/search"

if len(sys.argv) != 2 or "@" not in sys.argv[1]:
    print(__doc__.strip()); sys.exit(2)
token = os.environ.get("HUBSPOT_ACCESS_TOKEN")
if not token:
    print("HUBSPOT_ACCESS_TOKEN is not set. Ask the owner to set it in their environment; never paste it into the chat.")
    sys.exit(2)
body = {"filterGroups": [{"filters": [{"propertyName": "email", "operator": "EQ", "value": sys.argv[1].strip().lower()}]}],
        "properties": ["email", "firstname", "createdate"], "limit": 5}
req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                             headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        res = json.load(r).get("results", [])
except urllib.error.HTTPError as e:
    print("HubSpot answered %d. Check the token has read access to contacts." % e.code); sys.exit(2)
except (urllib.error.URLError, OSError, ValueError) as e:
    print("Could not reach HubSpot: %s" % e); sys.exit(2)
if not res:
    print("NOT FOUND: no HubSpot contact with that email. Allow a few minutes, then check how the form is connected.")
    sys.exit(1)
for c in res:
    p = c.get("properties", {})
    print("FOUND: contact %s, first name '%s', created %s" % (c.get("id"), p.get("firstname") or "", p.get("createdate") or "unknown"))
print("If this contact existed before the test, check its activity for today's submission.")
