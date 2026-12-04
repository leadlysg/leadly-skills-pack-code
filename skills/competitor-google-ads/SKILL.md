---
name: competitor-google-ads
description: "Find who runs Google ads on a business's main searches, how many ads each runs, since when, in which format, and what the ads that show on the results page say. Use it when the person says 'who advertises on Google for', 'competitor Google ads', 'what are my competitors bidding on', 'spy on competitor ads', 'Google Ads Transparency', or 'are my competitors running ads'. Needs a DataForSEO API login in DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD. Every paid pull is estimated in US dollars and waits for a yes."
metadata:
  version: 0.5.1
---

# Competitor Google ads

You find the advertisers on the business's main searches, list their ads from Google's Ads Transparency records, read
the ads that actually show on the results page, and say what the ads have in common.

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

Never ask for the login in the chat. Never print it. In code, read both by name and send them as HTTP basic auth.

Then one free check: `GET https://api.dataforseo.com/v3/appendix/user_data` (allow 90 seconds). Say the balance. If it
is refused, say the login was not accepted and stop.

## What this job needs

If `keywords-top-1000-*.csv` from keyword-research is in the working folder, suggest its top searches marked Ad.
Ask these **one at a time**, and nothing else:

1. Which searches matter most? [five to ten from the keyword file, or "<service> <area>" for your main services]
2. Which area? [the area in the brand kit]
3. Any competitor websites you already know? [none]

Find the area's location code from the free list `GET https://api.dataforseo.com/v3/serp/google/locations`.

## The cost, before every pull

DataForSEO charges per request in US dollars; every answer carries its own `cost`. Check the current prices at
https://dataforseo.com/pricing/google-serp/google-ads-advertisers-serp-api,
https://dataforseo.com/pricing/google-serp/google-ads-search-serp-api and https://dataforseo.com/pricing.

The ads endpoints' prices are not printed here. So: run **one** advertisers request first (it is small), read its real
`cost`, then estimate the rest from it. Results-page reads were about USD 0.004 a search in Nov 2026.

Show one table: each pull, how many requests, the estimated dollars, the total. Say: "This is an estimate of about USD
N. Go ahead? [yes / no]". Wait for a clear yes before the first request too ("one test request, about USD 0.01 to
0.05; I will tell you its real cost"). If a later request costs more than half again the estimate, stop and ask again.

## Steps

All requests: `POST https://api.dataforseo.com/v3/<endpoint>` with a JSON array of one task. Save each raw answer under
`competitor-google-ads-<date>/raw/` and add its `cost` to a ledger there.

1. **Advertisers on each search.** `serp/google/ads_advertisers/live/advanced` with `keyword` and `location_code`.
   Keep each advertiser's `advertiser_id`, `title` (the advertiser's name), `verified`, `approx_ads_count`, and any
   `domain` items. Add the competitor sites they named.
2. **Their ads.** `serp/google/ads_search/live/advanced` with `advertiser_ids` (up to 25 a request) or `target` (a
   domain), `location_code`, and `depth` 40 (billed per 40 results). Keep `advertiser_id`, `title`, `format`,
   `first_shown`, `last_shown`, `url` (the Ads Transparency link to the ad). These records do not carry the ad's
   headline or text.
3. **The words on the page.** For the headlines and offers, read the results page for each main search:
   `serp/google/organic/live/advanced`. Keep the items of type `paid`: title (the headline), description, and the
   landing page and domain where the answer gives them. One read is one moment on one device; it undercounts. Say so.
4. **What they have in common.** From the headlines and descriptions: the offers (free quote, price from, same day,
   guarantees), the proof (years, reviews, licences), the call to action. From the records: who has run ads longest
   and who runs the most. Ads running for months are a sign they work.

## Output

Write to the working folder:

- `competitor-google-ads-<area>-<YYYY-MM-DD>.csv`: columns `domain, advertiser, format, first_shown, last_shown, url`.
- `competitor-google-ad-text-<area>-<YYYY-MM-DD>.csv`: columns `keyword, advertiser_domain, headline, description,
  landing_page, position`.
- `competitor-google-ads-<area>-<YYYY-MM-DD>.md`: the advertisers ranked by ads running, what the ads share, and the
  gaps (searches with no ads, offers nobody makes).

## Rules that never bend

- **One tool.** DataForSEO, with the person's own login. No login, no run.
- **Keys stay out of the chat.** Never ask for them, never print them.
- **Estimate first, every pull.** Show the dollars, wait for a yes.
- **Only what the records show.** No guessed spend, no guessed headlines. Say plainly that Transparency records carry
  no ad text and that one results-page read undercounts.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the three file names, how many advertisers and ads, dollars spent.
2. **What needs you**: searches where no ads showed (worth a second read on another day), advertisers you could not
   match to a website.
3. **Next**: offer to look at the same competitors' Facebook and Instagram ads (competitor-meta-ads). One short
   question they can answer with "go".
