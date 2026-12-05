#!/usr/bin/env python3
"""Pick the next add-on for each customer by plain counting: "of N customers who bought X, M also bought Y".

Usage: python3 recommend.py <orders.csv> --catalogue <what-you-sell.csv> [--out-dir upsell]
                            [--min-repeat-customers 30] [--min-both 5] [--allow-lower] [--hubspot]

Standard library only. Reads two local files and writes local files to --out-dir. It makes no network call, sends
nothing and writes to no CRM, so there is nothing to "apply": every file it writes is a draft for the owner to read.

orders.csv   one row per item bought. Columns are found by name: a customer ID, email or phone (at least one), a
             date, an order ID (optional), the item, and the amount. A Shopify order export works as it comes
             (Name, Email, Phone, Created at, Lineitem name, Lineitem price, Accepts Marketing, Financial Status).
catalogue    the owner's list of what they sell: Item, Kind (main or add-on), Status (current or discontinued),
             Price (S$).

Writes: summary.md always; set-aside.csv always; and, only when there is enough history, rules.csv,
recommendations.csv (and hubspot-import.csv with --hubspot).
"""
import argparse, csv, os, re, sys
from collections import defaultdict

DEFAULT_MIN_REPEAT = 30   # customers with 2 or more orders, business-wide
DEFAULT_MIN_BOTH = 5      # customers who bought both X and Y, per rule

COLS = [  # (field, header words), compared after lower-casing and trimming; first match wins
    ("customer_id", ["customer id", "customer_id", "customer number", "client id", "member id"]),
    ("email", ["email", "e-mail", "email address", "customer email"]),
    ("phone", ["phone", "mobile", "handphone", "hp", "contact number", "phone number", "whatsapp", "billing phone"]),
    ("name", ["customer", "customer name", "client", "client name", "billing name", "full name"]),
    ("order", ["order id", "order", "order number", "invoice", "invoice no", "receipt", "receipt no", "name", "booking id"]),
    ("date", ["date", "created at", "order date", "visit date", "booking date", "paid at", "purchase date"]),
    ("item", ["item", "lineitem name", "service", "product", "item name", "product name", "description"]),
    ("amount", ["amount", "amount (s$)", "price", "lineitem price", "total", "net sales", "gross sales"]),
    ("consent", ["accepts marketing", "marketing consent", "marketing opt-in", "consent", "opted in"]),
    ("status", ["financial status", "payment status", "status"]),
]
CARRY = ["customer_id", "email", "phone", "name", "date", "consent", "status"]  # Shopify leaves these blank on extra lines


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip()).lower()


def find_cols(headers):
    got, used = {}, set()
    low = {h: norm(h) for h in headers}
    for field, words in COLS:
        for word in words:  # the earlier word wins, so "Created at" beats "Paid at" in a Shopify export
            hit = next((h for h in headers if h not in used and low[h] == word), None)
            if hit:
                got[field] = hit
                used.add(hit)
                break
    # A column headed "Name" is read as the order (as in the Shopify-style sample, #1001), never as a person, because
    # "name" is listed under order only. Not checked against a live Shopify export: look at the first rows.
    return got


def phone_key(raw):
    d = re.sub(r"\D", "", raw or "")
    if len(d) == 10 and d.startswith("65"):
        d = d[2:]
    if len(d) == 8 and d[0] in "3689":
        return "+65" + d
    return ("other:" + d) if d else ""


def mask(key):
    if key.startswith("+65"):
        return "phone ending " + key[-4:]
    if "@" in key:
        local = key.split("@")[0]
        return local[:3] + "...@"
    return key[:6] + ("..." if len(key) > 6 else "")


def money(x):
    try:
        return "S$" + format(float(x), ",.2f").replace(".00", "")
    except (TypeError, ValueError):
        return ""


def read_catalogue(path):
    cat = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = {norm(k): (v or "").strip() for k, v in r.items()}
            item = r.get("item", "")
            if not item:
                continue
            kind = "add-on" if norm(r.get("kind", "")).replace(" ", "") in ("add-on", "addon") else "main"
            status = "discontinued" if norm(r.get("status", "")) == "discontinued" else "current"
            cat[norm(item)] = {"item": item, "kind": kind, "status": status, "price": r.get("price (s$)", r.get("price", ""))}
    return cat


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("orders")
    ap.add_argument("--catalogue", required=True)
    ap.add_argument("--out-dir", default="upsell")
    ap.add_argument("--min-repeat-customers", type=int, default=DEFAULT_MIN_REPEAT)
    ap.add_argument("--min-both", type=int, default=DEFAULT_MIN_BOTH)
    ap.add_argument("--allow-lower", action="store_true", help="the owner has been told what lowering costs and said yes")
    ap.add_argument("--hubspot", action="store_true", help="also write hubspot-import.csv (custom properties needed first)")
    a = ap.parse_args()

    lowered = []
    if a.min_repeat_customers < DEFAULT_MIN_REPEAT:
        lowered.append("customers with 2+ orders: %d (default %d)" % (a.min_repeat_customers, DEFAULT_MIN_REPEAT))
    if a.min_both < DEFAULT_MIN_BOTH:
        lowered.append("customers who bought both: %d (default %d)" % (a.min_both, DEFAULT_MIN_BOTH))
    if lowered and not a.allow_lower:
        sys.exit("Refusing to lower the thresholds without --allow-lower. Lowering them means recommendations rest on "
                 "fewer customers, so some will be chance. Tell the owner this and pass --allow-lower only after a yes.")

    cat = read_catalogue(a.catalogue)
    os.makedirs(a.out_dir, exist_ok=True)

    with open(a.orders, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        rows = list(reader)
    C = find_cols(headers)
    if "item" not in C or not ({"customer_id", "email", "phone"} & set(C)):
        sys.exit("Cannot find an item column and a customer column (customer ID, email or phone). Headers seen: %s"
                 % ", ".join(headers))

    # Carry forward fields Shopify leaves blank on the extra lines of a multi-item order.
    last_by_order = {}
    set_aside, bought, orders_of = [], defaultdict(set), defaultdict(set)
    consent_of, name_of = {}, {}
    no_date_rows, unknown_items, refunded = [], defaultdict(int), 0
    for i, raw in enumerate(rows, start=2):
        r = {k: (raw.get(C[k]) or "").strip() if k in C else "" for k, _ in COLS}
        if not any(r.values()):
            continue
        oid = r["order"]
        if oid:
            prev = last_by_order.get(oid)
            if prev:
                for k in CARRY:
                    if not r[k]:
                        r[k] = prev[k]
            last_by_order[oid] = r
        if norm(r["status"]) in ("refunded", "voided", "cancelled", "canceled"):
            refunded += 1
            set_aside.append((i, r["item"], "refunded or cancelled (%s): not counted" % r["status"]))
            continue
        key = r["customer_id"] or (r["email"].lower() if r["email"] else "") or phone_key(r["phone"])
        if not key:
            set_aside.append((i, r["item"], "no customer ID, email or phone: cannot tell whose purchase it is"))
            continue
        if not r["item"]:
            set_aside.append((i, "", "no item"))
            continue
        it = cat.get(norm(r["item"]))
        if not it:
            unknown_items[r["item"]] += 1
            set_aside.append((i, r["item"], "not on your list of what you sell: not counted"))
            continue
        bought[key].add(norm(r["item"]))
        if r["name"] and key not in name_of:
            name_of[key] = r["name"]
        c = norm(r["consent"])
        if c:
            consent_of[key] = "yes" if c in ("yes", "y", "true", "1", "subscribed") else "no"
        if oid:
            orders_of[key].add("o:" + oid)
        elif r["date"]:
            orders_of[key].add("d:" + r["date"])
        else:
            no_date_rows.append(i)  # the item counts as bought; it is not counted as an order of its own
        if not r["date"] and oid:
            no_date_rows.append(i)  # the order ID still counts it as an order

    customers = sorted(bought)
    repeat = [k for k in customers if len(orders_of[k]) >= 2]
    enough = len(repeat) >= a.min_repeat_customers

    lines = ["# Upsell recommendations: summary", ""]
    lines += ["| | Count |", "|---|---|",
              "| Rows in the file (not counting the header) | %d |" % len(rows),
              "| Rows set aside | %d |" % len(set_aside),
              "| Customers counted | %d |" % len(customers),
              "| Customers with 2 or more orders | %d |" % len(repeat),
              "| Rows with no date | %d |" % len(set(no_date_rows)), ""]
    if no_date_rows:
        lines.append("Rows with no date (%s): the item counts as bought; a row with no date and no order ID is not "
                     "counted as an order of its own. Nothing is guessed." % ", ".join(str(x) for x in sorted(set(no_date_rows))))
    if unknown_items:
        lines.append("Items not on your list, not counted: " + ", ".join("%s (%d rows)" % kv for kv in sorted(unknown_items.items())))
    if refunded:
        lines.append("Refunded or cancelled rows not counted: %d." % refunded)
    disc = [v["item"] for v in cat.values() if v["status"] == "discontinued"]
    if disc:
        lines.append("Discontinued, never recommended: " + ", ".join(disc) + ".")
    if lowered:
        lines.append("THRESHOLDS LOWERED BY THE OWNER: " + "; ".join(lowered) + ". Recommendations below the defaults "
                     "rest on fewer customers and some will be chance.")
    lines.append("")

    with open(os.path.join(a.out_dir, "set-aside.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Row", "Item", "Why"])
        w.writerows(set_aside)

    if not enough:
        need = a.min_repeat_customers - len(repeat)
        lines += ["## Not enough history to recommend anything", "",
                  "%d customers have 2 or more orders. At least %d are needed before any \"customers who bought X also "
                  "bought Y\" count means something, so no recommendation is made. That is %d more customers with a "
                  "second order." % (len(repeat), a.min_repeat_customers, need), "",
                  "What can be done now: offer add-ons the owner already knows go together, as the owner's own "
                  "judgement, not as something these numbers show. Run this again when %d customers have come back."
                  % a.min_repeat_customers]
        for p in ("rules.csv", "recommendations.csv", "hubspot-import.csv"):
            if os.path.exists(os.path.join(a.out_dir, p)):
                os.remove(os.path.join(a.out_dir, p))
    else:
        n_x = defaultdict(int)
        for k in customers:
            for x in bought[k]:
                n_x[x] += 1
        both = defaultdict(int)
        addons = [y for y, v in cat.items() if v["kind"] == "add-on"]
        for k in customers:
            for x in bought[k]:
                for y in addons:
                    if y != x and y in bought[k]:
                        both[(x, y)] += 1
        rules = []
        for (x, y), m in both.items():
            ok = m >= a.min_both
            if cat[y]["status"] == "discontinued":
                verdict = "not used: %s is discontinued" % cat[y]["item"]
            else:
                verdict = "used" if ok else "not used: fewer than %d customers bought both" % a.min_both
            rules.append((x, y, m, n_x[x], verdict))
        rules.sort(key=lambda r: (-r[2], cat[r[0]]["item"], cat[r[1]]["item"]))
        with open(os.path.join(a.out_dir, "rules.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Customers who bought", "Also bought", "Customers who bought both", "Customers who bought the first", "Count", "Verdict"])
            for x, y, m, n, v in rules:
                w.writerow([cat[x]["item"], cat[y]["item"], m, n, "%d of %d" % (m, n), v])
        usable = [(x, y, m, n) for x, y, m, n, v in rules if v == "used"]

        recs, none_count = [], 0
        for k in customers:
            best = None
            for x, y, m, n in usable:
                if x in bought[k] and y not in bought[k]:
                    cand = (m / n, m, cat[y]["item"], x, y, n)
                    if best is None or (cand[0], cand[1]) > (best[0], best[1]) or \
                            ((cand[0], cand[1]) == (best[0], best[1]) and cand[2] < best[2]):
                        best = cand
            consent = consent_of.get(k, "not in file")
            if best:
                _, m, _, x, y, n = best
                reason = "%d of %d customers who bought %s also bought %s" % (m, n, cat[x]["item"], cat[y]["item"])
                recs.append([k, name_of.get(k, ""), len(orders_of[k]), cat[y]["item"], money(cat[y]["price"]), reason,
                             "%d of %d" % (m, n), m, consent])
            else:
                none_count += 1
                recs.append([k, name_of.get(k, ""), len(orders_of[k]), "", "",
                             "no recommendation: not enough history (no add-on they have not bought rests on %d or more "
                             "customers who bought both)" % a.min_both, "", "", consent])
        with open(os.path.join(a.out_dir, "recommendations.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Customer", "Name", "Orders", "Recommended add-on", "Price (from your list)", "Reason", "Count",
                        "Customers who bought both", "Marketing consent in your file"])
            w.writerows(recs)
        if a.hubspot:
            with open(os.path.join(a.out_dir, "hubspot-import.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["Email", "Next best offer", "Next best offer reason"])
                for r in recs:
                    if "@" in r[0] and r[3]:
                        w.writerow([r[0], r[3], r[5]])
        given = [r for r in recs if r[3]]
        by_addon = defaultdict(int)
        for r in given:
            by_addon[r[3]] += 1
        lines += ["## Recommendations", "",
                  "%d customers have 2 or more orders (at least %d needed): enough history to count." % (len(repeat), a.min_repeat_customers), "",
                  "Rules used (each rests on %d or more customers who bought both):" % a.min_both, ""]
        for x, y, m, n in usable:
            lines.append("- %d of %d customers who bought %s also bought %s" % (m, n, cat[x]["item"], cat[y]["item"]))
        lines += ["", "| Recommended add-on | Customers |", "|---|---|"]
        for y, c in sorted(by_addon.items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append("| %s | %d |" % (y, c))
        lines.append("| No recommendation: not enough history | %d |" % none_count)
        lines += ["", "Examples (full details are in recommendations.csv):", ""]
        for r in given[:3]:
            lines.append("- %s: %s, because %s" % (mask(r[0]), r[3], r[5]))
        no_consent = sum(1 for r in given if r[8] != "yes")
        lines += ["", "Of the %d customers with a recommendation, %d have no marketing consent recorded in your file "
                  "(\"no\" or not in file)." % (len(given), no_consent)]
    lines += ["", "These are counts of what customers bought, not predictions. Nothing was sent and nothing was written "
              "to any CRM. Before any offer goes out as a marketing message: the person must have agreed to marketing "
              "messages, and their phone number must be checked against Singapore's Do Not Call Registry (a check is "
              "good for 21 days)."]
    with open(os.path.join(a.out_dir, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
