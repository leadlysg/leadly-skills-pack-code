---
name: prospect-audit-page
description: "Make one private web page per prospect showing what is missing or broken on their website (contact details, tracking, domain, socials, ads), from a quick crawl of each site, and put the pages online on the person's own Cloudflare account, each at a hard-to-guess address, only after a yes. For agencies and freelancers pitching local businesses. Use it when the person says 'audit page for each prospect', 'make a pitch page', 'personalised audit', 'website teardown for prospects', or 'host the audits'. Needs a Cloudflare API token in CLOUDFLARE_API_TOKEN and the account ID in CLOUDFLARE_ACCOUNT_ID. Uses the list from prospect-list and a mini crawl from business-crawl per prospect, and runs those first if missing."
metadata:
  version: 0.5.1
---

# Prospect audit page

You turn each prospect's mini crawl into a short, fair page about their website, build the pages as one small static
site, show exactly what will go online, and put it on the person's Cloudflare account only on a yes.

## The one tool

**Cloudflare**, through its command-line tool Wrangler (`npx wrangler`), with the person's own API token. The pages are
a Cloudflare Worker serving static files. If Cloudflare is not set up, nothing else is used to host the pages.

## Before starting: check the token

Check, without printing them, that `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` are set in the environment or in
`.env` in the working folder:

```
for k in CLOUDFLARE_API_TOKEN CLOUDFLARE_ACCOUNT_ID; do (test -n "$(printenv $k)" || grep -qs "^$k=" .env) && echo "$k set" || echo "$k missing"; done
```

If either is missing, say this and stop:

> This needs a Cloudflare account and an API token. Sign up free at https://dash.cloudflare.com. Then open My Profile,
> API Tokens, Create Token, and use the "Edit Cloudflare Workers" template for your account. Your Account ID is on the
> Workers and Pages overview page. Add two lines to a file named `.env` in this folder: `CLOUDFLARE_API_TOKEN=` and
> `CLOUDFLARE_ACCOUNT_ID=`, each followed by its value. Do not paste them here. Tell me when they are saved.

Never ask for the token in the chat. Never print it. Wrangler reads both from the environment by name. Load `.env`
into the command's environment without echoing it.

Then one free check: `npx wrangler whoami`. Say the account name and ID it shows; if the ID does not match
`CLOUDFLARE_ACCOUNT_ID`, or it says not authenticated, stop and say so.

## What this job needs

1. Look for the newest `prospects-*.csv` (or `*-emails.csv`) in the working folder (from prospect-list). If there is
   none, say so and run the prospect-list skill's steps first, in this chat.
2. Look for a mini crawl per prospect: `crawl-<domain>-mini-*.md` (from business-crawl). For each prospect with a
   website and no crawl, say how many are missing and run the business-crawl skill's mini steps for them, with that
   skill's own key check and cost estimate.
3. Ask these **one at a time**, and nothing else:
   1. How many prospects from the top? [10]
   2. Your name or agency name and how they reach you, for the foot of each page. [from your brand kit]
   3. A name for the site on Cloudflare. [prospect-audits]

## Each page

One page per prospect, from their mini crawl only, every finding with its source:

1. **Their business in one line**, as the crawl found it.
2. **What works**: two or three things the site does well. Be fair.
3. **What is missing or broken**, at most five, most costly first, each in one plain line with why it matters for
   enquiries: no phone or email on the home page; no booking or enquiry form; no Meta Pixel or Google tag (so ads cannot
   learn); no social links; domain expiring soon; no mail records on the domain; links that go nowhere.
4. **One next step** and the person's name and contact.

Rules for the words: only what the crawl found, with its source; no scare words; no claims about their revenue or
rankings that the crawl did not measure; nothing personal about the owner.

Each page sits at a random, hard-to-guess address: `<site address>/<ten random letters and digits>/`. Add
`<meta name="robots" content="noindex, nofollow">` to every page and a `robots.txt` that disallows everything, so
search engines leave them out. There is no index page listing the prospects.

## Build

In `audit-pages-<YYYY-MM-DD>/` in the working folder:

- `site/<code>/index.html` per prospect (one self-contained file: inline styles, no outside scripts or trackers).
- `site/robots.txt`.
- `wrangler.jsonc`: `{"name": "<site name>", "compatibility_date": "<today>", "assets": {"directory": "./site"}}`.
- `codes.csv`: `prospect, website, code, page_address`.

Open two pages locally for the person to look at before anything goes online.

## The cost

Workers with static files run on Cloudflare's free plan within its daily request limit; charges start only above the
plan's limits (check the current limits and prices at https://developers.cloudflare.com/workers/platform/pricing/). Say
so. Nothing is charged by this skill.

## Going online (only on a yes)

Show exactly what will happen, then ask:

> I will run `npx wrangler deploy` in `audit-pages-<date>/`. It creates the Worker `<site name>` on your Cloudflare
> account `<account name>`, and puts N pages online at `https://<site name>.<your workers.dev subdomain>.workers.dev/<code>/`.
> Anyone with a page's address can open it; nobody can list them. To take everything down later:
> `npx wrangler delete <site name>`. Go ahead? [yes / no]

On a clear yes, deploy. Then open one page's address with `curl -I` to check it answers. Write the real addresses into
`codes.csv`. If the person wants their own domain, give them the dashboard steps (Workers and Pages, the Worker,
Domains, Add domain) and let them do it; never leave the subdomain empty, which would take over the root domain.

## Rules that never bend

- **One tool for hosting.** Cloudflare, the person's own token. No token, no pages online.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Nothing goes online without a yes**, after showing the exact command, account, addresses and how to undo it.
- **Only crawl facts.** Every finding has its source; nothing invented, nothing personal.
- **Nobody is contacted.** Sending the links is the person's job.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the folder, how many pages, whether they are online, the `codes.csv` with each address.
2. **What needs you**: pages to read before sending, prospects with no website (no page made).
3. **Next**: offer to load the prospects, with their page addresses, into the CRM (send-leads-to-crm). One short
   question they can answer with "go".
