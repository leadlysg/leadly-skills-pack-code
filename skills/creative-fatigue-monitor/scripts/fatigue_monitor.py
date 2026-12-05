#!/usr/bin/env python3
"""Creative fatigue monitor: daily ad rows from Meta into SQLite, then a report of ads people are tired of.

Usage:
  python3 fatigue_monitor.py --db fatigue.db --fixture samples/insights-21-days.json [--today 2026-12-04]
  python3 fatigue_monitor.py --db fatigue.db --live --account act_<AD_ACCOUNT_ID> [--result-action lead]
  Options: --json  --out report.md  --slack-preview  --post  --target-cpr 25
           --min-days 14 --window 7 --min-impressions 1000 --min-results 5
           --freq-rise 0.20 --ctr-drop 0.25 --cpr-rise 0.30

Standard library only. Python 3.8 or newer.
Without --live nothing goes over the network: rows come from the fixture file (a list of insights pages).
--live reads the token from the META_ACCESS_TOKEN environment variable (never printed) and only READS insights.
--post sends the summary to Slack through the SLACK_WEBHOOK_URL environment variable; the skill passes it only after
the owner said yes at set-up. Without --post nothing is sent to Slack.
This script never pauses, edits or creates an ad. It has no code that writes to Meta.
Exit code: 0 = report written, 2 = could not read data.
"""
import argparse, datetime as dt, json, os, sqlite3, sys, urllib.error, urllib.parse, urllib.request

FIELDS = "ad_id,ad_name,impressions,reach,frequency,spend,inline_link_clicks,actions,account_currency,date_start,date_stop"
GRAPH_VERSION = os.environ.get("META_GRAPH_VERSION", "v27.0")
CURRENCY = {"SGD": "S$"}


def money(x, cur):
    if x is None:
        return "n/a"
    sym = CURRENCY.get(cur)
    return ("%s%.2f" % (sym, x)) if sym else ("%.2f %s" % (x, cur or ""))


def pct(x):
    return "n/a" if x is None else "%.2f%%" % x


def change(a, b):
    return None if a in (None, 0) or b is None else (b - a) / a


def sdate(d):
    x = dt.date.fromisoformat(d)
    return "%d %s %d" % (x.day, x.strftime("%b"), x.year)


# ---------- getting rows ----------

def pages_from_fixture(path):
    with open(path) as fh:
        pages = json.load(fh)
    if isinstance(pages, dict):
        pages = [pages]
    for page in pages:
        yield page
        if not page.get("paging", {}).get("next"):
            break  # Meta: stop paging when the next link no longer appears


def pages_from_meta(account, since, until):
    token = os.environ.get("META_ACCESS_TOKEN")
    if not token:
        sys.exit("META_ACCESS_TOKEN is not set. Set it in your environment (never paste it into the chat), then run again.")
    if not account.startswith("act_"):
        account = "act_" + account
    q = {"level": "ad", "time_increment": "1", "fields": FIELDS,
         "time_range": json.dumps({"since": since, "until": until}), "limit": "200", "access_token": token}
    url = "https://graph.facebook.com/%s/%s/insights?%s" % (GRAPH_VERSION, account, urllib.parse.urlencode(q))
    while url:
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                page = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            sys.stderr.write("Meta returned HTTP %d: %s\n" % (e.code, body.replace(token, "***")[:400]))
            sys.exit(2)
        yield page
        url = page.get("paging", {}).get("next")


def result_count(actions, result_action):
    for a in actions or []:
        if a.get("action_type") == result_action:
            try:
                return float(a.get("value") or 0)
            except ValueError:
                return 0.0
    return 0.0


def action_types(actions):
    return {a.get("action_type") for a in actions or [] if a.get("action_type")}


def open_db(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS daily (
        account_id TEXT, ad_id TEXT, day TEXT, ad_name TEXT, impressions INTEGER, reach INTEGER, frequency REAL,
        spend REAL, link_clicks INTEGER, results REAL, currency TEXT, fetched_at TEXT,
        PRIMARY KEY (account_id, ad_id, day))""")
    return db


def store(db, account, pages, result_action):
    n, seen_types = 0, set()
    now = dt.datetime.now().isoformat(timespec="seconds")
    for page in pages:
        if "error" in page:
            sys.stderr.write("Meta returned an error: %s\n" % json.dumps(page["error"])[:400]); sys.exit(2)
        for row in page.get("data", []):
            seen_types |= action_types(row.get("actions"))
            db.execute("INSERT OR REPLACE INTO daily VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (
                account, row["ad_id"], row["date_start"], row.get("ad_name", ""), int(float(row.get("impressions") or 0)),
                int(float(row.get("reach") or 0)), float(row.get("frequency") or 0), float(row.get("spend") or 0),
                int(float(row.get("inline_link_clicks") or 0)), result_count(row.get("actions"), result_action),
                row.get("account_currency", ""), now))
            n += 1
    db.commit()
    return n, seen_types


# ---------- judging ----------

def window_stats(rows, min_results):
    imps = sum(r["impressions"] for r in rows)
    clicks = sum(r["link_clicks"] for r in rows)
    spend = sum(r["spend"] for r in rows)
    results = sum(r["results"] for r in rows)
    freq = (sum(r["frequency"] * r["impressions"] for r in rows) / imps) if imps else None
    return {"days": len(rows), "from": rows[0]["day"], "to": rows[-1]["day"], "impressions": imps,
            "link_clicks": clicks, "ctr": (clicks * 100.0 / imps) if imps else None, "frequency": freq,
            "spend": spend, "results": results, "cpr": (spend / results) if results >= min_results else None}


def judge(rows, a, today):
    live = [r for r in rows if r["impressions"] > 0]
    out = {"ad_id": rows[0]["ad_id"], "ad_name": rows[-1]["ad_name"], "days_with_delivery": len(live),
           "impressions_total": sum(r["impressions"] for r in live), "signals": [], "notes": []}
    if not live:
        out.update(verdict="not enough data", reason="no impressions stored"); return out
    last = dt.date.fromisoformat(live[-1]["day"])
    if (today - last).days > 3:
        out.update(verdict="not running", reason="no delivery since %s" % sdate(live[-1]["day"])); return out
    if len(live) < a.min_days:
        out.update(verdict="not enough data", reason="%d days of delivery (needs %d)" % (len(live), a.min_days)); return out
    base, rec = window_stats(live[:a.window], a.min_results), window_stats(live[-a.window:], a.min_results)
    out.update(baseline=base, recent=rec)
    if base["impressions"] < a.min_impressions or rec["impressions"] < a.min_impressions:
        out.update(verdict="not enough data", reason="%s impressions in the first week and %s in the last (needs %s in each)"
                   % ("{:,}".format(base["impressions"]), "{:,}".format(rec["impressions"]), "{:,}".format(a.min_impressions)))
        return out
    fr, cd, cr = change(base["frequency"], rec["frequency"]), change(base["ctr"], rec["ctr"]), change(base["cpr"], rec["cpr"])
    out.update(freq_change=fr, ctr_change=cd, cpr_change=cr)
    if fr is not None and fr >= a.freq_rise:
        out["signals"].append("frequency up %d%%" % round(fr * 100))
    if cd is not None and -cd >= a.ctr_drop:
        out["signals"].append("click rate down %d%%" % round(-cd * 100))
    if cr is not None and cr >= a.cpr_rise:
        out["signals"].append("cost per result up %d%%" % round(cr * 100))
    if base["cpr"] is None or rec["cpr"] is None:
        out["notes"].append("cost per result not judged: %g and %g results (needs %d in each week)"
                            % (base["results"], rec["results"], a.min_results))
    if a.target_cpr and rec["cpr"] is not None and rec["cpr"] > a.target_cpr:
        out["notes"].append("last week's cost per result (%.2f) is above the owner's limit of %.2f" % (rec["cpr"], a.target_cpr))
    ctr_fell = any(s.startswith("click rate") for s in out["signals"])
    other = any(s.startswith(("frequency", "cost")) for s in out["signals"])
    out["verdict"] = "fatigued" if ctr_fell and other else ("watch" if out["signals"] else "fine")
    out["reason"] = ", ".join(out["signals"]) or "no signal"
    return out


def analyse(db, account, a, today):
    db.row_factory = sqlite3.Row
    rows = [dict(r) for r in db.execute("SELECT * FROM daily WHERE account_id=? AND day<? ORDER BY ad_id, day",
                                        (account, today.isoformat()))]
    days = sorted({r["day"] for r in rows})
    cur = next((r["currency"] for r in rows if r["currency"]), "")
    by_ad = {}
    for r in rows:
        by_ad.setdefault(r["ad_id"], []).append(r)
    ads = [judge(v, a, today) for v in by_ad.values()]
    order = {"fatigued": 0, "watch": 1, "fine": 2, "not enough data": 3, "not running": 4}
    ads.sort(key=lambda x: (order[x["verdict"]], x["ad_name"]))
    acct = {"account": account, "currency": cur, "days_stored": len(days), "first_day": days[0] if days else None,
            "last_day": days[-1] if days else None, "report_date": today.isoformat(), "ads": ads, "notes": [], "min_days": a.min_days}
    if len(days) < a.min_days:
        acct["status"] = "not enough data"
        if days:
            first_ok = dt.date.fromisoformat(days[0]) + dt.timedelta(days=a.min_days - 1)
            acct["earliest_judgement"] = (first_ok + dt.timedelta(days=1)).isoformat()
    else:
        acct["status"] = "judged"
        first, last = set(days[:a.window]), set(days[-a.window:])
        b = window_stats([r for r in rows if r["day"] in first], a.min_results)
        l = window_stats([r for r in rows if r["day"] in last], a.min_results)
        c = change(b["ctr"], l["ctr"])
        acct["account_ctr"] = {"first_week": b["ctr"], "last_week": l["ctr"], "change": c}
        if c is not None and -c >= a.ctr_drop:
            acct["notes"].append("the whole account's click rate fell %d%%: this may be the season or the auction, "
                                 "not tired creative. Read the ad verdicts with care" % round(-c * 100))
    return acct


# ---------- writing ----------

def report_md(acct, result_action):
    cur = acct["currency"]
    L = ["# Creative fatigue report, %s" % sdate(acct["report_date"]), ""]
    if not acct["first_day"]:
        return "\n".join(L + ["No rows stored for %s. Nothing can be judged." % acct["account"]])
    L.append("Account %s. %d days stored (%s to %s). Result counted: `%s`. Currency: %s."
             % (acct["account"], acct["days_stored"], sdate(acct["first_day"]), sdate(acct["last_day"]), result_action,
                (cur + (" (shown as %s)" % CURRENCY[cur] if cur in CURRENCY else "")) if cur else "not given"))
    L.append("")
    if acct["status"] == "not enough data":
        L += ["**Not enough data yet.** %d days stored; an ad needs %d days of delivery before it can be judged. "
              "The first ad verdicts can come in the report on %s, if ads keep running."
              % (acct["days_stored"], acct["min_days"], sdate(acct["earliest_judgement"])), ""]
    for n in acct["notes"]:
        L += ["**Note:** " + n, ""]
    counts = {}
    for ad in acct["ads"]:
        counts[ad["verdict"]] = counts.get(ad["verdict"], 0) + 1
    L += ["Ads: " + ", ".join("%d %s" % (counts[k], k) for k in ("fatigued", "watch", "fine", "not enough data", "not running") if k in counts), ""]
    L += ["| Ad | Verdict | Why | Frequency (first wk to last wk) | Link click rate | Cost per result |", "|---|---|---|---|---|---|"]
    for ad in acct["ads"]:
        if "baseline" in ad and ad["verdict"] != "not enough data":
            b, r = ad["baseline"], ad["recent"]
            f = "%.2f to %.2f" % (b["frequency"], r["frequency"])
            c = "%s to %s" % (pct(b["ctr"]), pct(r["ctr"]))
            p = "%s to %s" % (money(b["cpr"], cur), money(r["cpr"], cur)) if b["cpr"] and r["cpr"] else "not judged"
        else:
            f = c = p = "-"
        L.append("| %s | **%s** | %s | %s | %s | %s |" % (ad["ad_name"].replace("|", "/"), ad["verdict"], ad["reason"], f, c, p))
    notes = [(ad["ad_name"], n) for ad in acct["ads"] for n in ad["notes"]]
    if notes:
        L += ["", "Notes:"] + ["- %s: %s" % x for x in notes]
    tired = [ad for ad in acct["ads"] if ad["verdict"] == "fatigued"]
    if tired:
        L += ["", "## Replacement brief stubs", "",
              "Facts only. The offer, the proof and the audience come from the owner's own brief; nothing is invented.", ""]
        for ad in tired:
            b, r = ad["baseline"], ad["recent"]
            L += ["### Replace: %s" % ad["ad_name"],
                  "- Ran %d days with delivery. %s." % (ad["days_with_delivery"], ad["reason"].capitalize()),
                  "- Keep: the offer and the result it asks for (`%s`), as in the owner's brief." % result_action,
                  "- Change: the first thing people see (opening line or first 3 seconds), the picture, and the format.",
                  "- Measure: link click rate back above %s within 7 days of the new ad starting." % pct(b["ctr"]), ""]
    L += ["", "Nothing was paused, edited or created. Every change to the ads is the owner's to make in Ads Manager."]
    return "\n".join(L)


def slack_text(acct):
    n = {}
    for ad in acct["ads"]:
        n[ad["verdict"]] = n.get(ad["verdict"], 0) + 1
    if acct["status"] == "not enough data":
        return "Creative fatigue, %s: not enough data yet (%d days stored). First verdicts from %s." % (
            sdate(acct["report_date"]), acct["days_stored"], sdate(acct["earliest_judgement"]))
    tired = [ad["ad_name"] for ad in acct["ads"] if ad["verdict"] == "fatigued"]
    s = "Creative fatigue, %s: %d fatigued, %d to watch, %d fine, %d not enough data." % (
        sdate(acct["report_date"]), n.get("fatigued", 0), n.get("watch", 0), n.get("fine", 0), n.get("not enough data", 0))
    if tired:
        s += " Tired: " + "; ".join(t[:60] for t in tired) + ". Nothing was paused."
    return s


def post_slack(text):
    url = os.environ.get("SLACK_WEBHOOK_URL")
    if not url:
        sys.exit("Not posted: SLACK_WEBHOOK_URL is not set. Set it in your environment; never paste it into the chat.")
    req = urllib.request.Request(url, data=json.dumps({"text": text}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace")[:100]


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--db", required=True)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--fixture")
    src.add_argument("--live", action="store_true")
    src.add_argument("--report-only", action="store_true", help="judge what is already stored; fetch nothing")
    p.add_argument("--account", default="act_fixture")
    p.add_argument("--result-action", default="lead")
    p.add_argument("--today", help="report date YYYY-MM-DD (default: today)")
    p.add_argument("--days-back", type=int, default=28)
    p.add_argument("--min-days", type=int, default=14)
    p.add_argument("--window", type=int, default=7)
    p.add_argument("--min-impressions", type=int, default=1000)
    p.add_argument("--min-results", type=int, default=5)
    p.add_argument("--freq-rise", type=float, default=0.20)
    p.add_argument("--ctr-drop", type=float, default=0.25)
    p.add_argument("--cpr-rise", type=float, default=0.30)
    p.add_argument("--target-cpr", type=float)
    p.add_argument("--json", action="store_true")
    p.add_argument("--out")
    p.add_argument("--slack-preview", action="store_true")
    p.add_argument("--post", action="store_true")
    a = p.parse_args()
    if a.window * 2 > a.min_days:
        sys.exit("--min-days must be at least twice --window, so the first and last weeks do not overlap.")
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    account = a.account if a.account.startswith("act_") else "act_" + a.account
    db = open_db(a.db)
    stored, types = 0, set()
    if a.fixture:
        stored, types = store(db, account, pages_from_fixture(a.fixture), a.result_action)
    elif a.live:
        last = db.execute("SELECT MAX(day) FROM daily WHERE account_id=?", (account,)).fetchone()[0]
        until = today - dt.timedelta(days=1)
        # Meta says figures can keep changing for a few days, so the last 3 stored days are fetched again.
        since = (dt.date.fromisoformat(last) - dt.timedelta(days=3)) if last else today - dt.timedelta(days=a.days_back)
        stored, types = store(db, account, pages_from_meta(account, since.isoformat(), until.isoformat()), a.result_action)
    acct = analyse(db, account, a, today)
    acct["rows_stored_this_run"] = stored
    acct["action_types_seen"] = sorted(types)
    if types and a.result_action not in types:
        acct["notes"].append("no `%s` actions in the data. Action types seen: %s. Ask the owner which one is their "
                             "result" % (a.result_action, ", ".join(sorted(types))))
    md = report_md(acct, a.result_action)
    text = slack_text(acct)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write(md + "\n")
    if a.json:
        print(json.dumps(dict(acct, slack_text=text), indent=1, default=str))
    else:
        print(md)
    if a.slack_preview:
        print("\nSlack payload (not sent): " + json.dumps({"text": text}))
    if a.post:
        status, body = post_slack(text)
        sys.stderr.write("Posted to Slack: HTTP %d %s\n" % (status, body))
    elif not a.json:
        print("\nSlack: not posted.")


if __name__ == "__main__":
    main()
