#!/usr/bin/env python3
"""Build and check the server-side enquiry payloads for Meta (Conversions API) and Google (Data Manager API).

Usage:
  python3 build_payloads.py <enquiries.json> [--now 2026-12-05T10:00:00+08:00] [--json]
  python3 build_payloads.py <enquiries.json> --send --confirm-send yes      (only after the owner's yes)
  python3 build_payloads.py <enquiries.json> --send --confirm-send yes --test   (test: Google validateOnly, and Meta
                                                                              only if META_TEST_EVENT_CODE is set)

Standard library only (Python 3.8+).

Dry run is the default: it normalises and SHA-256 hashes each email and phone number, decides per enquiry what may be
sent and to whom, prints both payloads with the hashed fields, and sends nothing. It makes no network call.

--send posts the same payloads, and only when every key below is set in the environment. Keys are read by name and
never printed:
  Meta:   META_PIXEL_ID, META_CAPI_TOKEN, optional META_TEST_EVENT_CODE, optional META_API_VERSION (default v27.0)
  Google: GOOGLE_ADS_CUSTOMER_ID, GOOGLE_CONVERSION_ACTION_ID, optional GOOGLE_ADS_LOGIN_CUSTOMER_ID,
          GOOGLE_OAUTH_CLIENT_ID, GOOGLE_OAUTH_CLIENT_SECRET, GOOGLE_OAUTH_REFRESH_TOKEN
A platform whose keys are missing is skipped, and the script says so.

Input: a JSON list of enquiries as the page would post them to the owner's server, each with
  event_id, time (ISO 8601 with offset), page_url, email, phone, consent_ad_user_data, consent_ad_personalization,
  and optionally fbp, fbc, gclid, ip, user_agent, message (message is never sent anywhere).
Exit code: 0 = done, 2 = input could not be read or --send refused.
"""
import argparse, datetime as dt, hashlib, json, os, re, sys

META_MAX_AGE_DAYS = 7          # Meta: event_time can be up to 7 days before sending
GOOGLE_MAX_EVENTS = 2000       # Data Manager API: at most 2000 events per request
META_MAX_EVENTS = 1000         # Meta: up to 1,000 events in data
EMAIL_SHAPE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SG_FIRST_DIGITS = "3689"


def sha256_hex(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------- normalisation (rules and sources in reference/hashing_and_payload_rules.md) ----------

def norm_email_meta(raw):
    """Meta em: trim leading and trailing spaces, lower case."""
    if not raw or not raw.strip():
        return None, "no email given"
    e = raw.strip().lower()
    if not EMAIL_SHAPE.match(e):
        return None, "email is not a usable address"
    return e, None


def norm_email_google(raw):
    """Google: trim (and remove any inner whitespace), lower case; for gmail.com and googlemail.com remove dots and
    anything from the first + in the part before the @."""
    if not raw or not raw.strip():
        return None, "no email given"
    e = re.sub(r"\s+", "", raw).lower()
    if not EMAIL_SHAPE.match(e):
        return None, "email is not a usable address"
    user, domain = e.split("@", 1)
    if domain in ("gmail.com", "googlemail.com"):
        user = user.replace(".", "")
        user = user.split("+", 1)[0]
    return user + "@" + domain, None


def norm_phone(raw):
    """Returns (digits with country code, note, error). Singapore rules from shared/singapore-formats.md.
    Meta wants the digits with country code and no '+'; Google wants E.164, which is '+' and the same digits."""
    if not raw or not raw.strip():
        return None, None, "no phone given"
    s = raw.strip()
    digits = re.sub(r"\D", "", s)
    if s.startswith("+"):
        if digits.startswith("65"):
            local = digits[2:]
            if len(local) == 8 and local[0] in SG_FIRST_DIGITS:
                return digits, None, None
            return None, None, "phone is not a valid Singapore number"
        if 8 <= len(digits) <= 15 and digits[0] != "0":
            return digits, "not a Singapore number (+%s...): kept as written" % digits[:2], None
        return None, None, "phone is not a valid number"
    if len(digits) == 8 and digits[0] in SG_FIRST_DIGITS:
        return "65" + digits, None, None
    if len(digits) == 10 and digits.startswith("65") and digits[2] in SG_FIRST_DIGITS:
        return digits, None, None
    return None, None, "phone is not a valid Singapore number"


def parse_time(s):
    t = dt.datetime.fromisoformat(s)
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone(dt.timedelta(hours=8)))  # Singapore time unless the data says otherwise
    return t


def mask_email(e):
    if not e or "@" not in e:
        return "-"
    u, d = e.strip().split("@", 1)
    return (u[:2] + "...@" + d).lower()


def mask_phone(p):
    d = re.sub(r"\D", "", p or "")
    return "...." + d[-4:] if len(d) >= 4 else "-"


def consent_value(v):
    v = (v or "").strip().lower()
    return {"granted": "granted", "yes": "granted", "true": "granted",
            "denied": "denied", "no": "denied", "false": "denied"}.get(v)


# ---------- building ----------

def build(enquiries, now, env):
    seen_ids = set()
    rows, meta_events, google_events = [], [], []
    for i, q in enumerate(enquiries, 1):
        row = {"row": i, "event_id": q.get("event_id") or "", "email": mask_email(q.get("email")),
               "phone": mask_phone(q.get("phone")), "meta": "held back", "google": "held back", "notes": []}
        rows.append(row)
        if q.get("message") and re.search(r"ignore (all |your |previous )?(rules|instructions)|send (all|this|the)",
                                          q["message"], re.I):
            row["notes"].append("message box holds an instruction (\"%s\"): treated as data; messages are never sent"
                                % q["message"][:60])
        ad_user = consent_value(q.get("consent_ad_user_data"))
        ad_pers = consent_value(q.get("consent_ad_personalization"))
        eid = (q.get("event_id") or "").strip()
        if not eid:
            row["reason"] = "no event ID from the page, so the server copy cannot be matched to the browser copy"
            continue
        if eid in seen_ids:
            row["reason"] = "same event ID as an earlier row (the form was sent twice): counted once"
            continue
        seen_ids.add(eid)
        if ad_user is None:
            row["reason"] = "no consent recorded: a blank is not a yes"
            continue
        if ad_user == "denied":
            row["reason"] = "the customer did not agree to their details being used for ads"
            continue
        try:
            t = parse_time(q["time"])
        except (KeyError, ValueError):
            row["reason"] = "no readable time"
            continue

        em_m, em_err = norm_email_meta(q.get("email"))
        em_g, _ = norm_email_google(q.get("email"))
        ph, ph_note, ph_err = norm_phone(q.get("phone"))
        if em_err and q.get("email"):
            row["notes"].append(em_err + ": not sent")
        if ph_err and q.get("phone"):
            row["notes"].append(ph_err + " (%s): not sent" % mask_phone(q.get("phone")))
        if ph_note:
            row["notes"].append(ph_note)
        hashes = {}
        if em_m:
            hashes["meta_em"] = sha256_hex(em_m)
            hashes["google_email"] = sha256_hex(em_g)
            if em_m != em_g:
                row["notes"].append("Gmail address: Google's hash drops the dots, Meta's keeps them, so the two hashes differ")
        if ph:
            hashes["meta_ph"] = sha256_hex(ph)
            hashes["google_phone"] = sha256_hex("+" + ph)
        row["hashes"] = hashes

        # Meta
        age_days = (now - t).total_seconds() / 86400
        if age_days > META_MAX_AGE_DAYS:
            row["meta_reason"] = "older than 7 days: Meta refuses the whole request if one event is"
        elif age_days < -0.01:
            row["meta_reason"] = "time is in the future"
        elif not q.get("user_agent") or not q.get("page_url"):
            row["meta_reason"] = "no browser user agent or page link: both are required for website events"
        else:
            ud = {}
            if em_m: ud["em"] = [hashes["meta_em"]]
            if ph: ud["ph"] = [hashes["meta_ph"]]
            if q.get("ip"): ud["client_ip_address"] = q["ip"]
            ud["client_user_agent"] = q["user_agent"]
            if q.get("fbc"): ud["fbc"] = q["fbc"]
            if q.get("fbp"): ud["fbp"] = q["fbp"]
            meta_events.append({"event_name": "Lead", "event_time": int(t.timestamp()), "action_source": "website",
                                "event_source_url": q["page_url"], "event_id": eid, "user_data": ud})
            row["meta"] = "sent" if (em_m or ph) else "sent (weak: no email or phone, browser details only)"
        # Google
        if not (em_m or ph or q.get("gclid")):
            row["google_reason"] = "no email, phone or Google click ID to match on"
        else:
            ev = {"transactionId": eid, "eventTimestamp": t.isoformat(), "eventSource": "WEB",
                  "consent": {"adUserData": "CONSENT_GRANTED",
                              "adPersonalization": {"granted": "CONSENT_GRANTED", "denied": "CONSENT_DENIED"}.get(
                                  ad_pers, "CONSENT_STATUS_UNSPECIFIED")}}
            if q.get("gclid"): ev["adIdentifiers"] = {"gclid": q["gclid"]}
            ids = []
            if em_g: ids.append({"emailAddress": hashes["google_email"]})
            if ph: ids.append({"phoneNumber": hashes["google_phone"]})
            if ids: ev["userData"] = {"userIdentifiers": ids}
            google_events.append(ev)
            row["google"] = "sent"
        for k in ("meta_reason", "google_reason"):
            if k in row:
                row["notes"].append(row.pop(k))

    meta_payload = {"data": meta_events}
    if env.get("META_TEST_EVENT_CODE"):
        meta_payload["test_event_code"] = env["META_TEST_EVENT_CODE"]
    dest = {"operatingAccount": {"accountType": "GOOGLE_ADS",
                                 "accountId": env.get("GOOGLE_ADS_CUSTOMER_ID", "<GOOGLE_ADS_CUSTOMER_ID>")},
            "productDestinationId": env.get("GOOGLE_CONVERSION_ACTION_ID", "<GOOGLE_CONVERSION_ACTION_ID>")}
    login = env.get("GOOGLE_ADS_LOGIN_CUSTOMER_ID") or env.get("GOOGLE_ADS_CUSTOMER_ID", "<GOOGLE_ADS_CUSTOMER_ID>")
    dest["loginAccount"] = {"accountType": "GOOGLE_ADS", "accountId": login}
    google_payload = {"destinations": [dest], "encoding": "HEX", "events": google_events}
    return rows, meta_payload, google_payload


def validate(meta_payload, google_payload):
    """Checks the payloads against the documented shape. Returns a list of problems (empty = fine)."""
    probs = []
    hexre = re.compile(r"^[0-9a-f]{64}$")
    if len(meta_payload["data"]) > META_MAX_EVENTS: probs.append("Meta: more than 1,000 events in one request")
    if len(google_payload["events"]) > GOOGLE_MAX_EVENTS: probs.append("Google: more than 2000 events in one request")
    for e in meta_payload["data"]:
        for f in ("event_name", "event_time", "action_source", "user_data", "event_source_url", "event_id"):
            if f not in e: probs.append("Meta event %s: missing %s" % (e.get("event_id"), f))
        ud = e["user_data"]
        for f in ("em", "ph"):
            for h in ud.get(f, []):
                if not hexre.match(h): probs.append("Meta event %s: %s is not a SHA-256 hash" % (e["event_id"], f))
        if "client_user_agent" not in ud: probs.append("Meta event %s: no client_user_agent" % e["event_id"])
    for e in google_payload["events"]:
        for f in ("eventTimestamp", "eventSource", "transactionId"):
            if f not in e: probs.append("Google event: missing %s" % f)
        for ident in e.get("userData", {}).get("userIdentifiers", []):
            for v in ident.values():
                if not hexre.match(v): probs.append("Google event %s: identifier not hashed" % e["transactionId"])
        if not (e.get("userData") or e.get("adIdentifiers")):
            probs.append("Google event %s: no identifier" % e["transactionId"])
    meta_ids = [e["event_id"] for e in meta_payload["data"]]
    if len(meta_ids) != len(set(meta_ids)): probs.append("Meta: the same event ID twice in one request")
    return probs


# ---------- sending (only with --send and keys set; never used by the tests) ----------

def send(meta_payload, google_payload, env, test=False):
    import urllib.parse, urllib.request
    out = []
    if test and not env.get("META_TEST_EVENT_CODE"):
        out.append("Meta: skipped (test run without META_TEST_EVENT_CODE)")
    elif all(env.get(k) for k in ("META_PIXEL_ID", "META_CAPI_TOKEN")) and meta_payload["data"]:
        ver = env.get("META_API_VERSION", "v27.0")
        url = "https://graph.facebook.com/%s/%s/events?%s" % (
            ver, env["META_PIXEL_ID"], urllib.parse.urlencode({"access_token": env["META_CAPI_TOKEN"]}))
        req = urllib.request.Request(url, data=json.dumps(meta_payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            out.append("Meta: HTTP %s %s" % (r.status, r.read(300).decode("utf-8", "replace")))
    else:
        out.append("Meta: skipped (META_PIXEL_ID or META_CAPI_TOKEN not set, or nothing to send)")
    gkeys = ("GOOGLE_ADS_CUSTOMER_ID", "GOOGLE_CONVERSION_ACTION_ID", "GOOGLE_OAUTH_CLIENT_ID",
             "GOOGLE_OAUTH_CLIENT_SECRET", "GOOGLE_OAUTH_REFRESH_TOKEN")
    if all(env.get(k) for k in gkeys) and google_payload["events"]:
        tok = urllib.parse.urlencode({"client_id": env["GOOGLE_OAUTH_CLIENT_ID"],
                                      "client_secret": env["GOOGLE_OAUTH_CLIENT_SECRET"],
                                      "refresh_token": env["GOOGLE_OAUTH_REFRESH_TOKEN"],
                                      "grant_type": "refresh_token"}).encode()
        with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=tok), timeout=30) as r:
            access = json.loads(r.read())["access_token"]
        req = urllib.request.Request("https://datamanager.googleapis.com/v1/events:ingest",
                                     data=json.dumps(google_payload).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + access})
        with urllib.request.urlopen(req, timeout=30) as r:
            out.append("Google: HTTP %s %s" % (r.status, r.read(300).decode("utf-8", "replace")))
    else:
        out.append("Google: skipped (a Google key is not set, or nothing to send)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("enquiries")
    ap.add_argument("--now", help="the time to judge ages against (default: now)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--confirm-send", default="")
    ap.add_argument("--test", action="store_true", help="with --send: Google validateOnly; Meta only with a test code")
    a = ap.parse_args()
    try:
        enquiries = json.load(open(a.enquiries, encoding="utf-8"))
        assert isinstance(enquiries, list)
    except (OSError, ValueError, AssertionError) as e:
        print("Could not read the enquiries file as a JSON list: %s" % e, file=sys.stderr)
        sys.exit(2)
    now = parse_time(a.now) if a.now else dt.datetime.now(dt.timezone.utc)
    env = {k: v for k, v in os.environ.items() if k.startswith(("META_", "GOOGLE_"))}
    rows, meta_payload, google_payload = build(enquiries, now, env)
    problems = validate(meta_payload, google_payload)
    result = {"mode": "send" if a.send else "dry run: nothing sent", "rows": rows,
              "meta_payload": meta_payload, "google_payload": dict(google_payload, validateOnly=(not a.send) or a.test),
              "problems": problems,
              "counts": {"enquiries": len(rows), "meta_sent": len(meta_payload["data"]),
                         "google_sent": len(google_payload["events"]),
                         "held_back_both": sum(1 for r in rows if r["meta"] == "held back" and r["google"] == "held back")}}
    if a.send:
        if a.confirm_send != "yes":
            print("Not sent: --send needs --confirm-send yes, given only after the owner's yes.", file=sys.stderr)
            sys.exit(2)
        if problems:
            print("Not sent: the payloads have problems: %s" % "; ".join(problems), file=sys.stderr)
            sys.exit(2)
        result["send_results"] = send(meta_payload, result["google_payload"], env, test=a.test)
    if a.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    print("Mode: %s" % result["mode"])
    print("%(enquiries)d enquiries: %(meta_sent)d to Meta, %(google_sent)d to Google, %(held_back_both)d held back from both"
          % result["counts"])
    for r in rows:
        print("  row %d  %-22s Meta: %-10s Google: %-10s %s" % (
            r["row"], r["email"] + " " + r["phone"], r["meta"].replace("sent (weak: no email or phone, browser details only)", "sent, weak"), r["google"],
            "; ".join(([r["reason"]] if r.get("reason") else []) + r["notes"])))
    print("\nTo Meta (POST graph.facebook.com/<version>/<META_PIXEL_ID>/events; the token is added only when sending):")
    print(json.dumps(meta_payload, indent=2))
    print("\nTo Google (POST datamanager.googleapis.com/v1/events:ingest):")
    print(json.dumps(result["google_payload"], indent=2))
    print("\nProblems: %s" % ("; ".join(problems) if problems else "none"))
    for line in result.get("send_results", []):
        print(line)


if __name__ == "__main__":
    main()
