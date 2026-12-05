#!/usr/bin/env python3
"""Audit a site's Meta Pixel and GA4 tracking: missing events, double counts and broken campaign tags (UTM).

Usage:
  python3 audit_tracking.py <plan.json> [--base http://127.0.0.1:8000] [--site-dir <local copy of the site code>]
        [--out <folder>] [--json] [--local-only --tag-stubs <folder>]
        [--ga4-fixture <file>] [--gtm-fixture <file>] [--live]
        [--apply --confirm-site-dir <the same folder as --site-dir>]

Needs Playwright for Python:  pip install playwright && python3 -m playwright install chromium

What it does
  1. Loads each page in the plan in a headless browser and records every request to Meta (facebook.com/tr) and to
     Google Analytics (*.google-analytics.com, analytics.google.com, path /g/collect). Those requests are answered
     inside the browser and never reach Meta or Google, so the audit adds no visits to the owner's reports.
  2. Checks the ad links and the links on each page for broken campaign tags (UTM), and follows each ad link once to
     see whether a redirect drops the tags.
  3. With --site-dir, finds where each problem lives in the code and writes the fixes it can make safely as a
     unified diff (fixes.diff). Nothing is changed unless --apply and --confirm-site-dir (the same folder) are given.
  4. Optional reads: --ga4-fixture / --gtm-fixture read saved API answers (no account needed). --live reads the GA4
     Data API and the Tag Manager API, only if GOOGLE_OAUTH_ACCESS_TOKEN and GA4_PROPERTY_ID (or GTM_WORKSPACE_PATH)
     are set in the environment. The token is never printed.

--local-only (for tests): every request that is not to localhost is stopped, and --tag-stubs serves stand-in tag
scripts instead of Meta's and Google's. Exit code: 0 no problems, 1 problems found, 2 nothing could be checked.
"""
import argparse, difflib, json, os, re, sys, urllib.parse, urllib.request

TRACK_HOSTS_META = ("facebook.com",)
GA_HOST = re.compile(r"(^|\.)google-analytics\.com$|^analytics\.google\.com$")
UTM_KNOWN = ["utm_id", "utm_source", "utm_medium", "utm_campaign", "utm_source_platform", "utm_term",
             "utm_content", "utm_creative_format", "utm_marketing_tactic"]
UTM_REQUIRED = ["utm_source", "utm_medium", "utm_campaign"]
CODE_EXT = (".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".vue", ".php", ".liquid", ".njk", ".hbs", ".astro",
            ".svelte", ".erb", ".twig")
SKIP_DIRS = {"node_modules", ".git", ".next", "dist", "build", "vendor", ".cache"}
PAID_MEDIUMS = {"cpc", "ppc", "paid", "paid_social", "paidsocial", "paid-social", "display", "cpm"}


# ---------------------------------------------------------------- request classification

def classify(url, post_body=""):
    """Return a list of hits ({platform, id, event, eid}) carried by one request, or []."""
    u = urllib.parse.urlsplit(url)
    host = (u.hostname or "").lower()
    q = urllib.parse.parse_qs(u.query, keep_blank_values=True)
    one = lambda d, k: (d.get(k) or [""])[0]
    if host.endswith(TRACK_HOSTS_META) and u.path.rstrip("/") == "/tr":
        b = urllib.parse.parse_qs(post_body or "", keep_blank_values=True)
        d = {**b, **q}
        return [{"platform": "meta", "id": one(d, "id"), "event": one(d, "ev"), "eid": one(d, "eid")}]
    if GA_HOST.search(host) and u.path.endswith("/g/collect"):
        hits = []
        lines = [l for l in (post_body or "").splitlines() if l.strip()] or [""]
        for line in lines:  # a POST can carry several events, one per line
            d = {**q, **urllib.parse.parse_qs(line, keep_blank_values=True)}
            if one(d, "en"):
                hits.append({"platform": "ga4", "id": one(q, "tid") or one(d, "tid"), "event": one(d, "en"), "eid": ""})
        return hits
    return []


def is_local(host):
    return host in ("localhost", "127.0.0.1", "::1") or host.endswith(".localhost")


# ---------------------------------------------------------------- UTM checks

def utm_problems(link):
    """Problems with the campaign tags on one link. [] if the link has no utm_ tags at all."""
    probs, fixed = [], link
    if "utm_" not in link:
        return [], None
    if link.count("?") > 1:
        probs.append("a second '?' inside the link: everything after it is read as part of the previous value")
        head, _, tail = link.partition("?")
        fixed = head + "?" + tail.replace("?", "&")
    if re.search(r"\s", link):
        probs.append("spaces inside the link")
    u = urllib.parse.urlsplit(fixed.replace(" ", "%20"))
    pairs = urllib.parse.parse_qsl(u.query, keep_blank_values=True)
    keys = [k for k, _ in pairs]
    new_pairs, can_fix = [], True
    for k, v in pairs:
        nk = k
        if k.lower().startswith("utm") and k not in UTM_KNOWN:
            close = difflib.get_close_matches(k.lower(), UTM_KNOWN, n=1, cutoff=0.8)
            if close:
                probs.append("'%s' is not a campaign tag Google reads; it looks like '%s'" % (k, close[0]))
                nk = close[0]
            else:
                probs.append("'%s' is not a campaign tag Google reads" % k)
        nv = v
        if nk.startswith("utm_"):
            if v == "":
                probs.append("'%s' is empty" % nk)
            if v != v.lower():
                probs.append("'%s=%s' has capital letters: Google treats 'Facebook' and 'facebook' as two sources" % (nk, v))
            nv = re.sub(r"\s+", "_", v.strip().lower())
        new_pairs.append((nk, nv))
    seen = {}
    for k, v in new_pairs:
        if k in seen and seen[k] != v:
            probs.append("'%s' appears twice with different values" % k); can_fix = False
        seen[k] = v
    missing = [k for k in UTM_REQUIRED if k not in seen]
    if missing:
        probs.append("missing %s (Google asks for utm_source, utm_medium and utm_campaign on every tagged link)" % ", ".join(missing))
        can_fix = False
    if not probs:
        return [], None
    dedup, out = set(), []
    for k, v in new_pairs:
        if (k, v) not in dedup:
            dedup.add((k, v)); out.append((k, v))
    suggestion = urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, urllib.parse.urlencode(out), u.fragment))
    return probs, (suggestion if can_fix else None)


# ---------------------------------------------------------------- browser

def load_pages(plan, base, local_only, stubs):
    try:
        from playwright.sync_api import sync_playwright, Error as PWError
    except ImportError:
        sys.exit("This audit needs Playwright for Python. Install it with:\n"
                 "  pip install playwright\n  python3 -m playwright install chromium")
    pages_out, redirects, external_let_through = [], [], []

    def sub(x):
        return x.replace("{BASE}", base.rstrip("/")) if base else x

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context()
        current = {"hits": [], "stopped": []}

        def handler(route):
            req = route.request
            u = urllib.parse.urlsplit(req.url)
            host = (u.hostname or "").lower()
            body = ""
            try:
                body = req.post_data or ""
            except Exception:
                body = ""
            hits = classify(req.url, body)
            if hits:
                current["hits"].extend(hits)
                return route.fulfill(status=204, body="")  # answered here; never reaches Meta or Google
            if stubs and host == "connect.facebook.net" and u.path.endswith("fbevents.js"):
                return route.fulfill(status=200, content_type="application/javascript",
                                     body=open(os.path.join(stubs, "fbevents.js")).read())
            if stubs and host == "www.googletagmanager.com" and u.path.startswith("/gtag/js"):
                return route.fulfill(status=200, content_type="application/javascript",
                                     body=open(os.path.join(stubs, "gtag.js")).read())
            if is_local(host) or u.scheme in ("data", "blob", "about"):
                return route.continue_()
            if local_only:
                current["stopped"].append(req.url)
                return route.abort()
            external_let_through.append(req.url)
            return route.continue_()

        ctx.route("**/*", handler)
        for entry in plan.get("pages", []):
            url = sub(entry["url"])
            current["hits"], current["stopped"] = [], []
            page = ctx.new_page()
            rec = {"url": url, "expect": entry.get("expect", {}), "fires": entry.get("fires", "on_load"),
                   "status": None, "error": None, "links": []}
            try:
                resp = page.goto(url, wait_until="load", timeout=30000)
                rec["status"] = resp.status if resp else None
                try:
                    page.wait_for_load_state("networkidle", timeout=8000)
                except PWError:
                    pass
                page.wait_for_timeout(1200)
                rec["links"] = page.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))")
                rec["final_url"] = page.url
            except PWError as e:
                rec["error"] = str(e).splitlines()[0][:200]
            rec["hits"] = list(current["hits"])
            rec["stopped_requests"] = list(current["stopped"])
            pages_out.append(rec)
            page.close()
        for link in plan.get("ad_links", []):
            link = sub(link)
            page = ctx.new_page()
            r = {"link": link, "final_url": None, "error": None}
            try:
                page.goto(link, wait_until="load", timeout=30000)
                r["final_url"] = page.url
            except PWError as e:
                r["error"] = str(e).splitlines()[0][:200]
            redirects.append(r)
            page.close()
        browser.close()
    return pages_out, redirects, external_let_through


# ---------------------------------------------------------------- findings

def judge(plan, pages, redirects):
    findings = []
    pixel_id, ga4_id = plan.get("meta_pixel_id", ""), plan.get("ga4_id", "")

    def add(code, page, detail, **kw):
        findings.append(dict(code=code, page=page, detail=detail, **kw))

    for pg in pages:
        url = pg["url"]
        if pg["error"] or (pg["status"] and pg["status"] >= 400):
            add("NOT_LOADED", url, "the page did not load (%s): not judged" % (pg["error"] or "HTTP %s" % pg["status"]))
            continue
        hits = pg["hits"]
        if not hits:
            add("NO_EVENT", url, "no Meta Pixel and no GA4 request at all on page load")
        for plat, owner_id, label in (("meta", pixel_id, "Meta Pixel"), ("ga4", ga4_id, "GA4")):
            ph = [h for h in hits if h["platform"] == plat]
            if hits and not ph:
                add("NO_TAG", url, "no %s request on page load" % label, platform=plat)
            others = sorted({h["id"] for h in ph if owner_id and h["id"] != owner_id})
            if others:
                add("OTHER_ID", url, "%s requests also go to %s, which is not the ID you gave (%s)" % (
                    label, ", ".join(others), owner_id), platform=plat, ids=others)
            counts = {}
            for h in ph:
                counts.setdefault((h["id"], h["event"]), []).append(h["eid"])
            for (hid, ev), eids in counts.items():
                if len(eids) < 2:
                    continue
                if all(eids) and len(set(eids)) == 1:
                    add("SAME_EVENT_ID_TWICE", url, "%s '%s' sent %d times with the same event ID: may be counted "
                        "once; not checked" % (label, ev, len(eids)), platform=plat, event=ev)
                else:
                    add("DOUBLE_FIRE", url, "%s '%s' sent %d times on one page load (to %s): counted %d times" % (
                        label, ev, len(eids), hid, len(eids)), platform=plat, event=ev, times=len(eids), id=hid)
            sent = {h["event"] for h in ph}
            for ev in pg["expect"].get(plat, []):
                if ev in sent:
                    continue
                if pg["fires"] == "on_submit":
                    add("NOT_TESTED_ON_SUBMIT", url, "%s '%s' fires when the form is sent: not tested by this audit" % (
                        label, ev), platform=plat, event=ev)
                elif ph:
                    add("MISSING_EVENT", url, "%s '%s' was expected on this page and was not sent" % (label, ev),
                        platform=plat, event=ev)
        for link in pg["links"]:
            probs, fix = utm_problems(link)
            if probs:
                add("BROKEN_UTM", url, "link %s: %s" % (link, "; ".join(probs)), link=link, suggestion=fix)
    for r in redirects:
        probs, fix = utm_problems(r["link"])
        if probs:
            add("BROKEN_UTM", "ad link", "ad link %s: %s" % (r["link"], "; ".join(probs)), link=r["link"], suggestion=fix)
        if r["error"]:
            add("NOT_LOADED", r["link"], "the ad link did not load (%s): not judged" % r["error"])
            continue
        before = {k for k, _ in urllib.parse.parse_qsl(urllib.parse.urlsplit(r["link"]).query) if k.startswith("utm_")}
        after = {k for k, _ in urllib.parse.parse_qsl(urllib.parse.urlsplit(r["final_url"] or "").query) if k.startswith("utm_")}
        lost = sorted(before - after)
        if before and lost:
            add("UTM_LOST_IN_REDIRECT", "ad link", "ad link %s lands on %s: the redirect drops %s" % (
                r["link"], r["final_url"], ", ".join(lost)), link=r["link"])
    return findings


# ---------------------------------------------------------------- the site's code

def code_files(site_dir):
    for root, dirs, files in os.walk(site_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(CODE_EXT):
                yield os.path.join(root, f)


def call_re(plat, event, pid=None):
    if plat == "meta":
        if event == "PageView":  # the base code's init is what usually gets pasted twice
            return re.compile(r"fbq\(\s*['\"]track['\"]\s*,\s*['\"]PageView['\"]\s*\)\s*;?")
        return re.compile(r"fbq\(\s*['\"]track(?:Custom)?['\"]\s*,\s*['\"]%s['\"][^)]*\)\s*;?" % re.escape(event))
    if event == "page_view":
        return re.compile(r"gtag\(\s*['\"]config['\"]\s*,\s*['\"]%s['\"][^)]*\)\s*;?" % re.escape(pid or "G-[A-Z0-9]+"))
    return re.compile(r"gtag\(\s*['\"]event['\"]\s*,\s*['\"]%s['\"][^)]*\)\s*;?" % re.escape(event))


def page_file(site_dir, url):
    path = urllib.parse.urlsplit(url).path.strip("/")
    for cand in ([path] if path.endswith((".html", ".htm")) else []) + [
            (path + ".html") if path else "index.html", os.path.join(path, "index.html")]:
        full = os.path.join(site_dir, cand)
        if cand and os.path.isfile(full):
            return full
    return None


def plan_fixes(findings, site_dir, plan):
    """Attach a code location and, where safe, a new file text. Returns {path: new_text}."""
    texts, changed = {}, {}

    def text(path):
        if path not in texts:
            texts[path] = open(path, encoding="utf-8", errors="replace").read()
        return changed.get(path, texts[path])

    rel = lambda p: os.path.relpath(p, site_dir)
    for f in findings:
        code = f["code"]
        if code == "DOUBLE_FIRE":
            rx = call_re(f["platform"], f["event"], f.get("id"))
            own = page_file(site_dir, f["page"])
            where = []
            for path in ([own] if own else list(code_files(site_dir))):
                for m in rx.finditer(text(path)):
                    where.append((path, text(path).count("\n", 0, m.start()) + 1, m))
            f["where"] = ["%s line %d" % (rel(p), n) for p, n, _ in where]
            files = {p for p, _, _ in where}
            if own and len(where) < 2:
                shared = [rel(p) for p in code_files(site_dir) if p != own and rx.search(text(p))
                          and not p.endswith((".html", ".htm"))][:5]
                f["fix"] = ("found %d time(s) in %s; the other copy comes from a shared file (%s), Tag Manager or a "
                            "plugin: remove one by hand" % (len(where), rel(own), ", ".join(shared) or "none found in the code"))
            elif len(where) >= 2 and len(files) == 1:
                path = where[0][0]
                lines = text(path).split("\n")
                first_line = lines[where[0][1] - 1].strip()
                drop = [n for _, n, _ in where[1:] if lines[n - 1].strip() == first_line]
                if drop:
                    changed[path] = "\n".join(l for i, l in enumerate(lines, 1) if i not in drop)
                    f["fix"] = "remove the repeated line(s) %s in %s" % (", ".join(map(str, drop)), rel(path))
                else:
                    f["fix"] = "the call appears twice in %s but not as a repeated line: remove one by hand" % rel(path)
            elif len(files) > 1:
                f["fix"] = "sent from two files (%s): keep one, by hand" % "; ".join(f["where"])
            elif where:
                f["fix"] = ("only one call in the code, but it was sent %d times: the other comes from Tag Manager "
                            "or a plugin; check those" % f["times"])
            else:
                f["fix"] = "not found in the code: it comes from Tag Manager or a plugin; check those"
        elif code == "MISSING_EVENT":
            path = page_file(site_dir, f["page"])
            if not path:
                f["fix"] = "could not match this page to a file in the code: add the event by hand"
                continue
            plat, ev = f["platform"], f["event"]
            anchor = call_re(plat, "PageView" if plat == "meta" else "page_view", plan.get("ga4_id"))
            m = anchor.search(text(path))
            if not m:
                f["fix"] = "the tag's base code is not in %s: add the event by hand" % rel(path)
                continue
            call = "fbq('track', '%s');" % ev if plat == "meta" else "gtag('event', '%s');" % ev
            t = text(path)
            sep = "" if m.group(0).endswith(";") else ";"
            changed[path] = t[:m.end()] + sep + " " + call + t[m.end():]
            f["fix"] = "add %s after the page-view call in %s (fires on page load)" % (call, rel(path))
        elif code == "NOT_TESTED_ON_SUBMIT":
            rx = call_re(f["platform"], f["event"])
            where = []
            for p in code_files(site_dir):
                text(p)
                where += ["%s line %d" % (rel(p), texts[p].count("\n", 0, m.start()) + 1) for m in rx.finditer(texts[p])]
            f["where"] = where
            f["fix"] = ("the call is in the code (%s); whether it fires on a real enquiry is tested by Make Sure Every "
                        "Lead Gets Counted" % "; ".join(where)) if where else \
                       "the call is not in the code (it may be in Tag Manager): Make Sure Every Lead Gets Counted adds and tests it"
        elif code == "BROKEN_UTM" and f.get("page") != "ad link":
            hits = [p for p in code_files(site_dir) if f["link"] in text(p)]
            f["where"] = [rel(p) for p in hits]
            if f.get("suggestion") and hits:
                for p in hits:
                    changed[p] = text(p).replace(f["link"], f["suggestion"])
                f["fix"] = "change the link to %s" % f["suggestion"]
            elif not f.get("suggestion"):
                f["fix"] = "needs a value only the owner can choose (source, medium or campaign): fix by hand"
            else:
                f["fix"] = "link not found in the code: fix where it is written (page builder or CMS)"
        elif code == "BROKEN_UTM":
            f["fix"] = ("change the ad's link to %s in the ad platform" % f["suggestion"]) if f.get("suggestion") \
                else "needs a value only the owner can choose: fix in the ad platform"
        elif code == "UTM_LOST_IN_REDIRECT":
            f["fix"] = "make the redirect keep the query string (server or host redirect rule): by hand"
        elif code in ("NO_EVENT", "NO_TAG"):
            f["fix"] = "install the tag: Make Sure Every Lead Gets Counted does this"
    return {p: t for p, t in changed.items() if t != texts[p]}, texts


def make_diff(changed, texts, site_dir):
    out = []
    for p in sorted(changed):
        r = os.path.relpath(p, site_dir)
        out.extend(difflib.unified_diff(texts[p].splitlines(True), changed[p].splitlines(True), "a/" + r, "b/" + r))
    return "".join(out)


# ---------------------------------------------------------------- GA4 and GTM reads

def ga4_rows(resp):
    dims = [h["name"] for h in resp.get("dimensionHeaders", [])]
    mets = [h["name"] for h in resp.get("metricHeaders", [])]
    for row in resp.get("rows", []):
        d = dict(zip(dims, [v.get("value", "") for v in row.get("dimensionValues", [])]))
        d.update(zip(mets, [float(v.get("value") or 0) for v in row.get("metricValues", [])]))
        yield d


def judge_ga4(resp, least_sessions=100):
    rows = list(ga4_rows(resp))
    total = sum(r.get("sessions", 0) for r in rows)
    out = {"sessions": int(total), "findings": []}
    if total < least_sessions:
        out["findings"].append("not enough data: %d sessions in the period (the least is %d)" % (total, least_sessions))
        return out
    groups = {}
    for r in rows:
        groups.setdefault((r.get("sessionSource", "").lower(), r.get("sessionMedium", "").lower()), []).append(r)
    for (s, m), rs in groups.items():
        spellings = sorted({(r.get("sessionSource"), r.get("sessionMedium")) for r in rs})
        if len(spellings) > 1:
            out["findings"].append("one source split by capital letters: %s (%d sessions in all)" % (
                " and ".join("%s / %s" % x for x in spellings), sum(r["sessions"] for r in rs)))
    for r in rows:
        if r.get("sessionMedium", "").lower().replace(" ", "_") in PAID_MEDIUMS and r.get("sessionCampaignName") in ("(not set)", ""):
            out["findings"].append("%d paid sessions (%s / %s) have no campaign name" % (
                r["sessions"], r.get("sessionSource"), r.get("sessionMedium")))
    return out


def judge_gtm(resp):
    tags = [t for t in resp.get("tag", []) if not t.get("paused")]
    out = {"tags": len(tags), "findings": []}
    seen = {}
    for t in tags:
        html = " ".join(str(p.get("value", "")) for p in t.get("parameter", []) if p.get("key") == "html")
        sig = (t.get("type"), tuple(sorted(t.get("firingTriggerId", []))),
               tuple(sorted(re.findall(r"fbq\(\s*['\"](?:init|track)['\"]\s*,\s*['\"]([^'\"]+)", html))))
        seen.setdefault(sig, []).append(t.get("name", t.get("tagId")))
    for sig, names in seen.items():
        if len(names) > 1:
            out["findings"].append("tags that look the same and fire on the same trigger: %s" % ", ".join(names))
    return out


def live_get(url, token, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
                                 method="POST" if body else "GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("plan")
    ap.add_argument("--base", default="")
    ap.add_argument("--site-dir")
    ap.add_argument("--out", default="tracking-audit")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--local-only", action="store_true")
    ap.add_argument("--tag-stubs")
    ap.add_argument("--ga4-fixture")
    ap.add_argument("--gtm-fixture")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--confirm-site-dir")
    ap.add_argument("--no-browser", action="store_true", help="skip page loads (only the GA4/GTM reads)")
    a = ap.parse_args()

    if a.apply and (not a.site_dir or not a.confirm_site_dir or
                    os.path.realpath(a.site_dir) != os.path.realpath(a.confirm_site_dir)):
        sys.exit("Not applied: --apply needs --site-dir and --confirm-site-dir naming the same folder.")
    plan = json.load(open(a.plan))
    notes = []
    pages, redirects, let_through = ([], [], []) if a.no_browser else load_pages(plan, a.base, a.local_only, a.tag_stubs)
    findings = judge(plan, pages, redirects)
    diff, applied = "", False
    if a.site_dir:
        changed, texts = plan_fixes(findings, a.site_dir, plan)
        diff = make_diff(changed, texts, a.site_dir)
        if a.apply and changed:
            for p, t in changed.items():
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(t)
            applied = True
    else:
        notes.append("no --site-dir given: problems are listed, but no code changes are written")

    ga4 = gtm = None
    if a.ga4_fixture:
        ga4 = judge_ga4(json.load(open(a.ga4_fixture)))
    if a.gtm_fixture:
        gtm = judge_gtm(json.load(open(a.gtm_fixture)))
    if a.live:
        tok = os.environ.get("GOOGLE_OAUTH_ACCESS_TOKEN")
        prop, ws = os.environ.get("GA4_PROPERTY_ID"), os.environ.get("GTM_WORKSPACE_PATH")
        if not tok:
            notes.append("--live: GOOGLE_OAUTH_ACCESS_TOKEN is not set, so GA4 and Tag Manager were not read")
        else:
            if prop:
                body = {"dateRanges": [{"startDate": "28daysAgo", "endDate": "yesterday"}],
                        "dimensions": [{"name": n} for n in ("sessionSource", "sessionMedium", "sessionCampaignName")],
                        "metrics": [{"name": "sessions"}]}
                try:
                    ga4 = judge_ga4(live_get("https://analyticsdata.googleapis.com/v1beta/properties/%s:runReport" % prop, tok, body))
                except Exception as e:
                    notes.append("GA4 Data API read failed: %s" % str(e)[:120])
            if ws:
                try:
                    gtm = judge_gtm(live_get("https://tagmanager.googleapis.com/tagmanager/v2/%s/tags" % ws, tok))
                except Exception as e:
                    notes.append("Tag Manager API read failed: %s" % str(e)[:120])

    os.makedirs(a.out, exist_ok=True)
    if diff:
        open(os.path.join(a.out, "fixes.diff"), "w").write(diff)
    result = {"pages": pages, "ad_links": redirects, "findings": findings, "diff": diff, "applied": applied,
              "ga4": ga4, "gtm": gtm, "external_requests_let_through": let_through, "notes": notes}
    json.dump(result, open(os.path.join(a.out, "audit.json"), "w"), indent=2)
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        for pg in pages:
            ev = ", ".join("%s:%s" % (h["platform"], h["event"]) for h in pg["hits"]) or "none"
            print("PAGE %s  status=%s  events: %s" % (pg["url"], pg["status"], ev))
        for f in findings:
            print("%-22s [%s] %s%s" % (f["code"], f["page"], f["detail"],("\n%22s fix: %s" % ("", f["fix"])) if f.get("fix") else ""))
        for block, name in ((ga4, "GA4"), (gtm, "Tag Manager")):
            for x in (block or {}).get("findings", []):
                print("%-22s %s" % (name, x))
        for n in notes:
            print("NOTE", n)
        print(("\nApplied the changes above." if applied else "\nDry run: nothing changed. Fixes are in %s" %
               os.path.join(a.out, "fixes.diff")) if diff else "\nNo code changes proposed.")
    loaded = [p for p in pages if not p["error"] and (p["status"] or 0) < 400]
    if pages and not loaded:
        sys.exit(2)
    sys.exit(1 if findings or (ga4 and ga4["findings"]) or (gtm and gtm["findings"]) else 0)


if __name__ == "__main__":
    main()
