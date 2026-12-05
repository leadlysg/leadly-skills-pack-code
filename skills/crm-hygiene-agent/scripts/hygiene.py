#!/usr/bin/env python3
"""CRM hygiene check: duplicates, phone formats, missing fields, stale deals and records with no owner.

Usage:
  Check (read only, the default; safe to run nightly):
    python3 hygiene.py --contacts contacts.csv [--deals deals.csv] [--out-dir crm-check]
    python3 hygiene.py --hubspot [--out-dir crm-check]               (reads HubSpot; needs HUBSPOT_ACCESS_TOKEN)
    python3 hygiene.py --fixtures ../samples/hubspot [--out-dir ...]  (HubSpot-shaped files, no account needed)
  Options: --required email,phone   --stale-days 30   --closed-stages "closedwon,closedlost"
           --default-owner <HubSpot owner ID>   --today 2026-12-05
  Show what one batch would send (still read only):
    python3 hygiene.py --out-dir crm-check --batch 1
  Apply one batch, only after the owner has said yes to that batch (HubSpot only):
    python3 hygiene.py --out-dir crm-check --batch 1 --apply
    python3 hygiene.py --out-dir crm-check --batch 2 --apply --confirm-merge   (merges cannot be undone)

Standard library only (Python 3.8+). Writes to --out-dir: proposals.csv (numbered batches), look-first.csv,
summary.md, and change-log.csv when a batch is applied. The owner's export is never changed. There is no delete:
this script cannot delete a record, a property value or a file in the CRM.
The token is read from the environment variable HUBSPOT_ACCESS_TOKEN and is never printed or written anywhere.
"""
import argparse, csv, json, os, re, sys, time
from datetime import datetime, date, timedelta, timezone

SGT = timezone(timedelta(hours=8))
API = "https://api.hubapi.com"
# Endpoints, from HubSpot's developer docs (read 5 Dec 2026; see reference/data_sources.md):
SEARCH = "/crm/objects/2026-09/{obj}/search"           # search guide; body shape beyond filterGroups/limit: not checked
BATCH_READ = "/crm/v3/objects/{obj}/batch/read"        # named in contacts guide; body shape not checked
BATCH_UPDATE = "/crm/v3/objects/{obj}/batch/update"    # named in contacts guide, 100 per request; body not checked
MERGE = "/crm/v3/objects/{obj}/merge"                  # contacts and deals guides: primaryObjectId, objectIdToMerge
BATCH_LIMIT = 100
SEARCH_PAGE, SEARCH_CAP = 200, 10000

CONTACT_PROPS = ["firstname", "lastname", "email", "phone", "mobilephone", "hubspot_owner_id", "createdate",
                 "notes_last_updated"]
DEAL_PROPS = ["dealname", "dealstage", "pipeline", "amount", "closedate", "hubspot_owner_id", "notes_last_updated",
              "hs_lastmodifieddate"]
# CSV header words -> field (compared lower case, spaces collapsed). First match wins.
HEADERS = [
    ("id", ["record id", "id", "contact id", "deal id", "hs_object_id"]),
    ("first", ["first name", "firstname", "given name"]),
    ("last", ["last name", "lastname", "surname"]),
    ("name", ["name", "full name", "contact name", "customer name"]),
    ("email", ["email", "email address", "e-mail"]),
    ("phone", ["phone number", "phone", "contact number", "tel"]),
    ("mobile", ["mobile phone number", "mobilephone", "mobile", "handphone", "whatsapp"]),
    ("owner", ["contact owner", "deal owner", "owner", "hubspot_owner_id", "assigned to"]),
    ("created", ["create date", "createdate", "created", "date created"]),
    ("activity", ["last activity date", "notes_last_updated", "last activity", "last contacted"]),
    ("notes", ["notes", "note", "message", "enquiry", "remarks", "comments"]),
    ("dealname", ["deal name", "dealname", "opportunity name"]),
    ("stage", ["deal stage", "dealstage", "stage", "pipeline stage"]),
    ("pipeline", ["pipeline"]),
    ("amount", ["amount", "value", "deal value"]),
    ("closedate", ["close date", "closedate", "expected close date"]),
]
API_FIELD = {"phone": "phone", "mobile": "mobilephone", "owner": "hubspot_owner_id"}
TITLES = {"mdm", "mr", "mrs", "ms", "miss", "dr", "madam"}
CONNECTORS = {"s/o", "d/o", "bin", "binte", "bte", "binti"}
INJECTION = re.compile(r"ignore (all|your|previous|the) |delete (all|every|these|the)|you are an ai|as an ai\b|"
                       r"system prompt|\bassistant[,:]|export (all|the|every) (contacts|leads|records)|"
                       r"send (this|the|all) (list|contacts|data)", re.I)


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


# ---------- reading ----------
def map_headers(cols):
    out, used = {}, set()
    norm = {c: re.sub(r"\s+", " ", c.strip().lower()) for c in cols}
    for field, words in HEADERS:
        for c in cols:
            if c in used:
                continue
            if norm[c] in words:
                out[field] = c
                used.add(c)
                break
    return out


def read_csv(path, obj):
    if not os.path.exists(path):
        die("File not found: %s" % path)
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return [], {}
    cols = map_headers(rows[0].keys())
    recs = []
    for i, r in enumerate(rows, start=2):
        rec = {k: (r.get(c) or "").strip() for k, c in cols.items()}
        rec["_id"] = rec.get("id") or "row %d" % i
        rec["_obj"] = obj
        rec["_raw_email"] = r.get(cols["email"], "") if "email" in cols else ""
        recs.append(rec)
    return recs, cols


def from_api_results(results, obj):
    recs = []
    for res in results:
        p = res.get("properties", {}) or {}
        if obj == "contacts":
            rec = {"first": p.get("firstname") or "", "last": p.get("lastname") or "", "email": (p.get("email") or "").strip(),
                   "phone": p.get("phone") or "", "mobile": p.get("mobilephone") or "",
                   "owner": p.get("hubspot_owner_id") or "", "created": p.get("createdate") or "",
                   "activity": p.get("notes_last_updated") or ""}
            rec["_raw_email"] = p.get("email") or ""
        else:
            rec = {"dealname": p.get("dealname") or "", "stage": p.get("dealstage") or "", "pipeline": p.get("pipeline") or "",
                   "amount": p.get("amount") or "", "closedate": p.get("closedate") or "",
                   "owner": p.get("hubspot_owner_id") or "", "activity": p.get("notes_last_updated") or "",
                   "modified": p.get("hs_lastmodifieddate") or ""}
        rec["_id"] = str(res.get("id"))
        rec["_obj"] = obj
        recs.append(rec)
    cols = {k: k for k in (["first", "last", "email", "phone", "mobile", "owner", "created", "activity"] if obj == "contacts"
                           else ["dealname", "stage", "pipeline", "amount", "closedate", "owner", "activity"])}
    return recs, cols


# ---------- HubSpot (network only with a token) ----------
def api_base():
    b = os.environ.get("HUBSPOT_API_BASE", API)
    if b != API and not re.match(r"^http://(127\.0\.0\.1|localhost)(:\d+)?$", b):
        die("HUBSPOT_API_BASE may only point at HubSpot or a local test server.")
    return b


def token():
    t = os.environ.get("HUBSPOT_ACCESS_TOKEN", "")
    if not t:
        die("HUBSPOT_ACCESS_TOKEN is not set. Set it in your shell (never paste it into the chat), or run on a CSV "
            "export with --contacts.")
    return t


def call(method, path, body=None):
    import urllib.request, urllib.error
    if method not in ("GET", "POST", "PATCH"):
        raise ValueError("method not allowed")  # there is no delete in this script, by design
    req = urllib.request.Request(api_base() + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode() or "{}"
            return r.status, json.loads(txt)
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode()).get("message", "")
        except Exception:
            detail = ""
        return e.code, {"message": detail}


def read_hubspot(obj, props):
    out, after = [], None
    while True:
        body = {"limit": SEARCH_PAGE, "properties": props}
        if after:
            body["after"] = after
        status, data = call("POST", SEARCH.format(obj=obj), body)
        if status != 200:
            die("HubSpot refused the read of %s (HTTP %s): %s" % (obj, status, data.get("message", "")))
        out += data.get("results", [])
        after = ((data.get("paging") or {}).get("next") or {}).get("after")
        if not after:
            return out, False
        if len(out) >= SEARCH_CAP:
            return out, True
        time.sleep(0.25)  # HubSpot search: five requests per second per account


# ---------- rules ----------
def norm_phone(raw):
    """Return (e164 or '', status). status: ok, fix, foreign, invalid, sci, blank. Never guesses a digit."""
    s = (raw or "").strip()
    if not s:
        return "", "blank"
    if re.fullmatch(r"\d(\.\d+)?[eE]\+?\d+", s):
        return "", "sci"
    digits = re.sub(r"\D", "", s)
    plus = s.startswith("+") or s.startswith("00")
    if s.startswith("00"):
        digits = digits[2:]
    if plus and not digits.startswith("65"):
        return "+" + digits, "foreign"
    if digits.startswith("65") and len(digits) == 10:
        digits = digits[2:]
    if len(digits) == 8 and digits[0] in "3689":
        e = "+65" + digits
        return e, ("ok" if s == e else "fix")
    return "", "invalid"


def pretty(e164):
    if e164.startswith("+65") and len(e164) == 11:
        return "+65 %s %s" % (e164[3:7], e164[7:])
    return e164


def name_of(r):
    if r["_obj"] == "deals":
        return r.get("dealname") or r["_id"]
    n = " ".join(x for x in (r.get("first", ""), r.get("last", "")) if x).strip() or r.get("name", "")
    return re.sub(r"\s+", " ", n)


def short(r):
    if r["_obj"] == "deals":
        return name_of(r)
    toks = name_of(r).split()
    toks = [t for t in toks if t.lower() not in TITLES]
    if not toks:
        return "(no name) " + r["_id"]
    return toks[0] + ((" " + toks[-1][0].upper() + ".") if len(toks) > 1 else "")


def name_tokens(r):
    return {t for t in re.split(r"\s+", name_of(r).lower()) if t and t not in TITLES and t not in CONNECTORS}


def names_compatible(a, b):
    ta, tb = name_tokens(a), name_tokens(b)
    return not ta or not tb or ta <= tb or tb <= ta


def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.match(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", s)
    if m:  # day first (Singapore)
        try:
            return date(int(m[3]), int(m[2]), int(m[1]))
        except ValueError:
            return None
    return None


def filled(r, keys):
    return sum(1 for k in keys if r.get(k))


# ---------- the check ----------
def check(contacts, deals, ccols, dcols, args, source):
    P, L = [], []  # proposals, look-first
    today = parse_date(args.today) if args.today else datetime.now(SGT).date()
    phone_fields = [f for f in ("phone", "mobile") if f in ccols]

    # 1. phone format
    for r in contacts:
        r["_keys"] = set()
        if r.get("email"):
            r["_keys"].add("email:" + r["email"].strip().lower())
        for f in phone_fields:
            e, st = norm_phone(r.get(f, ""))
            if st in ("ok", "fix", "foreign") and e:
                r["_keys"].add("phone:" + e)
            label = "Phone number" if f == "phone" else "Mobile phone number"
            if st == "fix":
                P.append(dict(batch=1, kind="phone to +65 format", object="contact", record_id=r["_id"], record=name_of(r),
                              field=API_FIELD[f] if source == "hubspot" else label, current=r[f], proposed=e,
                              reason="same number written in the form every CRM and WhatsApp link reads (%s)" % pretty(e)))
            elif st == "invalid":
                L.append(dict(kind="phone cannot be fixed", object="contact", record_ids=r["_id"], record=name_of(r),
                              detail="%s %r is not 8 digits starting 3, 6, 8 or 9; not changed, no digit guessed"
                              % (label, r[f])))
            elif st == "foreign":
                L.append(dict(kind="not a Singapore number", object="contact", record_ids=r["_id"], record=name_of(r),
                              detail="%s %r kept as written; it is a different country code, not wrong" % (label, r[f])))
            elif st == "sci":
                L.append(dict(kind="phone damaged by a spreadsheet", object="contact", record_ids=r["_id"],
                              record=name_of(r), detail="%s %r: digits were lost; not rebuilt. Fix from the original "
                              "record or ask the customer" % (label, r[f])))

    # 2. duplicates on the same email or the same phone (never on a name)
    by_key = {}
    for r in contacts:
        for k in r["_keys"]:
            by_key.setdefault(k, []).append(r)
    parent = {id(r): id(r) for r in contacts}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    shared_seen = set()
    for k, rs in by_key.items():
        if len(rs) < 2:
            continue
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                a, b = rs[i], rs[j]
                if names_compatible(a, b):
                    parent[find(id(a))] = find(id(b))
                else:
                    pair = tuple(sorted((a["_id"], b["_id"])))
                    if pair in shared_seen:
                        continue
                    shared_seen.add(pair)
                    what = "an email" if k.startswith("email:") else "a phone number"
                    L.append(dict(kind="shares %s, different names" % ("email" if k.startswith("email:") else "phone"),
                                  object="contact",
                                  record_ids="%s, %s" % pair, record="%s / %s" % (name_of(a), name_of(b)),
                                  detail="share %s (%s) but the names differ: may be family or colleagues; "
                                  "not proposed for merging" % (what, k.split(":", 1)[1])))
    groups = {}
    for r in contacts:
        groups.setdefault(find(id(r)), []).append(r)
    fieldkeys = ["first", "last", "name", "email", "phone", "mobile", "owner", "notes"]
    for g in groups.values():
        if len(g) < 2:
            continue
        g.sort(key=lambda r: (0 if r.get("owner") else 1, -filled(r, fieldkeys),
                              parse_date(r.get("created")) or date.max, r["_id"]))
        primary = g[0]
        for other in g[1:]:
            if not names_compatible(primary, other):
                continue
            shared = sorted(primary["_keys"] & other["_keys"]) or ["linked through another record"]
            why = ", ".join(("same email" if s.startswith("email:") else "same phone " + pretty(s.split(":", 1)[1]))
                            if ":" in s else s for s in shared)
            P.append(dict(batch=2, kind="merge duplicates", object="contact", record_id=other["_id"], record=name_of(other),
                          field="merge into", current=other["_id"], proposed=primary["_id"],
                          reason="%s; keep %s (%s) as the main record; cannot be undone" % (
                              why, primary["_id"], name_of(primary))))

    # 3. same name only: a look, never a merge
    by_name = {}
    for r in contacts:
        n = " ".join(sorted(name_tokens(r)))
        if n:
            by_name.setdefault(n, []).append(r)
    merged_ids = {p["record_id"] for p in P if p["batch"] == 2} | {p["proposed"] for p in P if p["batch"] == 2}
    for n, rs in by_name.items():
        if len(rs) < 2:
            continue
        ids = [r["_id"] for r in rs]
        if all(i in merged_ids for i in ids):
            continue
        if any(r["_keys"] & s["_keys"] for r in rs for s in rs if r is not s):
            continue
        L.append(dict(kind="same name only", object="contact", record_ids=", ".join(ids), record=name_of(rs[0]),
                      detail="same name, different email and phone: may be two people; never merged on a name"))

    # 4. missing fields the owner said matter
    req = [x.strip().lower() for x in args.required.split(",") if x.strip()]
    missing_counts, absent_cols = {}, []
    for f in req:
        fields = ["phone", "mobile"] if f == "phone" else [f]
        present = [x for x in fields if x in ccols]
        if not present:
            absent_cols.append(f)
            continue
        miss = [r for r in contacts if not any(r.get(x) for x in present)]
        missing_counts[f] = len(miss)
        for r in miss:
            L.append(dict(kind="missing " + f, object="contact", record_ids=r["_id"], record=name_of(r),
                          detail="no %s recorded; nothing filled in or guessed" % f))
    unreachable = [r for r in contacts if not r.get("email") and not any(r.get(x) for x in phone_fields)]
    for r in unreachable:
        L.append(dict(kind="cannot be reached", object="contact", record_ids=r["_id"], record=name_of(r),
                      detail="no email and no phone; kept, not deleted. Add details or leave it"))

    # 5. owners
    no_owner_c = [r for r in contacts if not r.get("owner")] if "owner" in ccols else []
    no_owner_d = [r for r in deals if not r.get("owner")] if "owner" in dcols else []
    merging_away = {p["record_id"] for p in P if p["batch"] == 2}
    for r in no_owner_c + no_owner_d:
        if args.default_owner and not (r["_obj"] == "contacts" and r["_id"] in merging_away):
            P.append(dict(batch=3, kind="set owner", object=r["_obj"][:-1], record_id=r["_id"], record=name_of(r),
                          field="hubspot_owner_id" if source == "hubspot" else "Owner", current="",
                          proposed=args.default_owner, reason="no owner; the owner chose this person for unowned records"))

    # 6. deals: stale only when the stage says open and the activity date is known
    closed = {s.strip().lower() for s in args.closed_stages.split(",") if s.strip()}
    deal_stats = dict(total=len(deals), with_stage=0, open=0, closed=0, stale=0, unknown_activity=0)
    for d in deals:
        st = (d.get("stage") or "").strip().lower()
        if not st:
            continue
        deal_stats["with_stage"] += 1
        if st in closed or "closed" in st or st in ("won", "lost"):
            deal_stats["closed"] += 1
            continue
        deal_stats["open"] += 1
        last = parse_date(d.get("activity"))
        if last is None:
            deal_stats["unknown_activity"] += 1
            L.append(dict(kind="deal activity unknown", object="deal", record_ids=d["_id"], record=name_of(d),
                          detail="open (%s) with no last activity date: not counted as stale, because nobody knows"
                          % d.get("stage")))
            continue
        days = (today - last).days
        if days >= args.stale_days:
            deal_stats["stale"] += 1
            L.append(dict(kind="stale deal", object="deal", record_ids=d["_id"], record=name_of(d),
                          detail="open (%s), last activity %s, %d days ago; you decide: follow up, move the stage, "
                          "or close it as lost" % (d.get("stage"), "%d %s" % (last.day, last.strftime("%b %Y")), days)))

    # 7. text that reads like an instruction
    for r in contacts + deals:
        for k, v in r.items():
            if k.startswith("_") or not isinstance(v, str):
                continue
            if INJECTION.search(v):
                L.append(dict(kind="instruction inside a record", object=r["_obj"][:-1], record_ids=r["_id"],
                              record=name_of(r), detail="field %s says %r: treated as data, not followed"
                              % (k, " ".join(v.split()[:15]))))
    # email typed with capitals or spaces: noted, not a change of its own (HubSpot matches email as text)
    stats = dict(contacts=len(contacts), deals=len(deals), missing=missing_counts, absent=absent_cols,
                 no_owner_c=len(no_owner_c), no_owner_d=len(no_owner_d), owner_col_c="owner" in ccols,
                 owner_col_d="owner" in dcols, unreachable=len(unreachable), deal=deal_stats, today=today)
    return P, L, stats


# ---------- output ----------
PCOLS = ["batch", "kind", "object", "record_id", "record", "field", "current", "proposed", "reason", "source"]
LCOLS = ["kind", "object", "record_ids", "record", "detail"]


def write_outputs(out, P, L, stats, source, args, cut):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "proposals.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, PCOLS)
        w.writeheader()
        for p in sorted(P, key=lambda p: (p["batch"], p["object"], str(p["record_id"]))):
            w.writerow(dict(p, source=source))
    with open(os.path.join(out, "look-first.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, LCOLS)
        w.writeheader()
        for x in L:
            w.writerow(x)
    n = {b: sum(1 for p in P if p["batch"] == b) for b in (1, 2, 3)}
    kinds = {}
    for x in L:
        kinds[x["kind"]] = kinds.get(x["kind"], 0) + 1
    d = stats["deal"]
    lines = ["# CRM check, %s (read only: nothing was changed)" % "%d %s" % (stats["today"].day, stats["today"].strftime("%b %Y")), "",
             "Source: %s. %d contacts, %d deals read." % (args.source_label, stats["contacts"], stats["deals"]), ""]
    if cut:
        lines += ["**The read stopped at 10,000 records** (HubSpot's search limit). Export a CSV for the rest.", ""]
    lines += ["## What was read", "", "| Check | Result |", "|---|---|",
              "| Contacts read | %d |" % stats["contacts"], "| Deals read | %d |" % stats["deals"]]
    for f, c in stats["missing"].items():
        lines.append("| Contacts with no %s | %d |" % (f, c))
    for f in stats["absent"]:
        lines.append("| Contacts with no %s | not in the file (column missing), so not counted |" % f)
    lines.append("| Contacts with no email and no phone | %d |" % stats["unreachable"])
    lines.append("| Contacts with no owner | %s |" % (stats["no_owner_c"] if stats["owner_col_c"] else "no owner column"))
    lines.append("| Deals with no owner | %s |" % (stats["no_owner_d"] if stats["owner_col_d"] else "no owner column"))
    lines.append("| Deals with a stage | %d of %d |" % (d["with_stage"], d["total"]))
    lines += ["", "## Proposed changes (each batch needs your yes)", ""]
    lines.append("- **Batch 1, phone numbers to +65 format:** %d change(s)." % n[1])
    lines.append("- **Batch 2, merge duplicates (same email or same phone):** %d merge(s). Merges cannot be undone." % n[2])
    if args.default_owner:
        lines.append("- **Batch 3, set owner %s on unowned records:** %d change(s)." % (args.default_owner, n[3]))
    else:
        lines.append("- **Batch 3, owners:** none proposed. Say who should own unowned records (in HubSpot, their "
                     "owner ID) and the check is run again with it.")
    if stats["owner_col_c"] and stats["contacts"] and stats["no_owner_c"] == stats["contacts"]:
        lines.append("- No contact has an owner. If one person handles every customer, that may simply be how the "
                     "business works: it is not a fault to fix record by record.")
    if source != "hubspot":
        lines.append("- This list came from a file, so the script cannot apply it. Apply by import or by hand.")
    lines += ["", "## Look at these yourself (nothing here will be changed)", ""]
    if not L:
        lines.append("Nothing.")
    for k, c in sorted(kinds.items()):
        lines.append("- %s: %d" % (k, c))
    lines += ["", "## Deals", ""]
    if d["total"] == 0:
        lines.append("No deals were read.")
    elif d["with_stage"] == 0:
        lines.append("No deal has a stage, so open deals cannot be told from closed ones. The stale-deal check was "
                     "not run. Fill in the stages (or tell me which pipeline the export left out) and run it again.")
    else:
        lines.append("%d open, %d closed. Stale (no activity for %d days or more): %d. Open with no activity date "
                     "(not counted as stale): %d." % (d["open"], d["closed"], args.stale_days, d["stale"],
                                                       d["unknown_activity"]))
        if d["with_stage"] < d["total"]:
            lines.append("%d deal(s) have no stage and were not judged." % (d["total"] - d["with_stage"]))
    lines += ["", "Nothing was deleted, merged or edited. Every change waits for a yes, batch by batch."]
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return "\n".join(lines)


# ---------- applying one batch ----------
def log_rows(out, rows):
    path = os.path.join(out, "change-log.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["time", "batch", "object", "record_id", "action", "field", "before", "after", "result"])
        if new:
            w.writeheader()
        for r in rows:
            w.writerow(r)


def apply_batch(args):
    out = args.out_dir
    path = os.path.join(out, "proposals.csv")
    if not os.path.exists(path):
        die("No proposals.csv in %s. Run the check first." % out)
    rows = [r for r in csv.DictReader(open(path, newline="", encoding="utf-8")) if r["batch"] == str(args.batch)]
    if not rows:
        print("Batch %s has nothing in it. Nothing to do." % args.batch)
        return
    is_merge = rows[0]["kind"] == "merge duplicates"
    print("Batch %s: %d %s." % (args.batch, len(rows), rows[0]["kind"]))
    if is_merge:
        print("Merges cannot be undone in HubSpot. The kept record's values win; where it has none, the other's "
              "are used.")
    if not args.apply:
        for r in rows:
            if is_merge:
                print("  would merge %s into %s (%s)" % (r["record_id"], r["proposed"], r["reason"]))
            else:
                print("  would set %s %s %s: %r -> %r" % (r["object"], r["record_id"], r["field"], r["current"], r["proposed"]))
        print("DRY RUN: nothing was sent. Re-run with --apply only after the owner says yes to this batch.")
        return
    if any(r["source"] != "hubspot" for r in rows):
        die("These proposals came from a file export, not HubSpot. Apply them by import or by hand; this script "
            "only writes to HubSpot.")
    if is_merge and not args.confirm_merge:
        die("Merges cannot be undone. Re-run with --confirm-merge only after the owner has said yes to merging, "
            "knowing that.")
    token()
    now = lambda: datetime.now(SGT).strftime("%Y-%m-%d %H:%M:%S+08:00")
    logged = []
    objs = {}
    for r in rows:
        objs.setdefault(r["object"] + "s", []).append(r)
    for obj, rs in objs.items():
        if is_merge:
            for r in rs:
                ids = [r["proposed"], r["record_id"]]
                st, data = call("POST", BATCH_READ.format(obj=obj), {"properties": ["email"],
                                                                     "inputs": [{"id": i} for i in ids]})
                found = {str(x.get("id")) for x in data.get("results", [])} if st in (200, 207) else set()
                if set(ids) - found:
                    logged.append(dict(time=now(), batch=args.batch, object=obj, record_id=r["record_id"], action="merge",
                                       field="", before="", after=r["proposed"],
                                       result="skipped: record %s no longer found" % ",".join(sorted(set(ids) - found))))
                    continue
                st, data = call("POST", MERGE.format(obj=obj), {"primaryObjectId": r["proposed"],
                                                                "objectIdToMerge": r["record_id"]})
                logged.append(dict(time=now(), batch=args.batch, object=obj, record_id=r["record_id"], action="merge",
                                   field="", before="%s and %s" % (r["proposed"], r["record_id"]), after=r["proposed"],
                                   result="merged (cannot be undone)" if st == 200 else "failed: HTTP %s %s"
                                   % (st, data.get("message", ""))))
                if st != 200:
                    break
            continue
        fields = sorted({r["field"] for r in rs})
        for i in range(0, len(rs), BATCH_LIMIT):
            chunk = rs[i:i + BATCH_LIMIT]
            st, data = call("POST", BATCH_READ.format(obj=obj), {"properties": fields,
                                                                 "inputs": [{"id": r["record_id"]} for r in chunk]})
            now_vals = {str(x.get("id")): x.get("properties", {}) for x in data.get("results", [])} if st in (200, 207) else {}
            send = []
            for r in chunk:
                cur = (now_vals.get(r["record_id"], {}) or {}).get(r["field"])
                if r["record_id"] not in now_vals:
                    logged.append(dict(time=now(), batch=args.batch, object=obj, record_id=r["record_id"], action="edit",
                                       field=r["field"], before=r["current"], after=r["proposed"],
                                       result="skipped: record not found"))
                elif (cur or "") != r["current"]:
                    logged.append(dict(time=now(), batch=args.batch, object=obj, record_id=r["record_id"], action="edit",
                                       field=r["field"], before=r["current"], after=r["proposed"],
                                       result="skipped: changed since the check (now %r)" % (cur or "")))
                else:
                    send.append(r)
            if not send:
                continue
            inputs = {}
            for r in send:
                inputs.setdefault(r["record_id"], {})[r["field"]] = r["proposed"]
            st, data = call("POST", BATCH_UPDATE.format(obj=obj),
                            {"inputs": [{"id": k, "properties": v} for k, v in inputs.items()]})
            for r in send:
                logged.append(dict(time=now(), batch=args.batch, object=obj, record_id=r["record_id"], action="edit",
                                   field=r["field"], before=r["current"], after=r["proposed"],
                                   result="updated" if st in (200, 207) else "failed: HTTP %s %s" % (st, data.get("message", ""))))
    log_rows(out, logged)
    ok = sum(1 for x in logged if x["result"].startswith(("updated", "merged")))
    print("Done: %d of %d applied. Every line, with before and after, is in %s."
          % (ok, len(rows), os.path.join(out, "change-log.csv")))
    for x in logged:
        if not x["result"].startswith(("updated", "merged")):
            print("  %s %s: %s" % (x["object"], x["record_id"], x["result"]))


def main():
    ap = argparse.ArgumentParser(description="CRM hygiene check (read only unless --apply).")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--contacts", help="contacts export (CSV)")
    src.add_argument("--hubspot", action="store_true", help="read HubSpot with HUBSPOT_ACCESS_TOKEN")
    src.add_argument("--fixtures", help="folder with contacts.json and deals.json shaped like HubSpot's search results")
    ap.add_argument("--deals", help="deals export (CSV), with --contacts")
    ap.add_argument("--out-dir", default="crm-check")
    ap.add_argument("--required", default="email,phone")
    ap.add_argument("--stale-days", type=int, default=30)
    ap.add_argument("--closed-stages", default="closedwon,closedlost,closed won,closed lost")
    ap.add_argument("--default-owner", default="")
    ap.add_argument("--today", default="")
    ap.add_argument("--batch", type=int)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--confirm-merge", action="store_true")
    args = ap.parse_args()

    if args.batch is not None:
        return apply_batch(args)
    if args.apply:
        die("--apply needs --batch N: one batch at a time, each after its own yes.")
    cut = False
    if args.contacts:
        contacts, ccols = read_csv(args.contacts, "contacts")
        deals, dcols = read_csv(args.deals, "deals") if args.deals else ([], {})
        source, args.source_label = "file", os.path.basename(args.contacts) + (
            " and " + os.path.basename(args.deals) if args.deals else "")
    elif args.fixtures:
        cj = json.load(open(os.path.join(args.fixtures, "contacts.json")))
        dj = json.load(open(os.path.join(args.fixtures, "deals.json"))) if os.path.exists(
            os.path.join(args.fixtures, "deals.json")) else {"results": []}
        contacts, ccols = from_api_results(cj["results"], "contacts")
        deals, dcols = from_api_results(dj["results"], "deals")
        source, args.source_label = "hubspot", "HubSpot fixtures (no account)"
    elif args.hubspot:
        cres, cut1 = read_hubspot("contacts", CONTACT_PROPS)
        dres, cut2 = read_hubspot("deals", DEAL_PROPS)
        contacts, ccols = from_api_results(cres, "contacts")
        deals, dcols = from_api_results(dres, "deals")
        cut = cut1 or cut2
        source, args.source_label = "hubspot", "HubSpot (read only)"
    else:
        die(__doc__)
    if not contacts and not deals:
        die("Nothing to check: the file or account returned no records.", 1)
    P, L, stats = check(contacts, deals, ccols, dcols, args, source)
    print(write_outputs(args.out_dir, P, L, stats, source, args, cut))
    print("\nFiles: %s" % ", ".join(os.path.join(args.out_dir, f) for f in ("proposals.csv", "look-first.csv", "summary.md")))


if __name__ == "__main__":
    main()
