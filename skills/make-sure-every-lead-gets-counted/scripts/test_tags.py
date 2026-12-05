#!/usr/bin/env python3
"""Load the owner's pages in a headless browser, do each action in the count plan, and count the Meta Pixel and
Google tag hits each one sends.

Usage:
  python3 test_tags.py --base-url <site address> --plan <count-plan.json> [--json]
        [--stub-tags] [--let-hits-through]
        [--submit-test --confirm-url <form page url> --email <owner's email> [--phone <owner's number>]]

Needs Playwright for Python:  pip install playwright && python3 -m playwright install chromium

What it does:
  - opens every page in the plan and counts PageView (Meta) and page_view (GA4) hits;
  - "click" actions: clicks the first element matching the selector and counts the hits; a click that would leave
    the site (wa.me, tel:, another domain) is stopped after the hits are recorded;
  - "thank_you_page" actions: opens the thank-you page directly and counts the hits (nothing is submitted);
  - with --submit-test (only after the owner's yes): sends ONE enquiry named "TEST please ignore" with the owner's
    email through the real form, follows it to the page it lands on, and counts the hits there.
Hits to Meta and Google are recorded and then stopped by default, so the test adds nothing to the owner's reports.
--let-hits-through lets them reach Meta and Google (use it while Events Manager's Test Events or Tag Assistant is
open). --stub-tags serves stand-in copies of Meta's and Google's libraries and blocks every request that is not on
the site's own address: used by the pack's own test, so nothing leaves the computer. A stand-in only proves the page
CALLS the tags correctly, not what Meta or Google do with the hit.
Exit code: 0 = every action counted once, 1 = something not counted or counted twice, 2 = could not run.
"""
import argparse, json, re, sys, time
from urllib.parse import urlparse, parse_qs, urljoin

try:
    from playwright.sync_api import sync_playwright, Error as PWError
except ImportError:
    sys.exit("This test needs Playwright for Python. Install it with:\n"
             "  pip install playwright\n  python3 -m playwright install chromium")

TEST_NAME = "TEST please ignore"
TEST_MESSAGE = "TEST please ignore. Tracking test sent at the owner's request."

META_LIB = re.compile(r"^https://connect\.facebook\.net/.+/fbevents\.js")
GOOGLE_LIB = re.compile(r"^https://www\.googletagmanager\.com/(gtm\.js|gtag/js)\?")
META_HIT = re.compile(r"^https://(www\.)?facebook\.com/tr/?(\?|$)")
GA4_HIT = re.compile(r"^https://([a-z0-9-]+\.)*(google-analytics\.com|analytics\.google\.com)/g/collect")

# Stand-ins used only with --stub-tags. They turn each fbq('track') / gtag('event') call into one request in the
# same shape as the real hits (ev= for Meta, en= for GA4), so the counting code is the same in both modes.
STUB_META = r"""
(function(){var f=window.fbq; if(!f) return; var ids=[];
 function send(a){var c=a[0];
  if(c==='init'){if(ids.indexOf(a[1])<0)ids.push(a[1]);return;}
  if(c==='track'||c==='trackCustom'){ids.forEach(function(id){var u='https://www.facebook.com/tr/?id='+id+'&ev='+encodeURIComponent(a[1])
    +'&eid='+encodeURIComponent((a[3]&&a[3].eventID)||'')+'&cd='+encodeURIComponent(JSON.stringify(a[2]||{}))+'&r='+Math.random();
    new Image().src=u;});}}
 f.callMethod=function(){send(arguments);}; var q=f.queue||[]; f.queue=[]; q.forEach(send);})();
"""
STUB_GOOGLE = r"""
(function(){var tid=(document.currentScript&&document.currentScript.src.match(/id=([^&]+)/)||[])[1]||'';
 var dl=window.dataLayer=window.dataLayer||[];
 function isArgs(x){return Object.prototype.toString.call(x)==='[object Arguments]';}
 function handle(x){ if(isArgs(x)&&x[0]==='event'){var u='https://www.google-analytics.com/g/collect?v=2&tid='+tid+'&en='
   +encodeURIComponent(x[1])+'&ep='+encodeURIComponent(JSON.stringify(x[2]||{}))+'&r='+Math.random();
   new Image().src=u;}}
 dl.forEach(handle); var p=dl.push; dl.push=function(){for(var i=0;i<arguments.length;i++)handle(arguments[i]); return p.apply(dl,arguments);};})();
"""


def parse_hits(url, body):
    """Return a list of ('meta'|'ga4', event name, event id or '') found in one request."""
    out = []
    if META_HIT.match(url):
        q = parse_qs(urlparse(url).query)
        if body and "ev=" in body:
            q.update(parse_qs(body))
        for ev in q.get("ev", []):
            out.append(("meta", ev, (q.get("eid") or [""])[0]))
    elif GA4_HIT.match(url):
        q = parse_qs(urlparse(url).query)
        lines = [l for l in (body or "").splitlines() if "en=" in l]
        if lines:
            for l in lines:
                for en in parse_qs(l).get("en", []):
                    out.append(("ga4", en, ""))
        for en in q.get("en", []):
            out.append(("ga4", en, ""))
    return out


class Recorder:
    def __init__(self, site_origin, stub, let_through):
        self.origin, self.stub, self.let = site_origin, stub, let_through
        self.hits, self.libs, self.blocked, self.posts = [], set(), [], []

    def route(self, route, request):
        url = request.url
        o = urlparse(url)
        own = "%s://%s" % (o.scheme, o.netloc) == self.origin
        if own:
            if request.method == "POST":
                self.posts.append({"url": url, "body": request.post_data or ""})
            return route.continue_()
        hits = parse_hits(url, request.post_data if request.method == "POST" else "")
        if hits:
            self.hits.extend(hits)
            if self.let and not self.stub:
                return route.continue_()
            return route.fulfill(status=204, body="")
        if META_LIB.match(url):
            self.libs.add("meta")
            return route.fulfill(status=200, content_type="application/javascript", body=STUB_META) if self.stub else route.continue_()
        if GOOGLE_LIB.match(url):
            self.libs.add("google:" + (parse_qs(o.query).get("id") or [""])[0])
            return route.fulfill(status=200, content_type="application/javascript", body=STUB_GOOGLE) if self.stub else route.continue_()
        if request.is_navigation_request() and request.frame.parent_frame is None:
            self.blocked.append("left the site for %s (stopped after the hits were recorded)" % o.netloc)
            return route.abort()
        if self.stub:
            self.blocked.append("blocked %s (test mode: nothing leaves the computer)" % o.netloc)
            return route.abort()
        return route.continue_()

    def take(self):
        h, self.hits = self.hits, []
        return h


def count(hits, kind, name):
    return sum(1 for k, n, _ in hits if k == kind and n == name)


def verdict(n):
    return "counted once" if n == 1 else ("not counted" if n == 0 else "counted %d times" % n)


def settle(page, ms=1200):
    try:
        page.wait_for_load_state("load", timeout=15000)
    except PWError:
        pass
    page.wait_for_timeout(ms)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--stub-tags", action="store_true")
    ap.add_argument("--let-hits-through", action="store_true")
    ap.add_argument("--submit-test", action="store_true")
    ap.add_argument("--confirm-url")
    ap.add_argument("--email")
    ap.add_argument("--phone")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        plan = json.load(open(a.plan, encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit("Cannot run: could not read the plan (%s)" % e)
    base = a.base_url if a.base_url.endswith("/") else a.base_url + "/"
    bo = urlparse(base)
    origin = "%s://%s" % (bo.scheme, bo.netloc)
    pid, gid = plan.get("pixel_id"), plan.get("google_tag_id") or plan.get("gtm_id")
    form_actions = [x for x in plan.get("actions", []) if x.get("how") == "thank_you_page"]
    if a.submit_test:
        form_url = urljoin(base, form_actions[0].get("form_page", "")) if form_actions else None
        if not form_url or a.confirm_url != form_url or not a.email:
            print("Not sent: --submit-test needs --confirm-url equal to the form page (%s) and the owner's --email."
                  % form_url, file=sys.stderr)
            sys.exit(2)

    rec = Recorder(origin, a.stub_tags, a.let_hits_through)
    result = {"mode": ("stand-in tags, nothing leaves the computer" if a.stub_tags else
                       ("hits sent to Meta and Google" if a.let_hits_through else "hits recorded, then stopped")),
              "pages": [], "actions": [], "problems": [], "notes": []}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context()
        ctx.route("**/*", rec.route)
        page = ctx.new_page()

        for name in plan["pages"]:
            url = urljoin(base, name)
            rec.take()
            try:
                resp = page.goto(url, timeout=20000)
            except PWError as e:
                result["problems"].append("%s could not be opened (%s)" % (name, str(e).splitlines()[0]))
                continue
            if not resp or resp.status >= 400:
                result["problems"].append("%s answered %s" % (name, resp.status if resp else "nothing"))
                continue
            settle(page)
            h = rec.take()
            row = {"page": name}
            if pid:
                row["meta_PageView"] = count(h, "meta", "PageView")
                if row["meta_PageView"] != 1:
                    result["problems"].append("%s: Meta PageView %s" % (name, verdict(row["meta_PageView"])))
            if gid:
                row["google_tag_loaded"] = page.evaluate("() => !!document.querySelector('script[src*=\"googletagmanager.com\"]')")
                row["ga4_page_view"] = count(h, "ga4", "page_view")
                if not row["google_tag_loaded"]:
                    result["problems"].append("%s: the Google tag is not on the page" % name)
            row["other_events"] = sorted({"%s %s" % (k, n) for k, n, _ in h if n not in ("PageView", "page_view")})
            result["pages"].append(row)

        for act in plan.get("actions", []):
            r = {"action": act["name"], "how": act["how"]}
            rec.take()
            if act["how"] == "click":
                pages = plan["pages"] if act.get("page") == "*" else [act["page"]]
                done = False
                for name in pages:
                    page.goto(urljoin(base, name)); settle(page, 600); rec.take()
                    el = page.query_selector(act["selector"])
                    if not el:
                        continue
                    try:
                        el.click(timeout=5000)
                    except PWError:
                        pass
                    settle(page)
                    r["tested_on"] = name
                    done = True
                    break
                if not done:
                    r["result"] = "nothing on the pages matches %s" % act["selector"]
                    result["problems"].append("%s: %s" % (act["name"], r["result"]))
                    result["actions"].append(r); continue
            else:
                page.goto(urljoin(base, act["page"])); settle(page)
                r["tested_on"] = act["page"] + " (opened directly; nothing submitted)"
            h = rec.take()
            judge(r, h, act, pid, gid, result)
            result["actions"].append(r)

        if a.submit_test and form_actions:
            act = form_actions[0]
            r = {"action": act["name"] + " (TEST enquiry through the real form)", "how": "submit"}
            page.goto(a.confirm_url); settle(page, 600); rec.take()
            before = len(rec.posts)
            form = page.query_selector("form:has(input[type=email]), form:has(textarea), form")
            if not form:
                r["result"] = "no form found on %s" % a.confirm_url
                result["problems"].append(r["result"])
            else:
                for el in form.query_selector_all("input, textarea, select"):
                    t = (el.get_attribute("type") or "text").lower()
                    nm = ((el.get_attribute("name") or "") + " " + (el.get_attribute("id") or "")).lower()
                    if t in ("hidden", "submit", "button", "reset", "image", "file"):
                        continue
                    tag = el.evaluate("e => e.tagName.toLowerCase()")
                    if t == "email" or "mail" in nm:
                        el.fill(a.email)
                    elif t == "tel" or "phone" in nm or "mobile" in nm:
                        if a.phone: el.fill(a.phone)
                    elif tag == "textarea":
                        el.fill(TEST_MESSAGE)
                    elif tag == "select":
                        el.select_option(index=1) if el.evaluate("e => e.options.length > 1") else None
                    elif t in ("checkbox", "radio"):
                        if el.evaluate("e => e.required"): el.check()
                    else:
                        el.fill(TEST_NAME)
                btn = form.query_selector("button[type=submit], input[type=submit], button:not([type])")
                start = page.url
                try:
                    with page.expect_navigation(timeout=10000):
                        (btn.click() if btn else form.evaluate("f => f.requestSubmit()"))
                except PWError:
                    pass
                settle(page)
                h = rec.take()
                r["sent"] = len(rec.posts) - before
                r["landed_on"] = page.url
                r["tested_on"] = urlparse(page.url).path
                if page.url == start:
                    result["notes"].append("after the TEST enquiry the page did not change address: a thank-you page "
                                           "rule will not see it; the event must fire on the form's success message")
                judge(r, h, act, pid, gid, result)
                result["notes"].append("one TEST enquiry was sent: ask the owner to delete 'TEST please ignore' from "
                                       "their inbox or CRM")
            result["actions"].append(r)
        browser.close()

    result["blocked"] = sorted(set(rec.blocked))
    result["notes"].append("events in Meta Events Manager and GA4 reports are not checked by this script; "
                           "see the report's 'Confirm in your accounts' lines")
    result["verdict"] = "PASS" if not result["problems"] else "FAIL"
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print("Mode: %s\n" % result["mode"])
        for row in result["pages"]:
            print("page %-22s %s" % (row["page"], ", ".join("%s=%s" % (k, v) for k, v in row.items() if k != "page")))
        for r in result["actions"]:
            print("\n%s [%s]" % (r["action"], r.get("tested_on", "")))
            for k, v in r.items():
                if k not in ("action", "tested_on"):
                    print("  %s: %s" % (k, v))
        for x in result["problems"]:
            print("PROBLEM  " + x)
        for x in result["notes"] + result["blocked"]:
            print("NOTE     " + x)
        print("\nVerdict: " + result["verdict"])
    sys.exit(0 if result["verdict"] == "PASS" else 1)


def judge(r, h, act, pid, gid, result):
    if pid and act.get("meta_event"):
        n = count(h, "meta", act["meta_event"])
        r["meta_" + act["meta_event"]] = verdict(n)
        ids = [e for k, nm, e in h if k == "meta" and nm == act["meta_event"]]
        r["meta_event_id_sent"] = bool(ids and all(ids))
        if n != 1:
            result["problems"].append("%s: Meta %s %s" % (act["name"], act["meta_event"], verdict(n)))
    if gid and act.get("ga4_event"):
        n = count(h, "ga4", act["ga4_event"])
        r["ga4_" + act["ga4_event"]] = verdict(n)
        if n != 1:
            result["problems"].append("%s: GA4 %s %s" % (act["name"], act["ga4_event"], verdict(n)))


if __name__ == "__main__":
    main()
