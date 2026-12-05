#!/usr/bin/env python3
"""Load a contact form in a headless browser and report what a customer would hit. Optionally send one test enquiry.

Usage:
  python3 check_form.py <form-page-url> [--json]
  python3 check_form.py <form-page-url> --submit --confirm-url <the same url> --email <owner's email> \
      [--phone "+65 9123 4567"] [--json]

Needs Playwright for Python:  pip install playwright && python3 -m playwright install chromium
Without --submit nothing is sent: fields are filled in the browser to test what they accept, then cleared.
With --submit, one entry named "TEST please ignore" is sent with the owner's email. --confirm-url must repeat the URL
exactly, so a test entry is never sent to a page by mistake.
Exit code: 0 = no problem found, 1 = problems found, 2 = the page could not be loaded or checked.
"""
import json, re, sys

try:
    from playwright.sync_api import sync_playwright, Error as PWError
except ImportError:
    sys.exit("This check needs Playwright for Python. Install it with:\n"
             "  pip install playwright\n  python3 -m playwright install chromium")

TEST_NAME = "TEST please ignore"
TEST_MESSAGE = "TEST please ignore. This is a test of the contact form, sent at the owner's request."
PHONE_TRIES = ["+65 9123 4567", "9123 4567", "91234567", "+6591234567"]
NAME_TRIES = ["Ravi s/o Kumar", "Nurul Huda binte Ahmad", "Chloe O'Neil-Tan"]
SUCCESS = re.compile(r"thank|received|we('|’)?ll be in touch|get back to you|message (has been )?sent|submitted|success", re.I)
ERROR = re.compile(r"\berror\b|failed|went wrong|invalid|please (enter|fill|provide|check)|is required|try again", re.I)
CAPTCHA = re.compile(r"recaptcha|hcaptcha|turnstile|challenges\.cloudflare", re.I)

COLLECT = r"""
() => {
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const labelOf = el => {
    if (el.id) { const l = document.querySelector('label[for="' + CSS.escape(el.id) + '"]'); if (l) return l.innerText.trim(); }
    const w = el.closest('label'); if (w) return w.innerText.trim();
    return (el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.name || '').trim();
  };
  const forms = [...document.querySelectorAll('form')];
  const out = forms.map((f, i) => {
    const fields = [...f.querySelectorAll('input, textarea, select')]
      .filter(e => !['hidden', 'submit', 'button', 'reset', 'image'].includes((e.type || '').toLowerCase()))
      .map((e, j) => ({ idx: j, tag: e.tagName.toLowerCase(), type: (e.type || '').toLowerCase(), name: e.name || '',
        id: e.id || '', label: labelOf(e).slice(0, 80), required: e.required || e.getAttribute('aria-required') === 'true',
        pattern: e.getAttribute('pattern') || '', maxlength: e.maxLength > 0 ? e.maxLength : null,
        inputmode: e.getAttribute('inputmode') || '', visible: vis(e) }));
    const submits = [...f.querySelectorAll('button, input[type=submit], input[type=image]')]
      .filter(b => (b.tagName === 'BUTTON' ? (b.getAttribute('type') || 'submit') : b.type) !== 'button' || /send|submit|enquir|contact/i.test(b.innerText || b.value || ''))
      .map(b => (b.innerText || b.value || '').trim().slice(0, 40));
    return { index: i, action: f.getAttribute('action'), method: (f.getAttribute('method') || 'get').toLowerCase(),
             fields, submits, visible: vis(f) };
  });
  const iframes = [...document.querySelectorAll('iframe')].map(x => x.src).filter(Boolean);
  const captcha = !!document.querySelector('.g-recaptcha, .h-captcha, .cf-turnstile, [data-sitekey]');
  return { forms: out, iframes, captcha, text: document.body ? document.body.innerText.slice(0, 20000) : '' };
}
"""


def kind(f):
    s = " ".join([f["type"], f["name"], f["id"], f["label"]]).lower()
    if f["type"] == "email" or "mail" in s: return "email"
    if f["type"] == "tel" or re.search(r"phone|mobile|contact no|contact number|whatsapp|\bhp\b|handphone|tel", s): return "phone"
    if f["tag"] == "textarea" or re.search(r"message|enquiry|inquiry|comment|details|question", s): return "message"
    if re.search(r"name", s) and not re.search(r"company|business", s): return "name"
    return "other"


def field_locator(frame, form_idx, f):
    return frame.locator("form").nth(form_idx).locator(
        "input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=reset]):not([type=image]), textarea, select").nth(f["idx"])


def accepts(loc, value):
    loc.fill(value)
    ok, msg = loc.evaluate("e => [e.checkValidity(), e.validationMessage]")
    shown = loc.input_value()
    loc.fill("")
    return ok and shown == value, msg if not ok else ("cut to '%s'" % shown if shown != value else "")


def pick_form(found):
    best, score = None, -1
    for frame, data in found:
        for fm in data["forms"]:
            vis = [f for f in fm["fields"] if f["visible"]]
            kinds = {kind(f) for f in vis}
            if len(vis) <= 1 and not kinds & {"email", "phone", "message"}:
                continue  # a search box or newsletter field
            sc = len(vis) + 5 * len(kinds & {"email", "phone", "message"})
            if sc > score:
                best, score = (frame, fm), sc
    return best


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__.strip()); return 2
    url, as_json, submit = a[0], "--json" in a, "--submit" in a
    def opt(k):
        return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
    if submit:
        if opt("--confirm-url") != url:
            sys.exit("Not sent: --confirm-url must repeat the form URL exactly. Only send a test to a page the owner named.")
        if not opt("--email") or "@" not in opt("--email"):
            sys.exit("Not sent: --email must be the owner's own email address, so the test reply goes to them.")
    R = {"url": url, "findings": [], "notes": [], "form": None, "submitted": False, "verdict": None}
    def find(sev, msg): R["findings" if sev == "FAIL" else "notes"].append(msg)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            page.goto(url, wait_until="load", timeout=30000)
            try:
                page.wait_for_load_state("networkidle", timeout=8000)
            except PWError:
                pass
        except PWError as e:
            print("COULD NOT LOAD the page: %s. Nothing was checked." % str(e).splitlines()[0]); browser.close(); return 2
        found = []
        for fr in page.frames:
            try:
                found.append((fr, fr.evaluate(COLLECT)))
            except PWError:
                R["notes"].append("a frame from %s could not be read" % fr.url)
        top = found[0][1] if found else {"iframes": [], "captcha": False, "text": ""}
        choice = pick_form(found)
        if not choice:
            R["verdict"] = "FAIL"
            find("FAIL", "no contact form was found on the page as loaded")
            if top["iframes"]:
                find("NOTE", "the page has embedded frames from: %s. The form may be inside one that did not load, or appear only after a click" % ", ".join(sorted({re.sub(r'^(https?://[^/]+).*', r'\1', s) for s in top['iframes']})))
            return report(R, as_json, browser)
        frame, fm = choice
        if frame != page.main_frame:
            find("NOTE", "the form is inside an embedded frame from %s (common with site builders and form services)" % re.sub(r"^(https?://[^/]+).*", r"\1", frame.url))
        vis = [f for f in fm["fields"] if f["visible"]]
        R["form"] = {"frame": frame.url, "action": fm["action"], "method": fm["method"], "submit_buttons": fm["submits"],
                     "fields": [{"label": f["label"], "kind": kind(f), "required": f["required"], "pattern": f["pattern"],
                                 "maxlength": f["maxlength"]} for f in vis]}
        req = [f for f in vis if f["required"]]
        R["form"]["required_count"] = len(req)
        if len(req) > 5:
            find("NOTE", "%d fields are required (%s). Each one is another thing a customer must fill before they can reach you" % (len(req), ", ".join(f["label"] or f["name"] for f in req)))
        if not fm["submits"]:
            find("FAIL", "the form has no submit button a customer can press")
        if not fm["action"] or fm["action"].strip() in ("#", "") or fm["action"].startswith("javascript:"):
            find("NOTE", "the form has no address to send to (action '%s'): it relies on the page's script. Only a test submission shows where it goes" % (fm["action"] or ""))
        if any(CAPTCHA.search(s) for s in top["iframes"]) or top["captcha"] or any(d.get("captcha") for _, d in found):
            find("NOTE", "the form uses a CAPTCHA, which blocks automated test submissions. Send the test by hand")
        for f in vis:
            k, loc = kind(f), field_locator(frame, fm["index"], f)
            tries = PHONE_TRIES if k == "phone" else NAME_TRIES if k == "name" else ["tan.weiming@example.com.sg"] if k == "email" else []
            if f["tag"] == "select" or f["type"] in ("checkbox", "radio", "file"):
                continue
            bad = []
            for v in tries:
                try:
                    ok, why = accepts(loc, v)
                except PWError:
                    ok, why = True, ""
                if not ok:
                    bad.append("'%s'%s" % (v, " (%s)" % why if why else ""))
            if bad:
                find("FAIL", "the %s field '%s' rejects a normal answer: %s" % (k, f["label"] or f["name"], "; ".join(bad)))
        if submit:
            R["submitted"] = True
            submit_test(page, frame, fm, vis, opt("--email"), opt("--phone"), R, find)
        R["verdict"] = "FAIL" if R["findings"] else "PASS"
        return report(R, as_json, browser)


def submit_test(page, frame, fm, vis, email, phone, R, find):
    sent, failed = [], []
    page.on("request", lambda r: sent.append((r.method, r.url)) if r.method in ("POST", "PUT") or (r.resource_type == "document" and r.url != page.url) else None)
    page.on("response", lambda r: failed.append((r.status, r.url)) if r.request.method in ("POST", "PUT") and r.status >= 400 else None)
    filled = []
    for f in vis:
        loc = field_locator(frame, fm["index"], f)
        k = kind(f)
        try:
            if f["tag"] == "select":
                if f["required"]:
                    opts = [o for o in loc.evaluate("e => [...e.options].map(o => o.value)") if o]
                    if opts: loc.select_option(opts[0]); filled.append("%s: first option" % (f["label"] or f["name"]))
            elif f["type"] in ("checkbox", "radio"):
                if f["required"]: loc.check(); filled.append("%s: ticked" % (f["label"] or f["name"]))
            elif k == "email": loc.fill(email)
            elif k == "phone":
                if phone: loc.fill(phone)
                elif f["required"]:
                    find("FAIL", "not sent: the phone field is required and no --phone was given (use the owner's own number)"); return
            elif k == "name": loc.fill(TEST_NAME)
            elif k == "message": loc.fill(TEST_MESSAGE)
            elif f["required"]: loc.fill("TEST")
        except PWError as e:
            find("NOTE", "could not fill '%s': %s" % (f["label"] or f["name"], str(e).splitlines()[0]))
    if filled: R["notes"].append("also filled to submit: " + "; ".join(filled))
    before_url, before_text = page.url, frame.evaluate("() => document.body.innerText")
    btn = frame.locator("form").nth(fm["index"]).locator("button:not([type=button]), input[type=submit], input[type=image]").first
    try:
        btn.click(timeout=5000)
    except PWError:
        find("FAIL", "the submit button could not be pressed"); return
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except PWError:
        pass
    page.wait_for_timeout(1500)
    target = page.main_frame if page.url != before_url else frame
    try:
        after_text = target.evaluate("() => document.body.innerText")
        invalid = frame.evaluate("() => [...document.querySelectorAll('form :invalid')].map(e => e.name || e.id)") if target is frame else []
    except PWError:
        after_text, invalid = "", []
    new_text = after_text.replace(before_text, "") if target is frame else after_text
    R["after_submit"] = {"requests_sent": len(sent), "errors": failed, "page_changed": page.url != before_url,
                         "new_text": new_text.strip()[:300]}
    if invalid:
        find("FAIL", "the browser refused to send: these fields were still invalid after filling: %s" % ", ".join(invalid))
    elif failed:
        find("FAIL", "the form was sent but the server answered with an error (%s)" % ", ".join(str(s) for s, _ in failed))
    elif not sent and page.url == before_url:
        find("FAIL", "pressing submit sent nothing and the page did not change: the enquiry goes nowhere")
    elif ERROR.search(new_text) and not SUCCESS.search(new_text):
        find("FAIL", "after submitting, the page shows an error: '%s'" % new_text.strip()[:120])
    elif not SUCCESS.search(new_text):
        find("FAIL", "the form was sent, but no thank-you or confirmation message appeared: a customer cannot tell it worked")
    else:
        line = next((l for l in new_text.splitlines() if SUCCESS.search(l)), "")
        R["notes"].append("sent, and the page then showed: '%s'" % line.strip()[:120])
    R["notes"].append("now check that the test enquiry reached the owner's inbox or CRM: not checked by this script")


def report(R, as_json, browser):
    browser.close()
    if as_json:
        print(json.dumps(R, indent=2, ensure_ascii=False))
    else:
        print("Form check: %s" % R["url"])
        if R["form"]:
            f = R["form"]
            print("Form: %d fields, %d required; submit button: %s; sends to: %s (%s)" % (
                len(f["fields"]), f["required_count"], ", ".join(f["submit_buttons"]) or "none", f["action"] or "(page script)", f["method"]))
            for x in f["fields"]:
                print("  - %s [%s]%s%s" % (x["label"] or "(no label)", x["kind"], " required" if x["required"] else "",
                                           " pattern=%s" % x["pattern"] if x["pattern"] else ""))
        print("Test enquiry sent: %s" % ("yes" if R["submitted"] else "no (inspection only)"))
        for m in R["findings"]: print("FAIL  " + m)
        for m in R["notes"]: print("NOTE  " + m)
        print("RESULT: %s" % R["verdict"])
    return 0 if R["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
