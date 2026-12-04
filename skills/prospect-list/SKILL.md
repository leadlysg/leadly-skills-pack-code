---
name: prospect-list
description: "Build a list of local businesses in one trade and area to approach as clients: name, website, phone, address, Google rating and review count, with chains and closed businesses dropped and the rest ranked by fit. For agencies and freelancers. Use it when the person says 'prospect list', 'find businesses to pitch', 'list of <trade> in <area>', 'lead list', 'find clients in', or 'scrape Google Maps for'. Needs a Firecrawl API key in FIRECRAWL_API_KEY with Firecrawl's data library (Alexandria) enabled. Every paid call is estimated in credits and waits for a yes."
metadata:
  version: 0.5.1
---

# Prospect list

You search the map listings for one trade in one area, keep the independent businesses that are open, and rank them
by how good a fit they are. You hand back a sheet. You never contact anyone.

## The one tool

**Firecrawl**, through its API, with the person's own key. The listings come from the Maps business search in
Firecrawl's data library (Alexandria), called with the same key. If Firecrawl is not set up, nothing else is used in
its place.

## Before starting: check the key

Check, without printing it, that `FIRECRAWL_API_KEY` is set in the environment or in `.env` in the working folder:

```
test -n "$FIRECRAWL_API_KEY" && echo set || (grep -qs '^FIRECRAWL_API_KEY=' .env && echo "set in .env" || echo missing)
```

If it is missing, say this and stop:

> This needs a Firecrawl API key. Sign in or sign up at https://www.firecrawl.dev, open the API keys page in your
> dashboard and copy the key. Add one line to a file named `.env` in this folder: `FIRECRAWL_API_KEY=` followed by the
> key. Do not paste the key here. Tell me when it is saved.

Never ask for the key in the chat. Never print it. Then one free check: `GET https://api.firecrawl.dev/v1/team/credit-usage`
with `Authorization: Bearer <key>`. Say the credits left.

## What this job needs

Ask these **one at a time**, and nothing else:

1. Which trade? [for example plumbers, physiotherapists, dentists]
2. Which area? [a city, or a country with its main districts]
3. How many prospects? [50]
4. What makes a good fit for you? [independent, has a website, 10 to 300 reviews, rated 3.5 or more]

## How to call it

`POST https://api.firecrawl.dev/v2/scrape` with `Authorization: Bearer <key>` and the JSON body:

```
{"alexandria": {"provider": "firecrawl-maps", "capability": "businesses/search",
  "options": {"query": "<trade> in <area>", "country": "<two-letter code>"}}}
```

Up to 20 places come back per page, in `data.alexandria[0].data.results`, with `has_more` and `next_cursor`; send
`"cursor": "<next_cursor>"` with the same query for the next page. `country` is a hard filter (places elsewhere are
dropped); `locality` can pin a district. The credits used are in `data.creditsCost`. Save every answer under
`prospects-<date>/raw/` so nothing is paid for twice.

If the first call answers that the data library is not enabled or that terms must be accepted, show the dashboard
address the answer gives, and stop.

## The cost, before anything runs

Each page of up to 20 places cost 10 Firecrawl credits in use (Nov 2026; check the current price at
https://www.firecrawl.dev/pricing). Estimate pages as (prospects wanted × 2) ÷ 20, rounded up, because chains, closed
places and poor fits are dropped; add district searches if the area is large (2 pages each).

Say: "This is an estimate of about N Firecrawl credits. You have M left. Go ahead? [yes / no]". Wait for a clear yes.
Run the first page, compare its real `creditsCost` with 10; if it is higher, re-estimate and ask again.

## Steps

1. **Search.** The main query to its end (follow the cursor while `has_more` is true), within the estimate. If the
   area is large and the main search runs dry, search by district ("<trade> <district>"), 2 pages each.
2. **Keep** per place: `name`, `website`, `phone`, `phone_e164`, `address`, `rating`, `review_count`, `categories`,
   `business_status`, `maps_url`, `feature_id`, `place_id`.
3. **De-duplicate** by `feature_id` (pages repeat places).
4. **Drop closed**: `business_status` of `permanently_closed` or `temporarily_closed`.
5. **Drop chains**: the same website or the same name before a branch suffix (" - <district>") at three or more
   places, or a name the person says is a chain. Keep a count of what was dropped and why.
6. **Rank by fit**, using their answer to question 4: in the trade (categories match), independent, has a website, in
   the review range, rated at or above the line. Give each a fit score 0 to 5 and one line on why.
7. Cut to the number they asked for, best fit first.

## Output

`prospects-<trade>-<area>-<YYYY-MM-DD>.csv` in the working folder, columns: `rank, fit_score, why, name, website,
phone, phone_e164, address, rating, review_count, categories, maps_url, feature_id`. Plus a short note in the reply:
how many found, how many dropped as closed, as chains, as poor fits. find-prospect-emails and prospect-audit-page look
for this file.

## Rules that never bend

- **One tool.** Firecrawl, with the person's own key. No key, no run.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Estimate first.** Show the credits, wait for a yes.
- **Businesses only.** Public business listings; no personal details beyond what the business lists.
- **Nobody is contacted.** You hand over a sheet.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the file name, prospects kept, dropped (closed, chains, poor fit), credits used.
2. **What needs you**: places with no website (they need another way in), anything you were unsure was a chain.
3. **Next**: offer to find and verify each prospect's email (find-prospect-emails). One short question they can
   answer with "go".
