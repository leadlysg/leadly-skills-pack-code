#!/usr/bin/env python3
"""Check draft WhatsApp template messages against WhatsApp's template rules, before they are submitted.

Usage: python3 check_templates.py drafts.txt

drafts.txt: one draft per block, blocks separated by a line of three dashes (---). In a block, these optional
lines may come first, in any order:  Name: ...  Category: marketing|utility|authentication  Header: ...
Footer: ...  Buttons: Label one | Label two  Samples: 1=Mei Ling, 2=Sat 7 Dec
Everything else in the block is the body. Prints PASS, WARN or FAIL per draft and exits 1 if any draft fails.
Standard library only. No network. The rules and their sources are in reference/whatsapp_template_rules.md.
"""
import re
import sys

LIMIT = {"body": 1024, "header": 60, "footer": 60, "button": 25, "buttons": 10, "name": 512}
FIELDS = ("name", "category", "header", "footer", "buttons", "samples")
CATEGORIES = ("marketing", "utility", "authentication")
PROMO = ["% off", "discount", "promo", "promotion", "sale", "offer", "free ", "deal", "voucher", "limited time",
         "book again", "buy", "special", "cashback", "upgrade", "new arrivals", "don't miss", "hurry"]
OTP = re.compile(r"\b(otp|one[- ]time (pass)?code|verification code|login code|passcode|security code)\b", re.I)
SENSITIVE = re.compile(r"\b(nric|fin number|passport|credit card number|card number|cvv|password|pin number|"
                       r"bank account number|ic number)\b", re.I)
PH = re.compile(r"\{\{([^{}]*)\}\}")


def parse(text):
    drafts = []
    for block in re.split(r"(?m)^\s*---\s*$", text):
        if not block.strip():
            continue
        d = {k: "" for k in FIELDS}
        body = []
        for line in block.strip("\n").splitlines():
            m = re.match(r"^\s*(name|category|header|footer|buttons|samples)\s*:\s*(.*)$", line, re.I)
            if m and not body:
                d[m.group(1).lower()] = m.group(2).strip()
            else:
                body.append(line)
        d["body"] = "\n".join(body).strip()
        drafts.append(d)
    return drafts


def check(d):
    res = []  # (level, message)
    body, cat = d["body"], d["category"].lower().strip()
    low = " " + body.lower() + " "
    promo = [w.strip() for w in PROMO if w in low]
    if cat and cat not in CATEGORIES:
        res.append(("FAIL", f"category '{d['category']}' is not marketing, utility or authentication"))
        cat = ""
    if not cat:
        guess = "authentication" if OTP.search(body) else "marketing" if promo else "utility"
        res.append(("WARN", f"no category given; it reads as {guess}. Say which you will choose"))
        cat = guess

    if not body:
        res.append(("FAIL", "the body is empty"))
        return res, cat
    if len(body) > LIMIT["body"]:
        res.append(("FAIL", f"body is {len(body)} characters; the limit is {LIMIT['body']}"))

    # Placeholders
    if body.count("{{") != body.count("}}") or re.search(r"(?<!\{)\{[^{}]*\}\}|\{\{[^{}]*\}(?!\})", body) \
            or re.search(r"(?<!\{)\{\s*\w+\s*\}(?!\})", body):
        res.append(("FAIL", "a variable has missing or mismatched curly braces; write it as {{1}}"))
    names = PH.findall(body)
    positional = [n for n in names if n.strip().isdigit()]
    named = [n for n in names if not n.strip().isdigit()]
    for n in names:
        if re.search(r"[#$%]", n):
            res.append(("FAIL", f"variable {{{{{n}}}}} contains #, $ or %"))
        elif not n.strip().isdigit() and not re.fullmatch(r"[a-z_]+", n):
            res.append(("FAIL", f"variable {{{{{n}}}}} is not a number or a lower-case_name"))
    if positional and named:
        res.append(("FAIL", "mixes numbered {{1}} and named {{first_name}} variables; use one kind"))
    order = []
    for n in positional:
        if int(n) not in order:
            order.append(int(n))
    if order and order != list(range(1, len(order) + 1)):
        res.append(("FAIL", f"numbered variables are not in order 1, 2, 3...: found {', '.join(map(str, order))}"))
    stripped = body.strip()
    edge = "WARN" if cat == "authentication" else "FAIL"  # code messages use WhatsApp's own wording (not checked)
    if PH.match(stripped):
        res.append((edge, "the message starts with a variable; add words before it"))
    if re.search(r"\{\{[^{}]*\}\}$", stripped):
        res.append((edge, "the message ends with a variable; add words after it"))
    elif re.search(r"\{\{[^{}]*\}\}[.!?,;:\s]*$", stripped):
        res.append(("WARN", "only punctuation follows the last variable; safer to end with words"))
    fixed_words = len(PH.sub(" ", body).split())
    nvars = len(names)
    if nvars:
        ratio = fixed_words / nvars
        if ratio < 2:
            res.append(("FAIL", f"too many variables for the length ({nvars} variables, {fixed_words} other words)"))
        elif ratio < 4:
            res.append(("WARN", f"many variables for the length ({nvars} variables, {fixed_words} other words)"))
        if not d["samples"]:
            res.append(("WARN", "no sample values; WhatsApp needs an example for every variable when you submit"))

    # Category fit
    if OTP.search(body) and cat != "authentication":
        res.append(("FAIL", "sends a login or verification code; only authentication templates may do that"))
    if cat == "utility" and promo:
        res.append(("FAIL", f"utility template with promotional words ({', '.join(promo)}); mixed content is "
                            "treated as marketing"))
    if cat == "utility" and not nvars:
        res.append(("WARN", "utility message with no variables: nothing in it is specific to this customer's own "
                            "booking or order, so it may be judged marketing"))
    if SENSITIVE.search(body):
        res.append(("FAIL", f"asks for a sensitive identifier ({SENSITIVE.search(body).group(0)}); "
                            "WhatsApp does not allow requesting these"))

    if cat == "authentication":
        res.append(("WARN", "authentication: set it up with WhatsApp Manager's code-message options; whether "
                            "your own wording is accepted is not checked"))

    # Header, footer, buttons, name
    if d["header"]:
        if len(d["header"]) > LIMIT["header"]:
            res.append(("FAIL", f"header is {len(d['header'])} characters; the limit is {LIMIT['header']}"))
        if len(PH.findall(d["header"])) > 1:
            res.append(("FAIL", "header has more than one variable; a text header allows one"))
        if re.search(r"[*_~`]", d["header"]):
            res.append(("FAIL", "header uses formatting characters (* _ ~ `); not allowed in a text header"))
    if d["footer"]:
        if len(d["footer"]) > LIMIT["footer"]:
            res.append(("FAIL", f"footer is {len(d['footer'])} characters; the limit is {LIMIT['footer']}"))
        if PH.search(d["footer"]):
            res.append(("FAIL", "footer has a variable; footers are fixed text"))
    if d["buttons"]:
        labels = [b.strip() for b in d["buttons"].split("|") if b.strip()]
        if len(labels) > LIMIT["buttons"]:
            res.append(("FAIL", f"{len(labels)} buttons; the limit is {LIMIT['buttons']}"))
        for b in labels:
            if len(b) > LIMIT["button"]:
                res.append(("FAIL", f"button '{b}' is {len(b)} characters; the limit is {LIMIT['button']}"))
    if d["name"] and not re.fullmatch(r"[a-z0-9_]{1,512}", d["name"]):
        res.append(("FAIL", f"name '{d['name']}' must be lower case letters, numbers and _ only"))
    return res, cat


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__.split("\n\n")[1])
    drafts = parse(open(sys.argv[1], encoding="utf-8-sig").read())
    if not drafts:
        sys.exit("STOP  no drafts found in the file.")
    failed = 0
    for i, d in enumerate(drafts, 1):
        res, cat = check(d)
        verdict = "FAIL" if any(l == "FAIL" for l, _ in res) else "WARN" if res else "PASS"
        failed += verdict == "FAIL"
        title = d["name"] or d["body"].splitlines()[0][:50] if d["body"] else "(empty)"
        print(f"Draft {i} [{cat}] {verdict}: {title}")
        for level, msg in res:
            print(f"    {level:4}  {msg}")
    print(f"\n{len(drafts)} drafts: {failed} would likely be rejected or recategorised, {len(drafts) - failed} pass "
          "the checks we can run. Final approval is WhatsApp's.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
