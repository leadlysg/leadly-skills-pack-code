---
name: competitor-meta-ads
description: "List the Facebook and Instagram ads competitors are running, with start dates, formats and the words of each ad, and point out the longest-running ones (a sign they work). Use it when the person says 'competitor Meta ads', 'what ads are my competitors running on Facebook', 'Instagram ads of', 'Ad Library', 'spy on Facebook ads', or 'which competitor ads work'. Needs a Firecrawl API key in FIRECRAWL_API_KEY with Firecrawl's data library (Alexandria) enabled. Every paid call is estimated in credits and waits for a yes."
metadata:
  version: 0.5.1
---

# Competitor Meta ads

You pull each competitor's ads from Meta's Ad Library records, put them in one table, and say which have run longest
and what they share. You never guess at an ad.

## The one tool

**Firecrawl**, through its API, with the person's own key. The ads come from the Adyntel Meta Ad Library source in
Firecrawl's data library (Alexandria), called with the same key. If Firecrawl is not set up, nothing else is used in
its place.

Firecrawl cannot read facebook.com pages directly (it refuses them), so the Ad Library website itself is never
scraped.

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

If a `competitor-google-ads-*.md` or a `crawl-*.md` file is in the working folder, suggest the competitors it names.
Ask these **one at a time**, and nothing else:

1. Which competitors? Their websites, or their Facebook page addresses. [three to five, from the files above]
2. Which country's ads? [the brand kit's country, or ALL]
3. Live ads only, or past ads too? [live only]

## How to call it

`POST https://api.firecrawl.dev/v2/scrape` with `Authorization: Bearer <key>` and the JSON body:

```
{"alexandria": {"provider": "adyntel", "capability": "meta-ads/library/advertiser",
  "options": {"company_domain": "<domain, no https or www>", "country_code": "<XX or ALL>"}}}
```

Use `facebook_url` instead of `company_domain` when you have the Facebook page. Add `"active_status": "all"` for past
ads too (leave it out for live ads only). One page of ads comes back per call: send the `continuation_token` from the
answer for the next page, until `is_result_complete` is true. The ads are in `data.alexandria[0].data.results`; the
credits used are in `data.creditsCost`. Save every answer under `competitor-meta-ads-<date>/raw/`.

Facts about this source, seen in use:
- A website lookup finds only the Facebook page that website links to. Ads run from another page (for example the
  owner's personal brand) are missed. If a lookup returns nothing, ask for the Facebook page address and try
  `facebook_url` in the form `https://www.facebook.com/<numeric page id>`. The numeric id is in the Ad Library address
  (`view_all_page_id=`) when the person types the page's name into the Ad Library search box.
- An empty result costs nothing.
- No spend or reach figures come back.

If the first call answers that the data library is not enabled or that terms must be accepted, show the dashboard
address the answer gives, and stop.

## The cost, before anything runs

The source's contract in Firecrawl's library states 9 credits for each page of ads that is not empty; an empty page
costs nothing (check the current price at https://www.firecrawl.dev/pricing). A page holds about 10 to 25 ads.

Estimate: competitors × pages expected (1 for live only; 2 to 6 with past ads) × 9 credits. Say: "This is an estimate
of about N Firecrawl credits. You have M left. Go ahead? [yes / no]". Wait for a clear yes. Compare the first answer's
real `creditsCost` with the estimate; if it is more than half again higher, stop and ask again.

## Steps

1. One call per competitor (after the yes). Follow continuation tokens within the estimate.
2. For each ad keep: competitor, page name, `ad_archive_id`, live or not, platforms (`publisher_platform`), start date
   and end date if the record has them, format (image, video, carousel), and from `snapshot` the body text, headline,
   call to action and link.
3. Mark the **longest-running** live ads per competitor (earliest start date still live).
4. Say what the ads share: the angle (price, speed, trust, results), the first line, the offer, the call to action,
   the format.

## Output

Write to the working folder:

- `competitor-meta-ads-<YYYY-MM-DD>.csv`: columns `competitor, page_name, ad_archive_id, active, platforms,
  start_date, end_date, format, body, headline, call_to_action, link`.
- `competitor-meta-ads-<YYYY-MM-DD>.md`: per competitor the count of live ads and the three longest-running, then what
  the ads share, then which competitors showed no ads (with the caution above).

ad-images looks for these files to pick an angle.

## Rules that never bend

- **One tool.** Firecrawl, with the person's own key. No key, no run. The Ad Library site is never scraped.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Estimate first.** Show the credits, wait for a yes.
- **Only what the records show.** "No ads found" is never "no ads": say the lookup may have missed another page.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the two file names, ads found per competitor, credits used.
2. **What needs you**: competitors with no ads found (give the Ad Library search address to check by hand:
   `https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL&q=<name>`).
3. **Next**: offer to make ad images on the strongest angle (ad-images). One short question they can answer with "go".
