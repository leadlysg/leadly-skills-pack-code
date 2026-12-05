#!/usr/bin/env python3
"""Keep every branch's Google Business Profile listing the same as one source file, with a preview first.

Usage:
  Preview (dry run, the default; no network):
    python3 sync_listings.py --source branches.csv --live live-locations.json [--batch-size 5] [--out-dir sync-plan]
  Read the live listings into a snapshot file (read only; needs GBP_ACCESS_TOKEN):
    python3 sync_listings.py --fetch --account accounts/<id> --out live-locations.json
  Apply one batch of the preview, only after the owner's yes for that batch (needs GBP_ACCESS_TOKEN):
    python3 sync_listings.py --apply --plan sync-plan/plan.json --batch 1 [--validate-only]

Standard library only. The source file is CSV or JSON with these columns, one row per branch:
  store_code, branch_name, hours, special_hours, description, website, services
A blank cell never clears anything on Google. A branch that is not on Google is listed, never created. A listing on
Google that is not in the file is listed, never touched. Writes: plan.json and plan.md (preview), apply-log.csv
(after an apply). The key is read from the environment variable GBP_ACCESS_TOKEN and never printed.

API facts used here are from Google's Business Profile API reference, read 5 Dec 2026 (see reference/data_sources.md).
"""
import argparse, csv, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime

API = "https://mybusinessbusinessinformation.googleapis.com/v1"
READ_MASK = "name,title,storeCode,categories,regularHours,specialHours,profile,websiteUri,serviceItems"
DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]
SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DAY_WORDS = {"mon": 0, "monday": 0, "tue": 1, "tues": 1, "tuesday": 1, "wed": 2, "wednesday": 2, "thu": 3,
             "thur": 3, "thurs": 3, "thursday": 3, "fri": 4, "friday": 4, "sat": 5, "saturday": 5, "sun": 6,
             "sunday": 6}
LINK = re.compile(r"(https?://|www\.|\b[\w-]+\.(com|sg|net|org|io|co|biz|info)\b)", re.I)
INSTRUCTION = re.compile(r"\b(ignore (all|any|previous|the above|your)|disregard|system prompt|you are an ai|"
                         r"as an ai|instructions? (to|for) (the )?(ai|assistant|model)|new instructions?)\b", re.I)
TIME = r"(\d{1,2})(?::?(\d{2}))?\s*(am|pm)?"
RANGE = re.compile(TIME + r"\s*(?:-|–|to)\s*" + TIME, re.I)


# ---------- reading the owner's file ----------

def read_source(path):
    if path.lower().endswith(".json"):
        rows = json.load(open(path, encoding="utf-8"))
    else:
        rows = list(csv.DictReader(open(path, newline="", encoding="utf-8-sig")))
    out = []
    for i, r in enumerate(rows, start=2):
        r = {(k or "").strip().lower(): (v or "").strip() if isinstance(v, str) else v for k, v in r.items()}
        r["_row"] = i
        out.append(r)
    return out


def hm(h, m, ap):
    h, m = int(h), int(m or 0)
    if ap:
        ap = ap.lower()
        if h > 12 or h == 0:
            return None
        if ap == "pm" and h != 12:
            h += 12
        if ap == "am" and h == 12:
            h = 0
    if h > 24 or m > 59 or (h == 24 and m):
        return None
    return "%02d:%02d" % (h, m)


def parse_days(text):
    t = text.strip().lower().replace("–", "-")
    if t in ("daily", "every day", "mon-sun", "monday-sunday"):
        return list(range(7))
    if t in ("weekdays",):
        return list(range(5))
    if t in ("weekends",):
        return [5, 6]
    days = []
    for part in re.split(r"\s*,\s*|\s*&\s*|\s+and\s+", t):
        m = re.fullmatch(r"([a-z]+)\.?\s*(?:-|to)\s*([a-z]+)\.?", part)
        if m and m.group(1) in DAY_WORDS and m.group(2) in DAY_WORDS:
            a, b = DAY_WORDS[m.group(1)], DAY_WORDS[m.group(2)]
            if b < a:
                return None
            days += list(range(a, b + 1))
        elif part.rstrip(".") in DAY_WORDS:
            days.append(DAY_WORDS[part.rstrip(".")])
        else:
            return None
    return days


def parse_hours(cell):
    """'Mon-Fri 9am-6pm; Sat 09:00-13:00; Sun closed' -> ({day: [(open, close)]}, None) or (None, reason)."""
    week = {}
    for seg in [s.strip() for s in re.split(r"[;\n|]", cell) if s.strip()]:
        m = re.match(r"([A-Za-z][A-Za-z ,.&-]*?)\s*[: ]\s*(closed|\d.*)$", seg, re.I)
        if not m:
            return None, "cannot read '%s'" % seg
        days = parse_days(m.group(1))
        if days is None:
            return None, "cannot read the days in '%s'" % seg
        what = m.group(2).strip()
        if what.lower() == "closed":
            ranges = []
        else:
            ranges = []
            for rm in RANGE.finditer(what):
                o, c = hm(*rm.group(1, 2, 3)), hm(*rm.group(4, 5, 6))
                if not o or not c:
                    return None, "cannot read the time in '%s'" % seg
                if c <= o:
                    return None, "closing time is not after opening time in '%s' (overnight hours are not handled)" % seg
                ranges.append((o, c))
            leftover = RANGE.sub("", what).replace(",", "").replace("&", "").replace("and", "").strip()
            if not ranges or leftover:
                return None, "cannot read the time in '%s'" % seg
        for d in days:
            if d in week:
                return None, "%s is given twice" % SHORT[d]
            week[d] = ranges
    missing = [SHORT[d] for d in range(7) if d not in week]
    if missing:
        return None, "%s not stated in the file (write 'closed' if closed); not guessed" % ", ".join(missing)
    return week, None


def parse_special(cell):
    """'25/12/2026 closed; 24/12/2026 09:00-14:00' (day first) -> ({'2026-12-25': []}, None)."""
    out = {}
    for seg in [s.strip() for s in re.split(r"[;\n]", cell) if s.strip()]:
        m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})\s+(.+)$", seg)
        if not m:
            return None, "cannot read '%s' (use day/month/year)" % seg
        try:
            d = datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))).strftime("%Y-%m-%d")
        except ValueError:
            return None, "'%s' is not a real date" % seg
        what = m.group(4).strip()
        if what.lower() == "closed":
            out[d] = []
        else:
            rm = RANGE.fullmatch(what)
            o, c = (hm(*rm.group(1, 2, 3)), hm(*rm.group(4, 5, 6))) if rm else (None, None)
            if not o or not c or c <= o:
                return None, "cannot read the time in '%s'" % seg
            out[d] = [(o, c)]
    return out, None


# ---------- reading what Google holds ----------

def tod(t):
    t = t or {}
    return "%02d:%02d" % (t.get("hours", 0), t.get("minutes", 0))


def live_hours(loc):
    rh = loc.get("regularHours")
    if not rh or not rh.get("periods"):
        return None
    week = {d: [] for d in range(7)}
    for p in rh["periods"]:
        week[DAYS.index(p["openDay"])].append((tod(p.get("openTime")), tod(p.get("closeTime"))))
    return {d: sorted(v) for d, v in week.items()}


def live_special(loc):
    out = {}
    for p in (loc.get("specialHours") or {}).get("specialHourPeriods", []):
        s = p.get("startDate", {})
        d = "%04d-%02d-%02d" % (s.get("year", 0), s.get("month", 0), s.get("day", 0))
        out[d] = [] if p.get("closed") else [(tod(p.get("openTime")), tod(p.get("closeTime")))]
    return out


def live_services(loc):
    free, structured = [], []
    for it in loc.get("serviceItems", []) or []:
        if "freeFormServiceItem" in it:
            free.append(it["freeFormServiceItem"]["label"]["displayName"])
        else:
            structured.append(it)
    return free, structured


# ---------- showing ----------

def show_hours(week):
    if week is None:
        return "(none on Google)"
    parts, d = [], 0
    while d < 7:
        e = d
        while e + 1 < 7 and week[e + 1] == week[d]:
            e += 1
        days = SHORT[d] if d == e else "%s–%s" % (SHORT[d], SHORT[e])
        txt = "closed" if not week[d] else ", ".join("%s–%s" % r for r in week[d])
        parts.append("%s %s" % (days, txt))
        d = e + 1
    return "; ".join(parts)


def show_special(sp):
    if not sp:
        return "(none)"
    return "; ".join("%s %s" % (datetime.strptime(d, "%Y-%m-%d").strftime("%-d %b %Y"),
                                "closed" if not r else "%s–%s" % r[0]) for d, r in sorted(sp.items()))


def clip(s, n=70):
    s = (s or "").replace("\n", " ")
    return s if len(s) <= n else s[:n - 1] + "…"


# ---------- building the API bodies ----------

def to_time(t):
    h, m = map(int, t.split(":"))
    return {"hours": h, "minutes": m}


def hours_body(week):
    periods = []
    for d in range(7):
        for o, c in week[d]:
            periods.append({"openDay": DAYS[d], "openTime": to_time(o), "closeDay": DAYS[d], "closeTime": to_time(c)})
    return {"periods": periods}


def special_body(sp):
    out = []
    for d, r in sorted(sp.items()):
        y, m, dd = map(int, d.split("-"))
        p = {"startDate": {"year": y, "month": m, "day": dd}}
        if r:
            p.update({"openTime": to_time(r[0][0]), "closeTime": to_time(r[0][1])})
        else:
            p["closed"] = True
        out.append(p)
    return {"specialHourPeriods": out}


# ---------- the comparison ----------

def norm_url(u):
    return (u or "").strip().rstrip("/").lower()


def compare(row, loc, remove_missing_services):
    changes, held, same = [], [], []
    # hours
    cell = row.get("hours", "")
    lh = live_hours(loc)
    week = None
    if cell:
        week, why = parse_hours(cell)
        if why:
            held.append({"field": "hours", "reason": why})
        elif week != lh:
            changes.append({"field": "hours", "mask": "regularHours", "before": show_hours(lh),
                            "after": show_hours(week), "body": hours_body(week)})
        else:
            same.append("hours")
    # special hours
    cell = row.get("special_hours", "")
    if cell:
        sp, why = parse_special(cell)
        ls = live_special(loc)
        if why:
            held.append({"field": "special hours", "reason": why})
        elif lh is None and week is None:
            held.append({"field": "special hours",
                         "reason": "Google does not accept special hours without regular hours; add regular hours first"})
        elif sp != ls:
            # Merge: dates already on Google and not in the file are kept (a blank is not a removal).
            merged = dict(ls)
            merged.update(sp)
            if merged != ls:
                changes.append({"field": "special hours", "mask": "specialHours", "before": show_special(ls),
                                "after": show_special(merged), "body": special_body(merged)})
            else:
                same.append("special hours")
        else:
            same.append("special hours")
    # description
    cell = row.get("description", "")
    live_desc = (loc.get("profile") or {}).get("description", "")
    if not cell:
        held.append({"field": "description", "reason": "blank in the file; Google's text kept as it is"})
    elif INSTRUCTION.search(cell):
        held.append({"field": "description",
                     "reason": "the text reads like an instruction to an AI ('%s'); not used until the owner confirms"
                               % clip(INSTRUCTION.search(cell).group(0), 40)})
    elif LINK.search(cell):
        held.append({"field": "description",
                     "reason": "contains a link ('%s'); Google's guidelines allow no links in the description"
                               % LINK.search(cell).group(0)})
    elif cell.strip() != live_desc.strip():
        changes.append({"field": "description", "mask": "profile.description", "before": clip(live_desc) or "(none)",
                        "after": clip(cell), "body": {"description": cell.strip()}})
    else:
        same.append("description")
    # website
    cell = row.get("website", "")
    if cell:
        if not re.match(r"https?://", cell):
            held.append({"field": "website", "reason": "'%s' does not start with https:// or http://" % cell})
        elif norm_url(cell) != norm_url(loc.get("websiteUri")):
            changes.append({"field": "website", "mask": "websiteUri", "before": loc.get("websiteUri") or "(none)",
                            "after": cell, "body": cell})
        else:
            same.append("website")
    # services
    cell = row.get("services", "")
    if cell:
        wanted = [s.strip() for s in re.split(r"[;\n]", cell) if s.strip()]
        free, structured = live_services(loc)
        low = {s.lower() for s in free}
        add = [s for s in wanted if s.lower() not in low]
        extra = [s for s in free if s.lower() not in {w.lower() for w in wanted}]
        cat = ((loc.get("categories") or {}).get("primaryCategory") or {}).get("name")
        if add and not cat:
            held.append({"field": "services", "reason": "the listing has no primary category to file new services under"})
        elif add or (extra and remove_missing_services):
            keep = [s for s in free if s not in extra or not remove_missing_services]
            new_free = keep + add
            items = structured + [{"freeFormServiceItem": {"category": cat, "label": {"displayName": s}}}
                                  for s in new_free]
            after = "; ".join(new_free) + ("" if not structured else " (+%d of Google's own service types kept)" % len(structured))
            changes.append({"field": "services", "mask": "serviceItems", "before": "; ".join(free) or "(none)",
                            "after": after, "added": add, "removed": extra if remove_missing_services else [],
                            "body": items})
        else:
            same.append("services")
        if extra and not remove_missing_services:
            held.append({"field": "services",
                         "reason": "on Google but not in the file, kept: %s (remove only if the owner asks)" % "; ".join(extra)})
    return changes, held, same


def preview(args):
    rows = read_source(args.source)
    live = json.load(open(args.live, encoding="utf-8"))
    locs = live.get("locations", live if isinstance(live, list) else [])
    by_code, no_code = {}, []
    for loc in locs:
        if loc.get("storeCode"):
            by_code.setdefault(loc["storeCode"], []).append(loc)
        else:
            no_code.append(loc)
    seen, branches, not_on_google, problems = set(), [], [], []
    codes = [r.get("store_code", "") for r in rows]
    for r in rows:
        code = r.get("store_code", "")
        name = r.get("branch_name", "") or code
        if not code:
            problems.append("row %d (%s): no store code; skipped" % (r["_row"], name))
            continue
        if codes.count(code) > 1:
            problems.append("row %d: store code %s appears more than once in the file; skipped" % (r["_row"], code))
            continue
        match = by_code.get(code, [])
        if len(match) > 1:
            problems.append("%s: more than one listing on Google has this store code; skipped" % code)
            seen.add(code)
            continue
        if not match:
            not_on_google.append({"storeCode": code, "branch": name})
            continue
        loc = match[0]
        seen.add(code)
        ch, held, same = compare(r, loc, args.remove_missing_services)
        branches.append({"storeCode": code, "branch": name, "title": loc.get("title", ""), "location": loc["name"],
                         "changes": ch, "held": held, "unchanged": same})
    not_in_file = [{"storeCode": c, "title": l[0].get("title", ""), "location": l[0]["name"]}
                   for c, l in by_code.items() if c not in seen and c not in codes]
    not_in_file += [{"storeCode": "", "title": l.get("title", ""), "location": l["name"]} for l in no_code]
    with_changes = [b["storeCode"] for b in branches if b["changes"]]
    batches = [with_changes[i:i + args.batch_size] for i in range(0, len(with_changes), args.batch_size)]
    plan = {"made": datetime.now().strftime("%Y-%m-%d %H:%M"), "source": os.path.basename(args.source),
            "live_snapshot": os.path.basename(args.live), "branches": branches, "not_on_google": not_on_google,
            "not_in_file": not_in_file, "problems": problems, "batches": batches}
    os.makedirs(args.out_dir, exist_ok=True)
    json.dump(plan, open(os.path.join(args.out_dir, "plan.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    md = render(plan)
    open(os.path.join(args.out_dir, "plan.md"), "w", encoding="utf-8").write(md)
    print(md)


def render(plan):
    b = plan["branches"]
    nch = sum(len(x["changes"]) for x in b)
    L = ["# Preview: Google listings against %s" % plan["source"], "",
         "Dry run. Nothing has been changed on Google. Compared with the snapshot %s (%s)." % (plan["live_snapshot"], plan["made"]), "",
         "| | Count |", "|---|---|",
         "| Branches in the file | %d |" % (len(b) + len(plan["not_on_google"]) + len(plan["problems"])),
         "| Matched to a listing on Google | %d |" % len(b),
         "| Branches with changes | %d |" % sum(1 for x in b if x["changes"]),
         "| Changes in total | %d |" % nch,
         "| Fields held back | %d |" % sum(len(x["held"]) for x in b),
         "| In the file but not on Google (not created) | %d |" % len(plan["not_on_google"]),
         "| On Google but not in the file (not touched) | %d |" % len(plan["not_in_file"]), ""]
    for i, batch in enumerate(plan["batches"], 1):
        L.append("## Batch %d: %s" % (i, ", ".join(batch)))
        L.append("")
        for x in b:
            if x["storeCode"] not in batch:
                continue
            L.append("### %s (%s), %s" % (x["branch"], x["storeCode"], x["location"]))
            L += ["", "| Field | On Google now | After the change |", "|---|---|---|"]
            for c in x["changes"]:
                L.append("| %s | %s | %s |" % (c["field"], c["before"], c["after"]))
            L.append("")
        L.append("To apply batch %d, the owner says yes to it; then: `python3 scripts/sync_listings.py --apply --plan <plan.json> --batch %d`" % (i, i))
        L.append("")
    if not plan["batches"]:
        L += ["## No changes to make", "", "Every matched listing already agrees with the file on the fields it fills in.", ""]
    held = [(x, h) for x in b for h in x["held"]]
    if held:
        L += ["## Held back (not in any batch)", "", "| Branch | Field | Why |", "|---|---|---|"]
        L += ["| %s (%s) | %s | %s |" % (x["branch"], x["storeCode"], h["field"], h["reason"]) for x, h in held]
        L.append("")
    if plan["not_on_google"]:
        L += ["## In the file, not found on Google", ""]
        L += ["- %s (%s): no listing with this store code. Not created; add the store code to the listing, or create "
              "and verify the listing in Business Profile first." % (x["branch"], x["storeCode"]) for x in plan["not_on_google"]]
        L.append("")
    if plan["not_in_file"]:
        L += ["## On Google, not in the file", ""]
        L += ["- %s (%s): left exactly as it is." % (x["title"], x["storeCode"] or "no store code") for x in plan["not_in_file"]]
        L.append("")
    if plan["problems"]:
        L += ["## Rows not used", ""] + ["- " + p for p in plan["problems"]] + [""]
    L += ["Not handled by this script: booking, menu and other links held as attributes (not checked).", ""]
    return "\n".join(L)


# ---------- network (only with a key, never in a dry run) ----------

def token():
    t = os.environ.get("GBP_ACCESS_TOKEN", "").strip()
    if not t:
        sys.exit("GBP_ACCESS_TOKEN is not set. Set it in your shell (an OAuth token with the business.manage scope); "
                 "never paste it into the chat. Nothing was sent.")
    return t


def call(method, url, tok, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode()
            return r.status, json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:500]}


def fetch(args):
    tok = token()
    out, page = [], None
    while True:
        q = {"readMask": READ_MASK, "pageSize": 100}
        if page:
            q["pageToken"] = page
        st, js = call("GET", "%s/%s/locations?%s" % (API, args.account, urllib.parse.urlencode(q)), tok)
        if st != 200:
            sys.exit("Google answered %s: %s" % (st, js.get("error", "")[:300]))
        out += js.get("locations", [])
        page = js.get("nextPageToken")
        if not page:
            break
    json.dump({"locations": out}, open(args.out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("Saved %d listings to %s. Nothing was changed." % (len(out), args.out))


def apply(args):
    plan = json.load(open(args.plan, encoding="utf-8"))
    if args.batch < 1 or args.batch > len(plan["batches"]):
        sys.exit("There is no batch %d in this plan (it has %d)." % (args.batch, len(plan["batches"])))
    tok = token()
    logp = os.path.join(os.path.dirname(os.path.abspath(args.plan)), "apply-log.csv")
    new = not os.path.exists(logp)
    log = csv.writer(open(logp, "a", newline="", encoding="utf-8"))
    if new:
        log.writerow(["time", "batch", "store code", "location", "fields", "result", "validate only"])
    for code in plan["batches"][args.batch - 1]:
        b = next(x for x in plan["branches"] if x["storeCode"] == code)
        # Has the listing changed since the preview? Read it again and compare the "before" side.
        st, loc = call("GET", "%s/%s?readMask=%s" % (API, b["location"], READ_MASK), tok)
        if st != 200:
            log.writerow([datetime.now().isoformat(timespec="seconds"), args.batch, code, b["location"], "", "read failed %s" % st, args.validate_only])
            print("%s: could not read the listing (%s); skipped" % (code, st))
            continue
        fresh, _, _ = compare_before(b, loc)
        if fresh:
            log.writerow([datetime.now().isoformat(timespec="seconds"), args.batch, code, b["location"], "", "skipped: changed on Google since the preview (%s)" % ", ".join(fresh), args.validate_only])
            print("%s: changed on Google since the preview (%s); skipped. Run the preview again." % (code, ", ".join(fresh)))
            continue
        body, masks = {}, []
        for c in b["changes"]:
            masks.append(c["mask"])
            if c["mask"] == "profile.description":
                body["profile"] = c["body"]
            else:
                body[c["mask"]] = c["body"]
        q = {"updateMask": ",".join(masks)}
        if args.validate_only:
            q["validateOnly"] = "true"
        st, js = call("PATCH", "%s/%s?%s" % (API, b["location"], urllib.parse.urlencode(q)), tok, body)
        res = "ok" if st == 200 else "failed %s: %s" % (st, str(js.get("error", ""))[:200])
        log.writerow([datetime.now().isoformat(timespec="seconds"), args.batch, code, b["location"], ",".join(masks), res, args.validate_only])
        print("%s: %s %s" % (code, "checked by Google, not saved:" if args.validate_only else "applied:", res))
    print("Log: %s" % logp)


def compare_before(b, loc):
    moved = []
    for c in b["changes"]:
        now = {"regularHours": lambda: show_hours(live_hours(loc)), "specialHours": lambda: show_special(live_special(loc)),
               "profile.description": lambda: clip((loc.get("profile") or {}).get("description", "")) or "(none)",
               "websiteUri": lambda: loc.get("websiteUri") or "(none)",
               "serviceItems": lambda: "; ".join(live_services(loc)[0]) or "(none)"}[c["mask"]]()
        if now != c["before"]:
            moved.append(c["field"])
    return moved, None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source")
    ap.add_argument("--live", help="snapshot of the live listings (a fixture, or the file --fetch saved)")
    ap.add_argument("--out-dir", default="sync-plan")
    ap.add_argument("--batch-size", type=int, default=5)
    ap.add_argument("--remove-missing-services", action="store_true",
                    help="also remove services that are on Google but not in the file (only when the owner asks)")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--account")
    ap.add_argument("--out", default="live-locations.json")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--plan")
    ap.add_argument("--batch", type=int, default=0)
    ap.add_argument("--validate-only", action="store_true")
    a = ap.parse_args()
    if a.apply:
        if not a.plan or not a.batch:
            sys.exit("--apply needs --plan and --batch N.")
        apply(a)
    elif a.fetch:
        if not a.account:
            sys.exit("--fetch needs --account accounts/<id>.")
        fetch(a)
    else:
        if not a.source or not a.live:
            sys.exit("A preview needs --source <file> and --live <snapshot>. Use --fetch first to save a snapshot.")
        preview(a)


if __name__ == "__main__":
    main()
