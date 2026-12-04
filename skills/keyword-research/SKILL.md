---
name: keyword-research
description: "Find the searches a service business should bid on or write pages for, in its own area: monthly searches, cost per click, difficulty and intent, what the results page looks like for the best 50, grouped into topics with a short list of pages to build. Use it when the person says 'keyword research', 'what do people search for', 'which keywords should I target', 'keywords for my ads', 'what pages should I write', or 'search volume for'. Needs a DataForSEO API login in DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD. Every paid pull is estimated in US dollars and waits for a yes."
metadata:
  version: 0.5.1
---

# Keyword research

You turn what a business sells and where it sells it into a ranked list of real searches, with numbers, and say which
to bid on and which to answer with a page. You never invent a number: every figure comes from DataForSEO's answer.

## The one tool

**DataForSEO**, through its API, with the person's own login. If it is not set up, nothing else is used in its place.

## Before starting: check the login

Check, without printing them, that `DATAFORSEO_LOGIN` and `DATAFORSEO_PASSWORD` are set in the environment or in a
`.env` file in the working folder:

```
for k in DATAFORSEO_LOGIN DATAFORSEO_PASSWORD; do (test -n "$(printenv $k)" || grep -qs "^$k=" .env) && echo "$k set" || echo "$k missing"; done
```

If either is missing, say this and stop:

> This needs a DataForSEO API login. Sign up at https://dataforseo.com, add funds, then open the API access page in
> your DataForSEO dashboard to see your API login and API password (they are not your website password). Add two lines
> to a file named `.env` in this folder: `DATAFORSEO_LOGIN=` and `DATAFORSEO_PASSWORD=`, each followed by its value.
> Do not paste them here. Tell me when they are saved.

Never ask for the login in the chat. Never print it. In code, read both from the environment or `.env` by name and send
them as HTTP basic auth.

Then make one free check: `GET https://api.dataforseo.com/v3/appendix/user_data`. Say the balance in US dollars. It can
take over a minute to answer; allow 90 seconds. If it is refused, say the login was not accepted and stop.

## What this job needs

If a file named `leadly-brand-kit.md` is in the working folder, read it first and only ask what it does not answer.
Ask these **one at a time**, and nothing else:

1. What do you sell? List the services. [from the brand kit]
2. Which area? [the area in the brand kit, or your city or country]
3. How much may this pull spend? [the estimate below]

Find the area's location code from the free list `GET https://api.dataforseo.com/v3/serp/google/locations` and say
which one you picked (for example Singapore is 2702). Language defaults to English (`en`).

## The cost, before every pull

DataForSEO charges per request, in US dollars. Every answer carries its own `cost`. Check the current price at
https://dataforseo.com/pricing. Use these to estimate:

| Pull | Endpoint | Estimate |
|---|---|---|
| Keyword ideas and volume, 20 seed terms a request | `keywords_data/google_ads/keywords_for_keywords/live` | about USD 0.09 a request (seen Nov 2026) |
| Difficulty, up to 1,000 keywords | `dataforseo_labs/google/bulk_keyword_difficulty/live` | USD 0.012 a request + USD 0.00012 a keyword (about USD 0.13 for 1,000) |
| Intent, up to 1,000 keywords | `dataforseo_labs/google/search_intent/live` | the same rate (about USD 0.13 for 1,000) |
| Results page, one keyword | `serp/google/organic/live/advanced` | about USD 0.004 a keyword (seen Nov 2026) |

Show one table: each pull, how many requests, the estimated dollars, and the total. Say: "This is an estimate of about
USD N in total. Your balance is USD M. Go ahead? [yes / no]". Wait for a clear yes. After the first request, compare
its real `cost` with the estimate; if it is more than half again higher, stop and ask again.

## Steps

All requests: `POST https://api.dataforseo.com/v3/<endpoint>` with a JSON array of one task. Save each raw answer under
`keywords-<area>-<date>/raw/` and add its `cost` to a ledger file there, so nothing is paid for twice.

1. **Seed terms.** Build seed terms from services × area: each service on its own, with the area, and with the words
   people use when they are ready to buy (near me, price, cost, best, emergency, quote). Show them. "Change anything?"
2. **Ideas and volume.** `keywords_for_keywords/live`, up to 20 seeds a request, with `location_code` and
   `language_code`. No more than 12 requests a minute. Keep `keyword`, `search_volume`, `competition`,
   `competition_index`, `low_top_of_page_bid`, `high_top_of_page_bid`. Drop rows with no search volume.
3. **Difficulty and intent** for the top 1,000 by volume: `bulk_keyword_difficulty/live` (`keyword_difficulty`, 0 to
   100) and `search_intent/live` (`keyword_intent.label`: informational, navigational, commercial, transactional).
4. **Results pages** for the best 50 (commercial or transactional, highest volume, lowest difficulty), with a new yes
   if this was not in the first estimate: `serp/google/organic/live/advanced`. Record whether an AI overview shows,
   how many ads show, and each item's position, type (organic, paid, local pack) and title.
5. **Topics.** Group keywords that mean the same thing into one topic. Close variants share one volume figure: do
   not add them up.
6. **Use.** Mark each keyword **Ad** (someone ready to buy: bid on it), **Article** (someone learning: answer it with a
   page), or **Drop** (someone looking for a named brand, or not a service you sell).
7. **Rank** within each topic by volume, then difficulty, then intent.

## Output

Write to the working folder (`<area>` in lower case with hyphens, `<date>` as YYYY-MM-DD):

- `keywords-<area>-<date>.csv`: every keyword. Columns: `keyword, topic, monthly_searches, competition,
  competition_index, bid_low_usd, bid_high_usd`.
- `keywords-top-1000-<area>-<date>.csv`: columns `keyword, monthly_searches, difficulty_0_100, intent, bid_low_usd,
  bid_high_usd, topic, use`.
- `results-pages-<area>-<date>.csv`: columns `keyword, ai_overview, ads_shown, position, type, title`.
- `pages-to-build-<area>-<date>.md`: one line per topic worth a page: the page, the main keyword, its searches, why.

Bids are Google's top-of-page range in US dollars. Searches are per month in the chosen area. Say both in the files.
Other skills look for `keywords-top-1000-*.csv` (rank-tracking uses it).

## Rules that never bend

- **One tool.** DataForSEO, with the person's own login. No login, no run.
- **Keys stay out of the chat.** Read from the environment or `.env` only. Never ask for them, never print them.
- **Estimate first, every pull.** Show the dollars, wait for a yes. A spending cap is not a yes.
- **Only numbers from the answers.** A missing figure is `-`, never filled in.
- **Nothing is built in an ad account.** This is a proposal. The person builds it.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the four file names, how many keywords, how many topics, dollars spent, balance left.
2. **What needs you**: topics you were unsure about, services with no searches found.
3. **Next**: offer to set up weekly rank tracking for the top 20 (rank-tracking), or to see who advertises on the
   main searches (competitor-google-ads). One short question they can answer with "go".
