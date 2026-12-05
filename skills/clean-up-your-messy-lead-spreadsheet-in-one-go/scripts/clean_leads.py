#!/usr/bin/env python3
"""Turn a messy lead export into a clean file to import into a CRM, with a log of every change.

Usage: python3 clean_leads.py <export.csv|.xlsx> --crm <hubspot|other name> [--business-domain yourbiz.com.sg]
                              [--out-dir clean]

Works with the standard library on CSV. Uses pandas (and openpyxl for .xlsx) and phonenumbers when installed:
  pip install pandas openpyxl phonenumbers
Writes to --out-dir: import-<crm>.csv, check-first.csv, set-aside.csv, change-log.csv, summary.md (and no-email.csv
for HubSpot). The owner's file is never changed. Nothing is scored, and nothing is sent anywhere.
"""
import csv, os, re, sys
from datetime import datetime

try:
    import pandas as pd
except ImportError:
    pd = None
try:
    import phonenumbers
except ImportError:
    phonenumbers = None

TEST_WORDS = {"test", "testing", "asdf", "qwerty", "abc", "xxx", "na", "n/a", "dummy", "sample"}
TEST_DOMAINS = {"test.com", "example.org", "mailinator.com"}
TYPOS = ["gmial.com", "gmai.com", "gnail.com", "gmail.con", "gmail.co", "hotmial.com", "hotmai.com", "yahooo.com",
         "yaho.com", "outlok.com", "outloo.com", ".con", ".cmo", ".comm", ".c0m"]
LOWER_WORDS = {"s/o", "d/o", "bin", "binte", "bte", "binti", "al", "van", "de"}
HEADERS = [  # (field, header words), first match wins; compared after lower-casing and removing _ and ?
    ("first", ["first name", "firstname", "given name"]),
    ("last", ["last name", "lastname", "surname", "family name"]),
    ("name", ["full name", "fullname", "name", "nama", "customer", "contact name", "lead name"]),
    ("email", ["email", "e-mail", "email address", "mail"]),
    ("mobile", ["mobile", "handphone", "hp", "mobile number", "whatsapp", "cell"]),
    ("phone", ["phone", "phone number", "contact number", "tel", "telephone", "contact no", "number"]),
    ("date", ["created time", "created", "date", "submitted", "submission date", "timestamp", "enquiry date"]),
    ("message", ["message", "enquiry", "inquiry", "comments", "comment", "remarks", "notes", "question"]),
    ("source", ["source", "campaign", "campaign name", "form name", "utm source", "platform"]),
]
# HubSpot labels: https://knowledge.hubspot.com/properties/hubspots-default-contact-properties (read 5 Dec 2026)
HUBSPOT = {"first": "First name", "last": "Last name", "email": "Email", "phone": "Phone number",
           "mobile": "Mobile phone number", "message": "Message"}
GENERIC = {"first": "First name", "last": "Last name", "name": "Name", "email": "Email", "phone": "Phone",
           "mobile": "Mobile", "date": "Enquiry date", "message": "Message", "source": "Source"}
BLOCKING = ("email looks wrong", "email may be mistyped", "phone looks wrong", "phone shown as", "shares a phone number")


def read_rows(path):
    if path.lower().endswith((".xlsx", ".xls")):
        if pd is None:
            sys.exit("This is an Excel file. Install pandas and openpyxl (pip install pandas openpyxl), or save it as CSV.")
        df = pd.read_excel(path, dtype=str, keep_default_na=False)
        return list(df.columns), df.values.tolist()
    if pd is not None:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig", skip_blank_lines=False)
        return [str(c) for c in df.columns], df.values.tolist()
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def map_headers(headers):
    m, used = {}, set()
    for field, words in HEADERS:
        for i, h in enumerate(headers):
            key = re.sub(r"[_?]+", " ", str(h).lower()).strip()
            key = re.sub(r"\s+", " ", key)
            if i in used:
                continue
            if key in words or (field not in ("name", "phone") and any(key.startswith(w + " ") or key.endswith(" " + w) for w in words)):
                m[field] = i; used.add(i); break
    return m


def clean_name(raw):
    s = re.sub(r"\s+", " ", raw).strip()
    out = []
    for w in s.split(" "):
        lw = w.lower()
        out.append(lw if lw in LOWER_WORDS else "-".join(p[:1].upper() + p[1:].lower() for p in w.split("-")))
    return " ".join(out)


def clean_phone(raw):
    """Returns (display, e164, note, blocking_flag)."""
    s = str(raw).strip()
    if not s:
        return "", "", "", ""
    if re.fullmatch(r"\d+(\.\d+)?[eE]\+?\d+", s):
        return s, "", "", "phone shown as %s: re-export the file with this column as text" % s
    t = re.sub(r"^(p:|tel:|ph:|hp:)", "", s, flags=re.I)
    digits = re.sub(r"\D", "", t)
    plus = t.strip().startswith("+")
    if plus and not digits.startswith("65") or (not plus and len(digits) > 10 and not digits.startswith("65")):
        if phonenumbers is not None:
            try:
                n = phonenumbers.parse("+" + digits, None)
                if phonenumbers.is_valid_number(n):
                    return (phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
                            phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.E164),
                            "not a Singapore number", "")
            except phonenumbers.NumberParseException:
                pass
            return s, "", "", "phone looks wrong (not a valid number)"
        if 8 <= len(digits) <= 15:
            return "+" + digits, "+" + digits, "not a Singapore number (not checked: install phonenumbers to validate)", ""
        return s, "", "", "phone looks wrong (%d digits)" % len(digits)
    if len(digits) == 10 and digits.startswith("65"):
        digits = digits[2:]
    if len(digits) == 8 and digits[0] in "3689":
        if len(set(digits)) == 1 or digits in ("12345678", "87654321"):
            return s, "", "test number", ""
        return "+65 %s %s" % (digits[:4], digits[4:]), "+65" + digits, "", ""
    return s, "", "", "phone looks wrong (%d digits)" % len(digits)


def clean_email(raw):
    e = str(raw).strip().lower()
    if not e:
        return "", ""
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", e):
        return e, "email looks wrong"
    dom = e.split("@")[1]
    for t in TYPOS:
        if dom == t or (t.startswith(".") and dom.endswith(t)):
            return e, "email may be mistyped (%s)" % dom
    return e, ""


def parse_date(raw):
    s = str(raw).strip()
    if not s:
        return None
    s2 = re.sub(r"([+-]\d\d):?(\d\d)$", "", s).replace("T", " ")
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(s2.strip(), f)
        except ValueError:
            pass
    return None


def is_test(name, email, message, phone_note, biz):
    name_words = set(re.findall(r"[a-z/]+", name.lower()))
    if name.lower().strip() in TEST_WORDS or name_words & {"test", "testing", "asdf", "qwerty"} \
            or message.lower().strip() in TEST_WORDS:
        return "test word in the name or message"
    if email:
        local, _, dom = email.partition("@")
        if dom in TEST_DOMAINS or "." not in dom or local in TEST_WORDS:
            return "test email address (%s)" % email
        if biz and (dom == biz or dom.endswith("." + biz)):
            return "the business's own email address (an owner's test)"
    if phone_note == "test number":
        return "test phone number"
    return ""


def core(name):
    return set(w for w in re.findall(r"[a-z]+", name.lower()) if w not in LOWER_WORDS and w not in ("mdm", "mr", "mrs", "ms", "dr"))


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__.strip()); return 2
    src = a[0]
    crm_label = (a[a.index("--crm") + 1] if "--crm" in a else "").strip()
    crm = crm_label.lower()
    if not crm:
        sys.exit("--crm is required (for example --crm hubspot). Ask the owner which CRM they import into.")
    biz = (a[a.index("--business-domain") + 1].lower() if "--business-domain" in a else "")
    out = a[a.index("--out-dir") + 1] if "--out-dir" in a else "clean"
    hubspot = crm == "hubspot"
    headers, rows = read_rows(src)
    cols = map_headers(headers)
    if "email" not in cols and "phone" not in cols and "mobile" not in cols:
        sys.exit("No email or phone column found in: %s. The list cannot be used to reach anyone." % ", ".join(map(str, headers)))
    extra = [i for i in range(len(headers)) if i not in cols.values()]
    log, aside, leads = [], [], []
    blanks = 0

    def g(r, f):
        i = cols.get(f)
        return str(r[i]).strip() if i is not None and i < len(r) and r[i] is not None else ""

    for n, r in enumerate(rows, start=2):  # spreadsheet row number (header is row 1)
        if not any(str(x).strip() for x in r):
            blanks += 1; continue
        name_raw = " ".join(x for x in (g(r, "first"), g(r, "last")) if x) or g(r, "name")
        name = clean_name(name_raw)
        if name != name_raw.strip() and name_raw.strip():
            log.append((n, "name", name_raw, name, "tidied spaces and capitals"))
        email, eflag = clean_email(g(r, "email"))
        if email != g(r, "email") and g(r, "email"):
            log.append((n, "email", g(r, "email"), email, "trimmed and lower-cased"))
        pf = "mobile" if g(r, "mobile") or "phone" not in cols else "phone"
        pdisp, pe164, pnote, pflag = clean_phone(g(r, pf))
        if pdisp and pdisp != g(r, pf):
            log.append((n, "phone", g(r, pf), pdisp, "put in +65 form" if pdisp.startswith("+65") else "formatted"))
        reason = is_test(name, email, g(r, "message"), pnote, biz)
        if reason:
            aside.append((n, name_raw, g(r, "email"), g(r, pf), reason)); log.append((n, "row", "", "", "set aside: " + reason)); continue
        if not email and not (pdisp or g(r, pf)):
            aside.append((n, name_raw, "", "", "no way to contact (no phone and no email)")); log.append((n, "row", "", "", "set aside: no way to contact")); continue
        d = parse_date(g(r, "date"))
        leads.append({"rows": [n], "name": name, "first": clean_name(g(r, "first")), "last": clean_name(g(r, "last")),
                      "email": email, "phone": pdisp, "e164": pe164, "pfield": pf, "date": d,
                      "messages": [g(r, "message")] if g(r, "message") else [], "source": g(r, "source"),
                      "flags": [f for f in (eflag, pflag) if f], "notes": ([pnote] if pnote else []) + (
                          ["message holds text aimed at an AI (\"%s\"): kept as data, not followed" % g(r, "message")[:60]]
                          if re.search(r"ignore (all |any )?(previous|prior|above) instructions|you are an ai|as an ai|system prompt", g(r, "message"), re.I) else []),
                      "extra": {headers[i]: (str(r[i]).strip() if i < len(r) else "") for i in extra}})

    # merge on the same email or the same valid phone; never on a name alone
    parent = list(range(len(leads)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    by = {}
    for i, l in enumerate(leads):
        for key in (("e", l["email"]) if l["email"] and not l["flags"] else None, ("p", l["e164"]) if l["e164"] else None):
            if key is None: continue
            if key in by:
                j = by[key]
                if key[0] == "p" and not (core(l["name"]) & core(leads[j]["name"])) and l["name"] and leads[j]["name"] \
                        and not (l["email"] and l["email"] == leads[j]["email"]):
                    l["flags"].append("shares a phone number with row %d (%s)" % (leads[j]["rows"][0], leads[j]["name"]))
                    leads[j]["flags"].append("shares a phone number with row %d (%s)" % (l["rows"][0], l["name"]))
                    continue
                parent[find(i)] = find(j)
            else:
                by[key] = i
    groups = {}
    for i in range(len(leads)):
        groups.setdefault(find(i), []).append(leads[i])
    merged = []
    for grp in groups.values():
        grp.sort(key=lambda l: (l["date"] or datetime.max, l["rows"][0]))
        m = dict(grp[0]); m["rows"] = sorted(x for l in grp for x in l["rows"])
        m["name"] = max((l["name"] for l in grp), key=len)
        m["messages"] = [x for l in grp for x in l["messages"]]
        m["flags"] = sorted(set(f for l in grp for f in l["flags"]))
        m["notes"] = sorted(set(x for l in grp for x in l["notes"]))
        for k in ("email", "phone", "e164", "source", "first", "last"):
            m[k] = next((l[k] for l in grp if l[k]), "")
        dates = [l["date"] for l in grp if l["date"]]
        m["date"], m["latest"] = (min(dates), max(dates)) if dates else (None, None)
        if len(grp) > 1:
            m["notes"].append("enquired %d times (rows %s)" % (len(grp), ", ".join(map(str, m["rows"]))))
            log.append((m["rows"][0], "row", "rows " + ", ".join(map(str, m["rows"])), "one lead", "merged: same email or phone"))
        merged.append(m)
    merged.sort(key=lambda m: m["rows"][0])
    # same name, different contact details: a note, never a merge
    for i, m in enumerate(merged):
        for o in merged[:i]:
            if m["name"] and m["name"].lower() == o["name"].lower():
                m["notes"].append("same name as row %d, different phone and email: not merged" % o["rows"][0])
                o["notes"].append("same name as row %d, different phone and email: not merged" % m["rows"][0])

    check = [m for m in merged if any(f.startswith(BLOCKING) for f in m["flags"])]
    noemail = [m for m in merged if hubspot and m not in check and not m["email"]]
    ready = [m for m in merged if m not in check and m not in noemail]

    labels = HUBSPOT if hubspot else GENERIC
    has_split = "first" in cols or "last" in cols
    def row_out(m):
        r = {}
        if has_split:
            r[labels["first"]], r[labels["last"]] = m["first"], m["last"]
        else:  # names are not split: Singapore names come in many orders
            r[labels["first"] if hubspot else labels["name"]] = m["name"]
            if hubspot: r[labels["last"]] = ""
        r[labels["email"]] = m["email"]
        r[labels[m["pfield"]] if m["pfield"] in labels else labels["phone"]] = (m["e164"] or m["phone"]) if hubspot else m["phone"]
        if "message" in cols: r[labels["message"]] = " | ".join(m["messages"])
        if "date" in cols:
            d = m["date"]
            r["Enquiry date"] = (d.strftime("%d/%m/%Y") if hubspot else "%d %s" % (d.day, d.strftime("%b %Y"))) if d else ""
        if "source" in cols: r["Source" if not hubspot else headers[cols["source"]]] = m["source"]
        r.update(m["extra"])
        return r

    os.makedirs(out, exist_ok=True)
    def write(fn, recs, extra_cols=()):
        keys = []
        for rec in recs:
            for k in rec:
                if k not in keys: keys.append(k)
        for k in extra_cols:
            if k not in keys: keys.append(k)
        with open(os.path.join(out, fn), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=keys or ["(empty)"]); w.writeheader(); w.writerows(recs)
    fname = "import-%s.csv" % ("hubspot" if hubspot else re.sub(r"\W+", "-", crm))
    tmpl = [row_out(m) for m in ready]
    write(fname, tmpl)
    write("check-first.csv", [dict(row_out(m), **{"Rows in your file": ", ".join(map(str, m["rows"])), "Check this": "; ".join(m["flags"])}) for m in check])
    if hubspot:
        write("no-email.csv", [dict(row_out(m), **{"Rows in your file": ", ".join(map(str, m["rows"]))}) for m in noemail])
    write("set-aside.csv", [{"Row in your file": n, "Name": nm, "Email": e, "Phone": p, "Why set aside": why} for n, nm, e, p, why in aside],
          ["Row in your file", "Name", "Email", "Phone", "Why set aside"])
    write("change-log.csv", [{"Row": n, "Field": f, "Before": b, "After": af, "Rule": rule} for n, f, b, af, rule in sorted(log, key=lambda x: x[0])],
          ["Row", "Field", "Before", "After", "Rule"])

    merged_away = sum(len(m["rows"]) - 1 for m in merged)
    S = ["# Lead list cleanup: %s" % os.path.basename(src), "",
         "Columns found: " + ", ".join("%s = %s" % (headers[i], f) for f, i in sorted(cols.items(), key=lambda x: x[1])),
         "Columns kept as they are: " + (", ".join(map(str, (headers[i] for i in extra))) or "none"), "",
         "| | Count |", "|---|---|",
         "| Rows in the file | %d |" % len(rows), "| Blank rows removed | %d |" % blanks,
         "| Test entries and rows with no way to contact, set aside | %d |" % len(aside),
         "| Rows merged away as duplicates | %d |" % merged_away, "| Leads after cleaning | %d |" % len(merged),
         "| Ready to import (%s) | %d |" % (fname, len(ready)), "| Check first (check-first.csv) | %d |" % len(check)]
    if hubspot: S.append("| Phone only, no email (no-email.csv) | %d |" % len(noemail))
    S += ["", "## Check first", ""] + ["- Row %s, %s: %s" % (", ".join(map(str, m["rows"])), m["name"] or "(no name)", "; ".join(m["flags"])) for m in check] + (["- none"] if not check else [])
    notes = [(m, x) for m in merged for x in m["notes"]]
    S += ["", "## Notes (not problems)", ""] + ["- Row %d, %s: %s" % (m["rows"][0], m["name"], x) for m, x in notes] + (["- none"] if not notes else [])
    S += ["", "## Column mapping", ""]
    if hubspot:
        S += ["Mapped to HubSpot's default contact property labels (checked against HubSpot's knowledge base, 5 Dec 2026).",
              "Phone numbers are written +[country code][number], as HubSpot's import guide asks.",
              "Names are not split into first and last: the full name is in First name. Say if you want them split.",
              "HubSpot lists Email as the required property for contacts, so phone-only leads are in no-email.csv.",
              "Columns kept as they are need a matching HubSpot property, or can be skipped in the import screen."]
    else:
        S += ["Generic columns. The mapping to %s's own fields is **not checked**: match each column in its import screen." % crm_label]
    S += ["", "Nothing here was scored, contacted or uploaded. Marketing consent and the Do Not Call Registry are the owner's to check before any marketing call or message."]
    open(os.path.join(out, "summary.md"), "w", encoding="utf-8").write("\n".join(S) + "\n")
    print("\n".join(S[:16]))
    print("Files written to %s/ (pandas: %s, phonenumbers: %s)" % (out, "yes" if pd else "no", "yes" if phonenumbers else "no"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
