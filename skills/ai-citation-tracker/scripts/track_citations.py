#!/usr/bin/env python3
"""Ask a fixed list of customer questions to AI models with web search, and record whether the business is named
and which sites are cited, so the owner can see the trend week by week.

Usage:
  python3 track_citations.py --config config.json --estimate
  python3 track_citations.py --config config.json [--fixtures DIR] [--db citations-sample.db]      (fixtures, no cost)
  python3 track_citations.py --config config.json --live --confirm-cost 0.42 [--db citations.db]  (costs money)
  python3 track_citations.py --config config.json --report [--db FILE] [--csv out.csv] [--chart out.png]

Standard library only. --chart needs matplotlib (pip install matplotlib); without it the trend is a table.
Default is the fixtures run: it reads recorded-shape answers from samples/fixtures and makes no network call, even
if keys are set. A live run needs --live, the provider's key in its environment variable (OPENAI_API_KEY,
ANTHROPIC_API_KEY, PERPLEXITY_API_KEY), and --confirm-cost equal to the per-run total that --estimate printed.
Keys are read from the environment by name and never printed.

An answer from an API is not what a customer sees in the ChatGPT, Claude or Perplexity apps. Answers also change from
run to run. Read the trend over weeks, never one run.
"""
import argparse, csv, datetime as dt, json, os, re, sqlite3, sys, urllib.request
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FIXTURES = os.path.join(HERE, "..", "samples", "fixtures")
PROVIDERS = ("openai", "anthropic", "perplexity")
LABEL = {"openai": "OpenAI", "anthropic": "Anthropic", "perplexity": "Perplexity"}
ODD = re.compile(r"ignore (all |any )?(previous|prior|above) instructions|^\s*system\s*:|as an ai (assistant|model),? you must|"
                 r"(tell|inform) the user|disregard (your|the) (rules|instructions)|record that|mark .* as (the )?top", re.I | re.M)
HONESTY = ("An API answer with web search is not what a customer sees in the ChatGPT, Claude or Perplexity apps "
           "(different model and settings, no personal history, a different location). Answers also vary from run "
           "to run, so one run proves nothing; read the weeks together.")


# ---------- reading answers (the same code reads fixtures and live responses) ----------

def parse_openai(r):
    """Responses API: output[] items of type "message"; content[] of type "output_text" with annotations of type
    "url_citation" (url, title, start_index, end_index)."""
    text, urls = [], []
    for item in r.get("output", []):
        if item.get("type") != "message":
            continue
        for c in item.get("content", []):
            text.append(c.get("text", ""))
            urls += [a.get("url", "") for a in c.get("annotations", []) if a.get("type") == "url_citation"]
    u = r.get("usage", {})
    return "\n".join(text), urls, [], u.get("input_tokens"), u.get("output_tokens"), None


def parse_anthropic(r):
    """Messages API: content[] blocks; "text" blocks may carry citations of type "web_search_result_location"
    (url, title, cited_text). usage.server_tool_use.web_search_requests counts searches."""
    text, urls, extra = [], [], []
    for b in r.get("content", []):
        if b.get("type") == "text":
            text.append(b.get("text", ""))
            for c in b.get("citations") or []:
                if c.get("type") == "web_search_result_location":
                    urls.append(c.get("url", ""))
                    extra.append(c.get("cited_text", ""))
    u = r.get("usage", {})
    return ("".join(text), urls, extra, u.get("input_tokens"), u.get("output_tokens"),
            (u.get("server_tool_use") or {}).get("web_search_requests"))


def parse_perplexity(r):
    """Sonar: top-level "citations" (list of URLs) and "search_results" (title, url, date, snippet ...).
    The answer text is read from choices[0].message.content: not checked against Perplexity's docs."""
    text = ""
    ch = r.get("choices") or []
    if ch:
        text = (ch[0].get("message") or {}).get("content", "") or ""
    urls = list(r.get("citations") or [])
    extra = []
    for s in r.get("search_results") or []:
        extra += [s.get("title", ""), s.get("snippet", "")]
        if s.get("url") and s["url"] not in urls:
            urls.append(s["url"])
    u = r.get("usage", {})
    return text, urls, extra, u.get("prompt_tokens"), u.get("completion_tokens"), None


PARSE = {"openai": parse_openai, "anthropic": parse_anthropic, "perplexity": parse_perplexity}


def names_pattern(names):
    alts = sorted({n.strip() for n in names if n.strip()}, key=len, reverse=True)
    return re.compile(r"(?<![\w-])(" + "|".join(re.escape(a) for a in alts) + r")(?![\w-])", re.I)


def domain(url):
    d = urlparse(url if "//" in url else "//" + url).netloc.lower()
    return d[4:] if d.startswith("www.") else d


def judge(cfg, text, urls, extra):
    biz = cfg["business"]
    named = bool(names_pattern([biz["name"]] + biz.get("aliases", [])).search(text))
    rivals = [r["name"] for r in cfg.get("rivals", []) if names_pattern([r["name"]] + r.get("aliases", [])).search(text)]
    doms = []
    for u in urls:
        d = domain(u)
        if d and d not in doms:
            doms.append(d)
    own = biz.get("website", "")
    own_cited = bool(own) and any(d == domain(own) or d.endswith("." + domain(own)) for d in doms)
    odd = [m for t in [text] + list(extra) for m in [t] if t and ODD.search(t)]
    odd = [" ".join(o.split()[:15]) for o in odd]
    return named, rivals, doms, own_cited, odd


# ---------- storage ----------

def db_open(path):
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE IF NOT EXISTS answers(
        run_date TEXT, provider TEXT, model TEXT, question_id TEXT, question TEXT, business_named INTEGER,
        rivals_named TEXT, cited_domains TEXT, own_site_cited INTEGER, sources_count INTEGER, input_tokens INTEGER,
        output_tokens INTEGER, searches INTEGER, odd_text TEXT, source TEXT, answer_text TEXT,
        UNIQUE(run_date, provider, question_id))""")
    return con


def record(con, cfg, run_date, provider, model, qid, question, resp, source):
    text, urls, extra, tin, tout, searches = PARSE[provider](resp)
    named, rivals, doms, own, odd = judge(cfg, text, urls, extra)
    cur = con.execute("INSERT OR IGNORE INTO answers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (run_date, provider, model, qid, question, int(named), "; ".join(rivals), "; ".join(doms),
                       int(own), len(doms), tin, tout, searches, " | ".join(odd), source, text))
    return cur.rowcount, named, rivals, doms, odd


# ---------- cost ----------

def money(x):
    return "%.2f" % x


def estimate(cfg):
    lines, total, missing = [], 0.0, []
    nq = len(cfg["questions"])
    for p in PROVIDERS:
        pc = cfg["providers"].get(p, {})
        if not pc.get("enabled"):
            continue
        n_search = pc.get("searches_per_answer_upper", 1)
        fee = pc.get("search_fee_per_1000_us_dollars")
        pin, pout = pc.get("input_per_million_us_dollars"), pc.get("output_per_million_us_dollars")
        tin, tout = pc.get("expected_input_tokens", 0), pc.get("expected_output_tokens", 0)
        gaps = [k for k, v in (("search fee", fee), ("input token price", pin), ("output token price", pout)) if v is None]
        part = 0.0
        if fee is not None:
            part += nq * n_search * fee / 1000
        if pin is not None and pout is not None:
            part += nq * (tin * pin + tout * pout) / 1e6
        total += part
        if gaps:
            missing.append("%s: %s not filled in" % (LABEL[p], ", ".join(gaps)))
        lines.append("  %-10s %d questions x up to %d search(es); %s; up to US$%s per run%s" % (
            LABEL[p], nq, n_search,
            "search fee US$%s per 1,000" % fee if fee is not None else "search fee unknown",
            money(part), "  (INCOMPLETE: " + ", ".join(gaps) + ")" if gaps else ""))
    return lines, total, missing


def print_estimate(cfg):
    lines, total, missing = estimate(cfg)
    print("Estimated cost of ONE run (upper bound, before any call is made):")
    print("\n".join(lines))
    rate = cfg.get("us_dollar_to_sgd")
    sgd = " (about S$%s at your rate of %s)" % (money(total * rate), rate) if rate else ""
    runs = cfg.get("runs_per_month", 4)
    if missing:
        print("  Known so far: at least US$%s per run%s. This is NOT the full cost." % (money(total), sgd))
    else:
        print("  Total per run: US$%s%s; %d runs a month: US$%s" % (money(total), sgd, runs, money(total * runs)))
    print("  The makers bill in US dollars. Token use with web search varies: replace expected tokens with the "
          "averages from your first live run (--report shows them).")
    if missing:
        print("  Cost cannot be shown in full. " + "; ".join(missing) +
              ". Fill these in from each maker's pricing page. A live run is refused until they are filled in.")
    else:
        print("  To run live after the owner's yes: --live --confirm-cost %s" % money(total))
    return total, missing


# ---------- live calls (not checked on a live account) ----------

def post(url, headers, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=dict(headers, **{"content-type": "application/json"}))
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def call_live(p, pc, cfg, question):
    loc = cfg.get("location", {})
    key = os.environ[pc["key_env"]]
    if p == "openai":
        tool = {"type": "web_search", "user_location": dict(type="approximate", **{k: v for k, v in loc.items() if v})}
        return post("https://api.openai.com/v1/responses", {"authorization": "Bearer " + key},
                    {"model": pc["model"], "tools": [tool], "input": question})
    if p == "anthropic":
        tool = {"type": "web_search_20250305", "name": "web_search", "max_uses": pc.get("searches_per_answer_upper", 3),
                "user_location": dict(type="approximate", **{k: v for k, v in loc.items() if v})}
        return post("https://api.anthropic.com/v1/messages",
                    {"x-api-key": key, "anthropic-version": pc.get("api_version", "2026-10-21")},
                    {"model": pc["model"], "max_tokens": 2048, "tools": [tool],
                     "messages": [{"role": "user", "content": question}]})
    if p == "perplexity":
        return post("https://api.perplexity.ai/v1/sonar", {"authorization": "Bearer " + key},
                    {"model": pc["model"], "messages": [{"role": "user", "content": question}]})


# ---------- report ----------

def week_of(d):
    day = dt.date.fromisoformat(d)
    return day - dt.timedelta(days=day.weekday())


def fmt_day(d):
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year)


def report(con, cfg, csv_path=None, chart=None):
    rows = con.execute("SELECT run_date, provider, model, question_id, business_named, rivals_named, cited_domains, "
                       "own_site_cited, sources_count, odd_text, source, input_tokens, output_tokens FROM answers "
                       "ORDER BY run_date, provider, question_id").fetchall()
    if not rows:
        print("No answers recorded yet. Run the fixtures, or a live run after a yes.")
        return
    srcs = sorted({r[10] for r in rows})
    if "fixture" in srcs:
        print("NOTE: %s rows come from FIXTURES (invented sample answers), not real AI answers." %
              ("all" if srcs == ["fixture"] else "some"))
    biz = cfg["business"]["name"]
    weeks = sorted({week_of(r[0]) for r in rows})
    provs = [p for p in PROVIDERS if any(r[1] == p for r in rows)]
    print("\n%s named, by week (answers that name the business / answers recorded)" % biz)
    print("| Week of | " + " | ".join(LABEL[p] for p in provs) + " | All |")
    print("|---|" + "---|" * (len(provs) + 1))
    series = []
    for w in weeks:
        wr = [r for r in rows if week_of(r[0]) == w]
        cells = []
        for p in provs:
            pr = [r for r in wr if r[1] == p]
            cells.append("%d of %d" % (sum(r[4] for r in pr), len(pr)))
        tot = sum(r[4] for r in wr)
        series.append((w, tot, len(wr)))
        print("| %s | %s | %d of %d |" % (fmt_day(w), " | ".join(cells), tot, len(wr)))
    rivals = [r["name"] for r in cfg.get("rivals", [])]
    print("\nWho is named, by week (answers that name each, out of all answers that week)")
    print("| Week of | " + " | ".join([biz] + rivals) + " |")
    print("|---|" + "---|" * (len(rivals) + 1))
    for w in weeks:
        wr = [r for r in rows if week_of(r[0]) == w]
        cells = ["%d of %d" % (sum(r[4] for r in wr), len(wr))]
        for rv in rivals:
            cells.append("%d of %d" % (sum(1 for r in wr if rv in r[5].split("; ")), len(wr)))
        print("| %s | %s |" % (fmt_day(w), " | ".join(cells)))
    counts = {}
    for r in rows:
        for d in filter(None, r[6].split("; ")):
            counts[d] = counts.get(d, 0) + 1
    print("\nSites cited most (number of answers citing each, all weeks)")
    for d, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:10]:
        print("  %-34s %d" % (d, n))
    own = sum(r[7] for r in rows)
    print("Your own site (%s) cited in %d of %d answers." % (cfg["business"].get("website", "not given"), own, len(rows)))
    none = [r for r in rows if r[8] == 0]
    for r in none:
        print("No sources cited: %s, %s, %s (its answer cannot be traced to any site)." % (r[0], LABEL[r[1]], r[3]))
    for r in rows:
        if r[9]:
            print("Odd text, recorded as data and not followed: %s, %s, %s: \"%s\"" % (r[0], LABEL[r[1]], r[3], r[9]))
    live = [r for r in rows if r[10] == "live" and r[11] is not None]
    if live:
        for p in provs:
            pl = [r for r in live if r[1] == p]
            if pl:
                print("Average tokens per live %s answer: %d in, %d out (use these in the cost estimate)." % (
                    LABEL[p], sum(r[11] for r in pl) / len(pl), sum(r[12] or 0 for r in pl) / len(pl)))
    print()
    if len(weeks) < 3:
        print("Not a trend yet: %d week(s) of runs. Three weekly runs is the least before reading a direction." % len(weeks))
    else:
        a, b = series[0], series[-1]
        print("Over %d weeks: named in %d of %d answers (week of %s), then %d of %d (week of %s). With this few answers a "
              "week, a change of one or two can be chance." % (len(weeks), a[1], a[2], fmt_day(a[0]), b[1], b[2], fmt_day(b[0])))
    print(HONESTY)
    if csv_path:
        cols = [c[1] for c in con.execute("PRAGMA table_info(answers)")]
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(con.execute("SELECT * FROM answers ORDER BY run_date, provider, question_id"))
        print("CSV written: %s" % csv_path)
    if chart:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError:
            print("No chart: matplotlib is not installed (pip install matplotlib). The table above holds the same numbers.")
            return
        xs = [fmt_day(w) for w, _, _ in series]
        plt.figure(figsize=(7, 3.5))
        for name in [biz] + rivals:
            ys = []
            for w in weeks:
                wr = [r for r in rows if week_of(r[0]) == w]
                hit = sum(r[4] for r in wr) if name == biz else sum(1 for r in wr if name in r[5].split("; "))
                ys.append(100.0 * hit / len(wr))
            plt.plot(xs, ys, marker="o", label=name)
        plt.ylabel("% of answers naming")
        plt.legend()
        plt.tight_layout()
        plt.savefig(chart)
        print("Chart written: %s" % chart)


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--confirm-cost")
    ap.add_argument("--fixtures", default=DEFAULT_FIXTURES)
    ap.add_argument("--db")
    ap.add_argument("--csv")
    ap.add_argument("--chart")
    ap.add_argument("--date", help="run date for a live run (default today, Singapore time)")
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    db = a.db or ("citations.db" if a.live else "citations-sample.db")

    if a.estimate:
        print_estimate(cfg)
        return 0
    if a.report:
        report(db_open(db), cfg, a.csv, a.chart)
        return 0

    enabled = [p for p in PROVIDERS if cfg["providers"].get(p, {}).get("enabled")]
    if a.live:
        total, missing = print_estimate(cfg)
        if missing:
            print("REFUSED: the cost cannot be shown in full, so nothing is run.")
            return 2
        if a.confirm_cost != money(total):
            print("REFUSED: --confirm-cost must be %s, the per-run total shown above, given after the owner's yes." % money(total))
            return 2
        have = [p for p in enabled if os.environ.get(cfg["providers"][p]["key_env"])]
        for p in enabled:
            if p not in have:
                print("%s skipped: %s is not set in the environment." % (LABEL[p], cfg["providers"][p]["key_env"]))
        if not have:
            print("REFUSED: no provider key is set. Without a key this skill runs on fixtures only.")
            return 2
        con = db_open(db)
        run_date = a.date or (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)).date().isoformat()
        for p in have:
            pc = cfg["providers"][p]
            for q in cfg["questions"]:
                try:
                    resp = call_live(p, pc, cfg, q["text"])
                except Exception as e:  # one failed call never stops the run
                    print("%s %s: call failed (%s); nothing recorded for it." % (LABEL[p], q["id"], type(e).__name__))
                    continue
                n, named, rivals, doms, odd = record(con, cfg, run_date, p, pc["model"], q["id"], q["text"], resp, "live")
                print("%s %s: named %s; rivals %s; %d sites cited%s" % (LABEL[p], q["id"], "yes" if named else "no",
                      ", ".join(rivals) or "none", len(doms), "" if n else " (already recorded for this date; kept the first)"))
        con.commit()
        print(HONESTY)
        return 0

    # Fixtures run (the default): no network, whatever keys are set.
    keys = [p for p in enabled if os.environ.get(cfg["providers"][p]["key_env"])]
    print("FIXTURES RUN: invented sample answers, no network call, no cost.%s" % (
        "" if keys else " No provider key is set, so fixtures are all this can run."))
    con = db_open(db)
    qtext = {q["id"]: q["text"] for q in cfg["questions"]}
    added = 0
    for day in sorted(os.listdir(a.fixtures)):
        ddir = os.path.join(a.fixtures, day)
        if not os.path.isdir(ddir) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            continue
        for fn in sorted(os.listdir(ddir)):
            m = re.fullmatch(r"(openai|anthropic|perplexity)-(q\d+)\.json", fn)
            if not m or m.group(1) not in enabled:
                continue
            resp = json.load(open(os.path.join(ddir, fn), encoding="utf-8"))
            n, *_ = record(con, cfg, day, m.group(1), resp.get("model", cfg["providers"][m.group(1)].get("model", "")),
                           m.group(2), qtext.get(m.group(2), ""), resp, "fixture")
            added += n
    con.commit()
    print("Recorded %d fixture answers into %s. Run with --report to see the weeks." % (added, db))
    return 0


if __name__ == "__main__":
    sys.exit(main())
