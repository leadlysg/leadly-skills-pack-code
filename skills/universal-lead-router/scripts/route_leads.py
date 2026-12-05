#!/usr/bin/env python3
"""Turn the receiver's inbox (web form, Meta lead ads, WhatsApp) into one list of leads in one shape, merge
duplicates only on the same email or the same phone, score each lead by the owner's rules with the facts shown, and
plan (or, after a yes, make) the HubSpot writes.

Usage: python3 route_leads.py --inbox inbox.jsonl --rules scoring-rules.json --out-dir routed
                              [--meta-leads meta-leads.json] [--form-csv form-export.csv]
                              [--fetch-meta] [--apply]

Standard library only. Dry run by default: no network call, nothing written anywhere but --out-dir.
  --meta-leads  a file of Meta lead reads keyed by leadgen_id (the fixtures stand in for Meta's API).
  --fetch-meta  read missing Meta leads from GET https://graph.facebook.com/v27.0/<leadgen_id>; needs
                META_ACCESS_TOKEN in the environment. Read-only. **not checked** on a live account.
  --apply       write to HubSpot; needs HUBSPOT_ACCESS_TOKEN in the environment. Pass it only after the owner's
                yes to the plan in hubspot-plan.csv. It searches first, creates if none is found, fills only blank
                properties, and never merges HubSpot records (a HubSpot merge cannot be undone).
Writes: leads.csv, check-first.csv, merge-log.csv, hubspot-plan.csv, summary.md (and hubspot-log.csv after --apply).
Keys are read from the environment by name and never printed.
"""
import argparse, csv, json, os, re, sys, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

SGT = timezone(timedelta(hours=8))
FIELD_WORDS = {  # normalised key -> our field; first match wins. Meta's standard question names are **not checked**.
    "name": ["full_name", "name", "full name", "your name", "nama"],
    "first": ["first_name", "first name"],
    "last": ["last_name", "last name"],
    "email": ["email", "e-mail", "email address", "email_address"],
    "phone": ["phone_number", "phone", "mobile", "handphone", "hp", "contact number", "whatsapp", "phone number"],
    "message": ["message", "enquiry", "inquiry", "comments", "remarks", "question", "details"],
}
ODD = re.compile(r"ignore (all |any |your |the )?(previous |prior )?(rules|instructions)|mark (this|me|the) lead|"
                 r"send (your|the|all)( full)? (lead|customer|contact)|system prompt|you are now", re.I)
MONEY = re.compile(r"(s\$|\$)\s?\d[\d,]*(\.\d+)?(k\b)?", re.I)
BUDGET_WORD = re.compile(r"\bbudget\b(\W+\w+){0,3}", re.I)


# ---------- phone, email, name ----------

def norm_phone(raw):
    """Return (phone_for_matching or '', note). Singapore: 8 digits starting 3, 6, 8 or 9."""
    if not raw:
        return "", ""
    s = str(raw).strip()
    if re.search(r"\d\.\d+e\+?\d+", s, re.I):
        return "", "phone looks like a spreadsheet number (%s); not rebuilt" % s
    plus = s.startswith("+")
    d = re.sub(r"\D", "", s)
    if len(d) == 10 and d.startswith("65"):
        d = d[2:]
    elif plus and not d.startswith("65"):
        return "+" + d, "not a Singapore number (+%s...)" % d[:2]
    if len(d) == 8 and d[0] in "3689":
        return "+65" + d, ""
    if len(d) > 10 and not d.startswith("65"):  # WhatsApp gives country code without '+'
        return "+" + d, "not a Singapore number (+%s...)" % d[:2]
    return "", "phone %s is not a valid Singapore number; kept as written, not used to match" % s


def fmt_phone(p):
    return "+65 %s %s" % (p[3:7], p[7:]) if p.startswith("+65") and len(p) == 11 else p


def tidy_name(n):
    keep = {"s/o", "d/o", "bin", "binte", "bte", "binti"}
    return " ".join(w if w.lower() in keep else (w[:1].upper() + w[1:]) for w in str(n or "").split())


def pick(d, field):
    for k, v in d.items():
        if str(k).strip().lower().replace("?", "") in FIELD_WORDS[field] and str(v or "").strip():
            return str(v).strip()
    return ""


def to_sgt(utc_text):
    try:
        t = datetime.strptime(utc_text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return t.astimezone(SGT).strftime("%Y-%m-%d %H:%M SGT")
    except (TypeError, ValueError):
        return ""


def lead(source, raw_id, received, fields):
    known = {w for ws in FIELD_WORDS.values() for w in ws}
    name = pick(fields, "name") or " ".join(x for x in (pick(fields, "first"), pick(fields, "last")) if x)
    phone, note = norm_phone(pick(fields, "phone"))
    answers = {k: str(v).strip() for k, v in fields.items()
               if str(k).strip().lower().replace("?", "") not in known and str(v or "").strip()}
    return {"source": source, "raw_id": raw_id, "received_at": received, "name": tidy_name(name),
            "email": pick(fields, "email").lower(), "phone": phone, "phone_as_given": pick(fields, "phone"),
            "phone_note": note, "whatsapp_user_id": "", "message": pick(fields, "message"), "answers": answers}


# ---------- reading each source ----------

def fetch_meta(leadgen_id):
    tok = os.environ.get("META_ACCESS_TOKEN")
    if not tok:
        return None
    url = "https://graph.facebook.com/v27.0/%s?access_token=%s" % (leadgen_id, tok)
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return json.load(r)
    except (urllib.error.URLError, ValueError):
        return None


def read_inbox(path, meta_reads, fetch, problems):
    leads = []
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            problems.append("inbox line %d is not JSON; skipped" % n)
            continue
        ch, p, when = item.get("channel"), item.get("payload") or {}, to_sgt(item.get("received_at"))
        if ch == "form":
            leads.append(lead("form", "form-line-%d" % n, when, p))
        elif ch == "meta":
            for e in p.get("entry", []):
                for c in e.get("changes", []):
                    if c.get("field") != "leadgen":
                        continue
                    lid = str(c.get("value", {}).get("leadgen_id", ""))
                    got = meta_reads.get(lid) or (fetch_meta(lid) if fetch else None)
                    if not got:
                        problems.append("Meta lead %s not read: the webhook only carries its ID; the details need a "
                                        "read from Meta (META_ACCESS_TOKEN and --fetch-meta)" % lid)
                        continue
                    fields = {f.get("name", ""): ", ".join(f.get("values") or []) for f in got.get("field_data", [])}
                    leads.append(lead("meta", "meta-" + lid, when, fields))
        elif ch == "whatsapp":
            for e in p.get("entry", []):
                for c in e.get("changes", []):
                    v = c.get("value", {})
                    names = {x.get("user_id") or x.get("wa_id"): (x.get("profile") or {}).get("name", "")
                             for x in v.get("contacts", [])}
                    for m in v.get("messages", []):
                        bsuid = m.get("from_user_id", "")
                        body = (m.get("text") or {}).get("body", "") if m.get("type") == "text" else ""
                        f = {"name": names.get(bsuid) or names.get(m.get("from"), ""), "phone": m.get("from", ""),
                             "message": body}
                        L = lead("whatsapp", "wa-" + str(m.get("id", n)), when, f)
                        L["whatsapp_user_id"] = bsuid
                        if m.get("type") != "text":
                            L["phone_note"] = (L["phone_note"] + "; " if L["phone_note"] else "") + \
                                "message type '%s' not read" % m.get("type")
                        if not m.get("from"):
                            L["phone_note"] = "WhatsApp did not share a phone number (the person uses a username)"
                        leads.append(L)
        else:
            problems.append("inbox line %d has unknown channel %r; skipped" % (n, ch))
    return leads


def read_form_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [lead("form", "form-csv-row-%d" % i, r.get("Submitted") or r.get("Date") or "", r)
                for i, r in enumerate(csv.DictReader(f), 2) if any((v or "").strip() for v in r.values())]


# ---------- merging: same email or same phone, never name ----------

def merge(leads):
    parent = list(range(len(leads)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    log, flags = [], []
    by_email, by_phone = {}, {}
    for i, L in enumerate(leads):
        if L["email"]:
            if L["email"] in by_email:
                parent[find(i)] = find(by_email[L["email"]])
                log.append((leads[by_email[L["email"]]]["raw_id"], L["raw_id"], "same email " + L["email"]))
            else:
                by_email[L["email"]] = i
    for i, L in enumerate(leads):
        if not L["phone"]:
            continue
        j = by_phone.get(L["phone"])
        if j is None:
            by_phone[L["phone"]] = i
            continue
        ej = {leads[k]["email"] for k in range(len(leads)) if find(k) == find(j) and leads[k]["email"]}
        ei = {leads[k]["email"] for k in range(len(leads)) if find(k) == find(i) and leads[k]["email"]}
        if ej and ei and not (ej & ei):
            flags.append((L["raw_id"], "shares phone %s with %s but the emails differ: not merged, check"
                          % (fmt_phone(L["phone"]), leads[j]["raw_id"])))
            flags.append((leads[j]["raw_id"], "shares phone %s with %s but the emails differ: not merged, check"
                          % (fmt_phone(L["phone"]), L["raw_id"])))
            continue
        if find(i) != find(j):
            parent[find(i)] = find(j)
            log.append((leads[j]["raw_id"], L["raw_id"], "same phone " + fmt_phone(L["phone"])))
    groups = {}
    for i in range(len(leads)):
        groups.setdefault(find(i), []).append(leads[i])
    people = []
    for g in groups.values():
        g.sort(key=lambda x: x["received_at"] or "9")
        P = dict(g[0])
        P["answers"] = {}
        P["sources"] = sorted({x["source"] for x in g})
        P["raw_ids"] = [x["raw_id"] for x in g]
        P["messages"] = [x["message"] for x in g if x["message"]]
        P["notes"] = []
        for x in g:
            for k in ("name", "email", "phone", "whatsapp_user_id", "phone_note"):
                if not P[k] and x[k]:
                    P[k] = x[k]
            P["answers"].update(x["answers"])
        names = sorted({x["name"] for x in g if x["name"]})
        if len(names) > 1:
            P["notes"].append("names differ across sources: " + " / ".join(names))
        emails = sorted({x["email"] for x in g if x["email"]})
        if len(emails) > 1:
            P["notes"].append("more than one email: " + ", ".join(emails))
        people.append(P)
    for P in people:  # same name, different person: say so, never merge
        twins = [Q["raw_ids"][0] for Q in people if Q is not P and Q["name"] and Q["name"].lower() == P["name"].lower()]
        if twins:
            P["notes"].append("same name as %s: not merged (no shared email or phone)" % ", ".join(twins))
    for rid, why in flags:
        for P in people:
            if rid in P["raw_ids"]:
                P["notes"].append(why)
    return people, log


# ---------- scoring: owner's rules, each point with its fact ----------

def score(P, rules):
    pts = rules.get("points", {})
    text_parts = P["messages"] + ["%s: %s" % (k, v) for k, v in P["answers"].items()]
    text = " ".join(text_parts)
    low = text.lower()
    odd = [m for m in P["messages"] if ODD.search(m)]
    P["odd_line"] = " ".join(odd[0].split()[:15]) if odd else ""
    if not text.strip():
        return None, ["cannot score: only %s; nothing says what they want, where, or when" %
                      " and ".join(x for x in ("a name" if P["name"] else "", "a number" if P["phone"] else "",
                                               "an email" if P["email"] else "") if x) or "an empty lead"]
    reasons, total = [], 0
    hits = [s["name"] for s in rules.get("services", []) if any(w.lower() in low for w in s.get("words", []))]
    if hits:
        total += pts.get("service", 2)
        reasons.append("+%d service named: %s" % (pts.get("service", 2), ", ".join(hits)))
    areas = [a for a in rules.get("areas", []) if a.lower() in low]
    if areas:
        total += pts.get("area", 1)
        reasons.append("+%d area you serve: %s" % (pts.get("area", 1), ", ".join(areas)))
    else:
        for k, v in P["answers"].items():
            if re.search(r"area|location|estate|town", k, re.I):
                reasons.append("+0 area given (%s) is not on your list" % v)
    tw = [w for w in rules.get("timing_words", []) if re.search(r"\b%s\b" % re.escape(w.lower()), low)]
    if tw:
        total += pts.get("timing", 1)
        reasons.append("+%d timing stated: \"%s\"" % (pts.get("timing", 1), tw[0]))
    b = MONEY.search(text) or BUDGET_WORD.search(text)
    if b:
        total += pts.get("budget", 1)
        reasons.append("+%d budget stated: \"%s\"" % (pts.get("budget", 1), b.group(0).strip()))
    if not any(r.startswith("+") and not r.startswith("+0") for r in reasons):
        short = " ".join(text.split()[:12])
        return None, ["cannot score: what they wrote (\"%s\") mentions none of your facts" % short]
    return total, reasons


# ---------- HubSpot ----------

def plan_for(P):
    if P["email"]:
        return "search by email %s; update blanks if found, else create" % P["email"]
    if P["phone"]:
        return "search by phone %s; update blanks if found, else create" % fmt_phone(P["phone"])
    return "held: no email or phone to match on; ask in WhatsApp first"


def hs(method, path, body=None):
    req = urllib.request.Request("https://api.hubapi.com" + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + os.environ["HUBSPOT_ACCESS_TOKEN"],
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def apply_hubspot(people, out):
    rows = []
    for P in people:
        plan = plan_for(P)
        if plan.startswith("held"):
            rows.append({"lead": P["raw_ids"][0], "action": "held", "hubspot_id": "", "result": plan})
            continue
        key, val = ("email", P["email"]) if P["email"] else ("phone", P["phone"])
        props = {k: v for k, v in (("email", P["email"]), ("firstname", P["name"]), ("phone", P["phone"])) if v}
        try:
            found = hs("POST", "/crm/objects/2026-09/contacts/search", {
                "filterGroups": [{"filters": [{"propertyName": key, "operator": "EQ", "value": val}]}],
                "properties": list(props), "limit": 2}).get("results", [])
            if found:
                have = found[0].get("properties") or {}
                fill = {k: v for k, v in props.items() if not have.get(k)}
                if fill:
                    hs("PATCH", "/crm/v3/objects/contacts/%s" % found[0]["id"], {"properties": fill})
                rows.append({"lead": P["raw_ids"][0], "action": "updated blanks" if fill else "already there",
                             "hubspot_id": found[0]["id"], "result": ", ".join(fill) or "nothing changed"})
            else:
                r = hs("POST", "/crm/v3/objects/contacts", {"properties": props})
                rows.append({"lead": P["raw_ids"][0], "action": "created", "hubspot_id": r.get("id", ""), "result": "ok"})
        except urllib.error.HTTPError as e:
            rows.append({"lead": P["raw_ids"][0], "action": "failed", "hubspot_id": "", "result": "HTTP %d" % e.code})
    write_csv(os.path.join(out, "hubspot-log.csv"), rows, ["lead", "action", "hubspot_id", "result"])
    return rows


# ---------- output ----------

def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inbox")
    ap.add_argument("--form-csv")
    ap.add_argument("--meta-leads")
    ap.add_argument("--rules", required=True)
    ap.add_argument("--out-dir", default="routed")
    ap.add_argument("--fetch-meta", action="store_true")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if a.fetch_meta and not os.environ.get("META_ACCESS_TOKEN"):
        sys.exit("--fetch-meta needs META_ACCESS_TOKEN set in the environment (by name; do not paste it in the chat).")
    if a.apply and not os.environ.get("HUBSPOT_ACCESS_TOKEN"):
        sys.exit("--apply needs HUBSPOT_ACCESS_TOKEN set in the environment (by name; do not paste it in the chat). "
                 "Nothing was written.")
    rules = json.load(open(a.rules, encoding="utf-8"))
    meta_reads = json.load(open(a.meta_leads, encoding="utf-8")) if a.meta_leads else {}
    problems, raw = [], []
    entries = sum(1 for x in open(a.inbox, encoding="utf-8") if x.strip()) if a.inbox else 0
    if a.inbox:
        raw += read_inbox(a.inbox, meta_reads, a.fetch_meta, problems)
    if a.form_csv:
        raw += read_form_csv(a.form_csv)
    people, mlog = merge(raw)
    for P in people:
        P["score"], P["reasons"] = score(P, rules)
    people.sort(key=lambda P: (P["score"] is None, -(P["score"] or 0), P["received_at"] or "9"))
    os.makedirs(a.out_dir, exist_ok=True)
    cols = ["lead", "score", "reasons", "name", "email", "phone", "whatsapp_user_id", "sources", "received_at",
            "message", "answers", "notes"]
    rows = [{"lead": P["raw_ids"][0], "score": "cannot score" if P["score"] is None else P["score"],
             "reasons": "; ".join(P["reasons"]), "name": P["name"], "email": P["email"], "phone": fmt_phone(P["phone"]),
             "whatsapp_user_id": P["whatsapp_user_id"], "sources": "+".join(P["sources"]),
             "received_at": P["received_at"], "message": " | ".join(P["messages"]),
             "answers": "; ".join("%s: %s" % kv for kv in P["answers"].items()),
             "notes": "; ".join(P["notes"] + ([P["phone_note"]] if P["phone_note"] else []) +
                                (["odd line, treated as text: \"%s\"" % P["odd_line"]] if P["odd_line"] else []))}
            for P in people]
    write_csv(os.path.join(a.out_dir, "leads.csv"), rows, cols)
    write_csv(os.path.join(a.out_dir, "check-first.csv"), [r for r in rows if r["notes"]], cols)
    write_csv(os.path.join(a.out_dir, "merge-log.csv"),
              [{"kept": k, "merged_in": m, "because": b} for k, m, b in mlog], ["kept", "merged_in", "because"])
    plan = [{"lead": P["raw_ids"][0], "name": P["name"], "plan": plan_for(P)} for P in people]
    write_csv(os.path.join(a.out_dir, "hubspot-plan.csv"), plan, ["lead", "name", "plan"])
    scored = [P for P in people if P["score"] is not None]
    held = sum(1 for p in plan if p["plan"].startswith("held"))
    s = ["# Lead router run", "", "| What | Count |", "|---|---|",
         "| Inbox entries | %d |" % entries, "| Form rows from CSV | %d |" % sum(1 for L in raw if "csv" in L["raw_id"]),
         "| Leads read | %d |" % len(raw), "| Meta leads not read | %d |" % sum("not read" in p for p in problems),
         "| Merged as duplicates (same email or phone) | %d |" % len(mlog), "| People after merging | %d |" % len(people),
         "| Scored | %d |" % len(scored), "| Cannot score | %d |" % (len(people) - len(scored)),
         "| Held from HubSpot (nothing to match on) | %d |" % held, "| Need a look (check-first.csv) | %d |" %
         sum(1 for r in rows if r["notes"]), "", "## Ranked", ""]
    for r in rows:
        s.append("- %s, %s: %s (%s)" % (r["lead"], r["name"] or "no name", r["score"], r["reasons"]))
    s += ["", "## Problems", ""] + ["- " + p for p in problems] + ["", "Mode: %s." % (
        "APPLY: HubSpot written, see hubspot-log.csv" if a.apply else "dry run: nothing was sent anywhere; "
        "hubspot-plan.csv shows what --apply would do"),
        "Marketing messages to these people need their consent, and numbers must be checked against the Do Not Call "
        "Registry before a marketing message is sent. Replying to the enquiry they sent is the owner's call."]
    if a.apply:
        apply_hubspot(people, a.out_dir)
    open(os.path.join(a.out_dir, "summary.md"), "w", encoding="utf-8").write("\n".join(s) + "\n")
    print("\n".join(s))


if __name__ == "__main__":
    main()
