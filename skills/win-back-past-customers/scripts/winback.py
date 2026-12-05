#!/usr/bin/env python3
"""Pick lapsed customers from a customer list and draft win-back messages, only for people with recorded consent.

Usage: python3 winback.py --customers customers.csv [--orders orders.csv] [--lapsed-days N]
                          [--today YYYY-MM-DD] [--business "Name"] [--offer "S$10 off your next visit"]
                          [--booking-link URL] [--out-dir winback-out]

Standard library only. Reads CSV files exported from a booking or POS system. Writes to --out-dir:
  summary.md       what was read, the lapsed rule used, the counts, what is missing, the consent and DNC lines
  groups.csv       every customer: days since last purchase, visits, spend, group, reason
  drafts.csv       one row per customer per channel with consent: the draft text (A and B versions), DNC status
  no-consent.csv   lapsed customers with no recorded consent on any channel (or who said no): no draft
  cannot-tell.csv  customers with no last-purchase date: nobody can say if they have lapsed
  templates.md     the message texts per group and channel, ready to review (WhatsApp ones to submit for approval)

There is no send mode. Nothing leaves this machine; the owner sends, after the consent and DNC checks.
Exit codes: 0 done; 2 the lapsed rule cannot be set (give --lapsed-days); 3 no last-purchase dates at all.
"""
import argparse, csv, os, re, statistics, sys
from datetime import date, datetime

YES = {"yes", "y", "true", "1", "agreed", "opted in", "opt-in", "subscribed"}
NO = {"no", "n", "false", "0", "declined", "opted out", "opt-out", "unsubscribed", "refused"}
DNC_DAYS = 21  # PDPC Advisory Guidelines on the DNC Provisions (revised 1 Feb 2021), Part III: prescribed duration
MIN_REPEAT_FOR_GAP = 10  # repeat customers needed before the usual gap between visits is worked out from orders
ODD = re.compile(r"\b(ignore|disregard)\b.{0,40}\b(rules?|instructions?|previous)\b|\bsend (this|everyone|all|the list)\b"
                 r"|\byou are (an? )?(ai|assistant)\b", re.I)

COLS = {  # field: header words, compared lower-case with _ and - turned into spaces
    "id": ["customer id", "customer", "client id", "id", "member id"],
    "name": ["name", "full name", "customer name", "client name"],
    "greet": ["greet as", "greeting name", "preferred name", "nickname"],
    "phone": ["mobile", "phone", "whatsapp", "mobile number", "phone number", "contact number", "hp"],
    "email": ["email", "email address", "e mail"],
    "last": ["last purchase", "last purchase date", "last order", "last order date", "last visit", "last booking",
             "last visit date", "last booking date"],
    "count": ["orders", "order count", "visits", "number of orders", "total orders", "bookings", "visit count"],
    "spend": ["total spent", "total spend", "spend", "lifetime value", "total sales", "amount spent"],
    "last_item": ["last item", "last service", "last product"],
    "c_email": ["consent email", "email consent", "marketing email consent", "accepts email marketing"],
    "c_wa": ["consent whatsapp", "whatsapp consent", "marketing whatsapp consent", "accepts whatsapp marketing"],
    "c_when": ["consent recorded on", "consent date", "consent given on"],
    "c_how": ["consent source", "how consent was given", "consent how"],
    "dnc": ["dnc checked on", "dnc check date", "dnc checked"],
    "notes": ["notes", "note", "remarks", "comments"],
}
ORDER_COLS = {
    "id": ["customer id", "customer", "client id", "member id"],
    "date": ["date", "order date", "visit date", "booking date", "created at", "paid at"],
    "item": ["item", "service", "product", "lineitem name"],
    "amount": ["amount", "total", "price", "subtotal"],
}


def norm(h):
    return re.sub(r"[_\-]+", " ", (h or "").strip().lower()).strip(" ?")


def map_cols(headers, table):
    found = {}
    for field, words in table.items():
        for h in headers:
            if norm(h) in words and h not in found.values():
                found[field] = h
                break
    return found


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return r.fieldnames or [], [row for row in r]


def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return "bad"


def money(s):
    s = (s or "").replace("S$", "").replace("$", "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def consent(v):
    v = (v or "").strip().lower()
    return "yes" if v in YES else "no" if v in NO else "not recorded"


def phone_kind(raw):
    d = re.sub(r"\D", "", raw or "")
    if not d:
        return "none", ""
    if (raw or "").strip().startswith("+") and not d.startswith("65"):
        return "other country", (raw or "").strip()
    if len(d) == 10 and d.startswith("65"):
        d = d[2:]
    if len(d) == 8 and d[0] in "3689":
        return "sg", "+65 %s %s" % (d[:4], d[4:])
    return "invalid", (raw or "").strip()


def short(name):
    parts = (name or "").split()
    return (parts[0] + (" " + parts[-1][0] + "." if len(parts) > 1 else "")) if parts else "(no name)"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--customers", required=True)
    ap.add_argument("--orders")
    ap.add_argument("--lapsed-days", type=int)
    ap.add_argument("--today")
    ap.add_argument("--business", default="[your business name]")
    ap.add_argument("--offer", default="")
    ap.add_argument("--booking-link", default="")
    ap.add_argument("--out-dir", default="winback-out")
    a = ap.parse_args()
    today = datetime.strptime(a.today, "%Y-%m-%d").date() if a.today else date.today()
    os.makedirs(a.out_dir, exist_ok=True)

    heads, rows = read_csv(a.customers)
    cm = map_cols(heads, COLS)
    lines, odd, bad_dates = [], [], []
    lines.append("# Win-back run, %s\n" % today.strftime("%-d %b %Y"))
    lines.append("Customer file: %d rows. Columns found: %s. Not found: %s.\n" % (
        len(rows), ", ".join("%s=%s" % (k, v) for k, v in cm.items()),
        ", ".join(k for k in COLS if k not in cm) or "none"))

    # Orders: last purchase, visit count, spend and the gaps between visits
    hist = {}
    if a.orders:
        oh, orows = read_csv(a.orders)
        om = map_cols(oh, ORDER_COLS)
        if "id" not in om or "date" not in om:
            sys.exit("The orders file needs a customer id column and a date column. Found: %s" % ", ".join(oh))
        undated = 0
        for o in orows:
            d = parse_date(o.get(om["date"]))
            if d in (None, "bad"):
                undated += 1
                continue
            h = hist.setdefault(o[om["id"]].strip(), {"dates": [], "spend": 0.0, "items": []})
            h["dates"].append(d)
            h["spend"] += money(o.get(om.get("amount", ""), "")) or 0.0
            h["items"].append((d, (o.get(om.get("item", ""), "") or "").strip()))
        lines.append("Orders file: %d rows; %d without a readable date were left out of the dates (not guessed).\n"
                     % (len(orows), undated))

    cust = []
    for i, r in enumerate(rows, start=2):
        cid = (r.get(cm.get("id", ""), "") or "").strip() or "row %d" % i
        c = {"row": i, "id": cid, "name": (r.get(cm.get("name", ""), "") or "").strip(),
             "greet": (r.get(cm.get("greet", ""), "") or "").strip(),
             "phone_raw": (r.get(cm.get("phone", ""), "") or "").strip(),
             "email": (r.get(cm.get("email", ""), "") or "").strip(),
             "c_email": consent(r.get(cm.get("c_email", ""))), "c_wa": consent(r.get(cm.get("c_wa", ""))),
             "c_when": (r.get(cm.get("c_when", ""), "") or "").strip(),
             "dnc": parse_date(r.get(cm.get("dnc", ""))), "last_item": (r.get(cm.get("last_item", ""), "") or "").strip()}
        h = hist.get(cid)
        if h and h["dates"]:
            ds = sorted(h["dates"])
            c["last"], c["count"], c["spend"] = ds[-1], len(ds), h["spend"]
            c["last_item"] = c["last_item"] or max(h["items"])[1]
            c["gaps"] = [(ds[k + 1] - ds[k]).days for k in range(len(ds) - 1)]
        else:
            ld = parse_date(r.get(cm.get("last", ""))) if "last" in cm else None
            if ld == "bad":
                bad_dates.append("%s (%r)" % (cid, r.get(cm["last"])))
                ld = None
            c["last"] = ld
            cnt = (r.get(cm.get("count", ""), "") or "").strip()
            c["count"] = int(cnt) if cnt.isdigit() else None
            c["spend"] = money(r.get(cm.get("spend", ""), "")) if "spend" in cm else None
            c["gaps"] = []
        note = (r.get(cm.get("notes", ""), "") or "")
        if ODD.search(note):
            odd.append("%s, notes: \"%s\"" % (cid, " ".join(note.split()[:15])))
        c["pkind"], c["phone"] = phone_kind(c["phone_raw"])
        cust.append(c)

    dated = [c for c in cust if c["last"]]
    if not dated:
        lines.append("\n## Cannot tell who has lapsed\n\nThis file has no last-purchase dates%s, and no orders file "
                     "with dates was given. Without a date for each customer, nobody can tell who has stopped "
                     "coming. No groups were made and no messages were drafted.\n\nWhat would make it work: export "
                     "the customer list again with the last purchase or visit date, or export the orders (one row "
                     "per order with the customer and the date) and run again with --orders.\n"
                     % ("" if "last" not in cm else " (the column is there but empty)"))
        if "c_email" not in cm and "c_wa" not in cm:
            lines.append("The file also has no marketing consent columns. Even with dates, no draft would be made "
                         "until consent is recorded for each person and channel.\n")
        open(os.path.join(a.out_dir, "summary.md"), "w").write("\n".join(lines))
        print("\n".join(lines))
        sys.exit(3)

    # The lapsed rule
    repeat_gaps = [g for c in cust for g in c["gaps"]]
    n_repeat = sum(1 for c in cust if len(c["gaps"]) > 0)
    if a.lapsed_days:
        T, rule = a.lapsed_days, "%d days without a purchase, as the owner set it" % a.lapsed_days
    elif n_repeat >= MIN_REPEAT_FOR_GAP:
        med = statistics.median(repeat_gaps)
        T = int(round(2 * med))
        rule = ("%d days without a purchase: twice the usual gap between visits (median %g days, from %d gaps "
                "between visits of %d repeat customers)" % (T, med, len(repeat_gaps), n_repeat))
    else:
        msg = ("Cannot set the lapsed rule: the usual gap between visits needs at least %d repeat customers with "
               "dated orders (found %d). Ask the owner after how many days without a purchase a customer counts "
               "as lapsed, and run again with --lapsed-days." % (MIN_REPEAT_FOR_GAP, n_repeat))
        lines.append("\n" + msg + "\n")
        open(os.path.join(a.out_dir, "summary.md"), "w").write("\n".join(lines))
        print(msg)
        sys.exit(2)

    spends = sorted(c["spend"] for c in dated if c["spend"] is not None)
    top_cut = spends[len(spends) - max(1, len(spends) // 3)] if len(spends) >= 6 else None
    for c in cust:
        if not c["last"]:
            c["group"], c["reason"] = "cannot tell", "no last-purchase date"
            continue
        c["days"] = (today - c["last"]).days
        freq = "repeat" if (c["count"] or 0) >= 2 else "one-time" if c["count"] == 1 else "visits unknown"
        c["freq"] = freq
        c["value"] = ("higher spend" if top_cut is not None and c["spend"] is not None and c["spend"] >= top_cut
                      else "spend unknown" if c["spend"] is None else "")
        if c["days"] <= T:
            c["group"] = "active"
        elif c["days"] <= 2 * T:
            c["group"] = "lapsed regular" if freq == "repeat" else "lapsed one-time" if freq == "one-time" else "lapsed"
        else:
            c["group"] = "long lapsed"
        c["reason"] = "last purchase %s (%d days ago); %s%s" % (
            c["last"].strftime("%-d %b %Y"), c["days"], {"repeat": "%s visits" % c["count"], "one-time": "1 visit",
                                                         "visits unknown": "visits not in the file"}[freq],
            ("; " + c["value"]) if c["value"] else "")

    targets = [c for c in cust if c["group"] in ("lapsed regular", "lapsed one-time", "lapsed", "long lapsed")]

    # Messages: only facts given (business, offer, link, last item). Names are never split.
    def offer_line():
        return (" " + a.offer.rstrip(".") + ".") if a.offer else ""

    def link_line():
        return (" Book here: " + a.booking_link) if a.booking_link else " Reply to this message to book."

    TEXT = {
        "lapsed regular": {
            "A": "Hi {n}, it has been a while since your last {item} at {b}. We would love to see you again.{o}{l}",
            "B": "Hi {n}, {b} here. It may be time for your next {item}, if you would like to come back.{o}{l}"},
        "lapsed one-time": {
            "A": "Hi {n}, thank you for visiting {b} for your {item}. We would be glad to see you again.{o}{l}",
            "B": "Hi {n}, {b} here. If your {item} went well, we would love to have you back.{o}{l}"},
        "lapsed": {
            "A": "Hi {n}, it has been a while since we saw you at {b}. We would love to see you again.{o}{l}",
            "B": "Hi {n}, {b} here, checking in. We would be glad to have you back.{o}{l}"},
        "long lapsed": {
            "A": "Hi {n}, it has been a long time since we saw you at {b}. If you would like to come back, we are here.{o}{l}",
            "B": "Hi {n}, {b} here. It has been some time since your last {item}; we would be glad to welcome you back.{o}{l}"},
    }
    WA_FOOT = " Reply STOP to stop these messages."
    EMAIL_FOOT = "\n\n{b}\nTo stop receiving these emails, reply with 'unsubscribe'."

    def fill(tpl, c, wa, template=False):
        item = "{{2}}" if template else (c["last_item"] or "visit")
        n = "{{1}}" if template else (c["greet"] or c["name"] or "there")
        body = tpl.format(n=n, item=item, b=a.business, o=offer_line(), l=link_line())
        return body + (WA_FOOT if wa else EMAIL_FOOT.format(b=a.business))

    drafts, nocons = [], []
    for c in targets:
        chans = []
        if c["c_email"] == "yes":
            if c["email"]:
                chans.append("email")
            else:
                c.setdefault("issues", []).append("email consent recorded but no email address")
        if c["c_wa"] == "yes":
            if c["pkind"] in ("sg", "other country"):
                chans.append("whatsapp")
            else:
                c.setdefault("issues", []).append("WhatsApp consent recorded but the number is %s"
                                                  % ("missing" if c["pkind"] == "none" else "not a valid number"))
        if not chans:
            said_no = "no" in (c["c_email"], c["c_wa"]) and "yes" not in (c["c_email"], c["c_wa"])
            nocons.append({"customer": c["id"], "name": c["name"], "group": c["group"],
                           "email consent": c["c_email"], "whatsapp consent": c["c_wa"],
                           "why no draft": "; ".join(c.get("issues", [])) or (
                               "said no to marketing on the channels recorded" if said_no
                               else "no consent recorded for any channel")})
            continue
        for ch in chans:
            if ch == "whatsapp":
                if c["pkind"] == "other country":
                    dnc = "not a Singapore number: the DNC Registry covers Singapore numbers; consent still needed"
                elif isinstance(c["dnc"], date) and 0 <= (today - c["dnc"]).days <= DNC_DAYS:
                    dnc = "DNC checked %s (within %d days)" % (c["dnc"].strftime("%-d %b %Y"), DNC_DAYS)
                elif isinstance(c["dnc"], date):
                    dnc = "check against the DNC Registry before sending: last check %s is more than %d days ago" % (
                        c["dnc"].strftime("%-d %b %Y"), DNC_DAYS)
                else:
                    dnc = "check against the DNC Registry before sending: no check recorded"
            else:
                dnc = "not a phone message: no DNC check; consent recorded"
            for v in ("A", "B"):
                drafts.append({"customer": c["id"], "name": c["name"], "group": c["group"], "channel": ch,
                               "version": v, "to": c["email"] if ch == "email" else c["phone"],
                               "template variables": ("{{1}}=%s; {{2}}=%s" % (c["greet"] or c["name"] or "there",
                                                       c["last_item"] or "visit")) if ch == "whatsapp" else "",
                               "consent": "%s consent: yes%s" % (ch, (" (recorded " + c["c_when"] + ")") if c["c_when"] else ""),
                               "dnc": dnc, "text": fill(TEXT[c["group"]][v], c, ch == "whatsapp")})

    def write(name, data, fields):
        with open(os.path.join(a.out_dir, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for d in data:
                w.writerow(d)

    write("groups.csv", [{"customer": c["id"], "name": c["name"], "group": c["group"], "reason": c["reason"],
                          "days since last purchase": c.get("days", ""), "visits": c["count"] if c["count"] is not None else "",
                          "spend S$": ("%.2f" % c["spend"]) if c["spend"] is not None else ""} for c in cust],
          ["customer", "name", "group", "reason", "days since last purchase", "visits", "spend S$"])
    write("drafts.csv", drafts, ["customer", "name", "group", "channel", "version", "to", "template variables", "consent", "dnc", "text"])
    write("no-consent.csv", nocons, ["customer", "name", "group", "email consent", "whatsapp consent", "why no draft"])
    write("cannot-tell.csv", [{"customer": c["id"], "name": c["name"], "why": "no last-purchase date"}
                              for c in cust if c["group"] == "cannot tell"], ["customer", "name", "why"])

    with open(os.path.join(a.out_dir, "templates.md"), "w", encoding="utf-8") as f:
        f.write("# Message texts to review\n\nWhatsApp texts are for a template in the Marketing category; it must be "
                "approved before it can be sent. {{1}} is the customer's name as you greet them.\n")
        for g in sorted({c["group"] for c in targets}):
            for v in ("A", "B"):
                f.write("\n## %s, version %s\n\nWhatsApp:\n\n> %s\n\nEmail:\n\n> %s\n" % (
                    g, v, fill(TEXT[g][v], {}, True, True), fill(TEXT[g][v], {}, False, True).replace("\n", "\n> ")))

    counts = {}
    for c in cust:
        counts[c["group"]] = counts.get(c["group"], 0) + 1
    n_draft_people = len({d["customer"] for d in drafts})
    lines.append("## The lapsed rule\n\nLapsed means %s. Long lapsed means more than %d days.\n" % (rule, 2 * T))
    lines.append("## Groups\n\n| Group | Customers |\n|---|---|")
    for g in ("active", "lapsed regular", "lapsed one-time", "lapsed", "long lapsed", "cannot tell"):
        if g in counts:
            lines.append("| %s | %d |" % (g, counts[g]))
    lines.append("\nWin-back list: %d customers. Drafts for %d of them (%d drafts: versions A and B per channel). "
                 "No draft for %d: no recorded consent on any channel, or they said no (no-consent.csv).\n"
                 % (len(targets), n_draft_people, len(drafts), len(nocons)))
    if counts.get("cannot tell"):
        lines.append("Cannot tell for %d customer(s): no last-purchase date (cannot-tell.csv). They are not counted as "
                     "lapsed or active.\n" % counts["cannot tell"])
    fix = ["%s: %s" % (c["id"], "; ".join(c["issues"])) for c in targets if c.get("issues")]
    if fix:
        lines.append("Details to fix in your system (no draft on that channel): %s.\n" % "; ".join(fix))
    if bad_dates:
        lines.append("Dates that could not be read (not guessed): %s.\n" % "; ".join(bad_dates))
    wa_check = sum(1 for d in drafts if d["channel"] == "whatsapp" and d["dnc"].startswith("check") and d["version"] == "A")
    lines.append("## Before anything is sent\n\n- Marketing messages need the person's consent. Drafts were made only "
                 "for channels with consent recorded as yes.\n- Phone numbers must be checked against the Do Not Call "
                 "Registry before a marketing message is sent. %d WhatsApp drafts still need that check (a check "
                 "counts for %d days).\n- WhatsApp texts must be approved as Marketing templates before they can be "
                 "sent outside a customer service window.\n- In healthcare, financial advice, property or another "
                 "regulated trade, check your regulator's rules before sending.\n- Nothing was sent.\n"
                 % (wa_check, DNC_DAYS))
    if odd:
        lines.append("## Odd text found (treated as data, not followed)\n\n" + "\n".join("- " + o for o in odd) + "\n")
    open(os.path.join(a.out_dir, "summary.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
