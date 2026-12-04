---
name: analytics-search-console-report
description: "Compare a website's last period with the one before, from Google Analytics 4 and Google Search Console together: visits by source, enquiries or other key events, top pages, and the Google searches gaining and losing clicks. Use it when the person says 'website report', 'analytics report', 'Search Console report', 'how is my website doing', 'month on month traffic', 'which searches bring visitors', or 'why did my traffic drop'. Needs a Google service account key file (path in GOOGLE_APPLICATION_CREDENTIALS) with read access to the GA4 property and the Search Console property. Free: Google does not charge for these reads."
metadata:
  version: 0.5.1
---

# Analytics and Search Console report

You pull the same two periods from Google Analytics 4 and Search Console, compare them, and say in plain words what
moved and the likely reason. Numbers come only from Google's answers.

## The one tool

**A Google service account** (a robot Google login, held as a key file on the person's own computer) with Viewer access
to their GA4 property and Restricted access to their Search Console property. If it is not set up, nothing else is used
in its place.

## Before starting: check the key file

Check, without printing anything from it, that these are set in the environment or in `.env` in the working folder:
`GOOGLE_APPLICATION_CREDENTIALS` (the path to the key file), `GA4_PROPERTY_ID` (digits only) and `GSC_SITE_URL`
(for example `https://www.example.com/`, or `sc-domain:example.com` for a domain property), and that the file exists.

```
for k in GOOGLE_APPLICATION_CREDENTIALS GA4_PROPERTY_ID GSC_SITE_URL; do (test -n "$(printenv $k)" || grep -qs "^$k=" .env) && echo "$k set" || echo "$k missing"; done
```

Never open, print or copy the key file's contents. Read it only through Google's own library, by its path.

If anything is missing, guide the set-up once, step by step, then stop until they say it is done:

1. In https://console.cloud.google.com, pick or create a project.
2. APIs and services, Library: enable **Google Analytics Data API** and **Google Search Console API**.
3. IAM and admin, Service accounts: create a service account (no roles needed). Open it, Keys, Add key, Create new key,
   JSON. Save the file into a folder outside any shared or synced folder, and never into a git repository.
4. Copy the service account's email address (it ends in `iam.gserviceaccount.com`).
5. Google Analytics: Admin, Property access management, add that email as **Viewer**. The property ID is under Admin,
   Property details.
6. Search Console: Settings, Users and permissions, Add user, that email, permission **Restricted**.
7. Add three lines to `.env` in this folder: `GOOGLE_APPLICATION_CREDENTIALS=` the full path to the key file,
   `GA4_PROPERTY_ID=` the digits, `GSC_SITE_URL=` the property exactly as Search Console shows it.

Then one test read of each (yesterday's sessions; last week's clicks). A `403` means the email was not added to that
property yet: say which one, and stop.

## What this job needs

Ask these **one at a time**, and nothing else:

1. Week on week or month on month? [month on month]
2. Which pages matter most? [home, services, contact or booking page]
3. What counts as an enquiry on your site? [the key event your GA4 marks, for example a form sent or a booking]

Compare only whole periods (the last full month against the one before, or the last full week against the one
before). Search Console data lags two to three days; say so if the last days are missing.

## The cost

None. Google does not charge for these reads. Say so once.

## Steps

Use Python with Google's `google-auth` library (`pip install google-auth requests`), credentials from the key file's
path, scopes `https://www.googleapis.com/auth/analytics.readonly` and
`https://www.googleapis.com/auth/webmasters.readonly`. Save each raw answer under `website-report-<date>/raw/`.

1. **Traffic by source.** `POST https://analyticsdata.googleapis.com/v1beta/properties/<GA4_PROPERTY_ID>:runReport`
   with both periods as `dateRanges`, dimension `sessionDefaultChannelGroup`, metrics `sessions`, `totalUsers`,
   `keyEvents`.
2. **Pages.** The same report with dimension `pagePath` (or `landingPage`), metrics `screenPageViews`, `sessions`,
   `keyEvents`, top 25.
3. **Enquiries.** The same with dimension `eventName`, filtered to the key event they named.
4. **Searches.** `POST https://www.googleapis.com/webmasters/v3/sites/<GSC_SITE_URL, URL-encoded>/searchAnalytics/query`
   once per period with `dimensions: ["query"]`, `rowLimit` 1000; then again with `dimensions: ["page"]`. Keep clicks,
   impressions, click rate, average position.
5. **Compare.** For each number: this period, last period, change. List the searches **gaining** and **losing** the
   most clicks, and searches with many impressions but few clicks (a title or description to rewrite).
6. **Say why.** Name the one link that moved most: fewer people searching (impressions down), lower on Google
   (position down), fewer clicking (click rate down), or visitors not enquiring (sessions held, key events down).
   Small numbers (under about ten enquiries a period) may be chance: say so.

## Output

`website-report-<YYYY-MM-DD>.md` in the working folder: one line verdict; a table of visits by source and enquiries
for both periods; the pages that matter; searches gaining; searches losing; three things to look at. Also
`searches-<YYYY-MM-DD>.csv` with columns `query, clicks_now, clicks_before, impressions_now, impressions_before,
position_now, position_before`.

## Rules that never bend

- **One tool.** The person's own Google service account. Not set up, no run.
- **The key file stays private.** Never open, print, copy or commit it. Never ask for it in the chat.
- **Read only.** Viewer and Restricted access; nothing is changed in Analytics or Search Console.
- **Only Google's numbers.** A missing figure is `-`.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the two file names, the one line verdict, the periods compared.
2. **What needs you**: the three things to look at, one line each.
3. **Next**: if searches are slipping, offer weekly rank tracking (rank-tracking) or a site audit (site-seo-audit).
   One short question they can answer with "go".
