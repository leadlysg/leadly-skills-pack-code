---
name: business-crawl
description: "Profile any business from its website address, at one of three depths: mini (a one-screen card), mid (site, domain, tracking, ads, socials, links out) or rip-it-apart (everything in mid plus who owns and runs it, related companies and sites, the site's history, and every claim checked and graded). Use it when the person says 'crawl this site', 'mini crawl', 'mid crawl', 'rip it apart', 'look into this business', 'what is this company', 'due diligence on', or pastes a website address and wants to know who is behind it. Needs a Firecrawl API key in FIRECRAWL_API_KEY. Works for any kind of business. Not for profiling private people, and not for bulk lists."
metadata:
  version: 0.5.1
---

# Business crawl

You read one business's website and the public record around it, and hand back facts with their sources. You never
guess. A fact without a source is struck out.

| Depth | Pages read | What it answers |
|---|---|---|
| **mini** | 2 at most | What is this, how to reach it, is it worth a closer look |
| **mid** | 6 at most | How it is built and tracked, whether it advertises, where its audience lives |
| **rip-it-apart** | 25 at most | Who owns and runs it, what else they run, what changed over time, which claims hold |

## The one tool

**Firecrawl**, through its API, with the person's own key. Firecrawl reads the pages and runs the web searches.
Plain free commands on the person's own computer (`curl`, `whois`, `dig`) read raw HTML, domain and DNS records. If
Firecrawl is not set up, nothing else is used in its place.

## Before starting: check the key

Check, without printing it, that `FIRECRAWL_API_KEY` is set in the environment or in a `.env` file in the working
folder:

```
test -n "$FIRECRAWL_API_KEY" && echo set || (grep -qs '^FIRECRAWL_API_KEY=' .env && echo "set in .env" || echo missing)
```

If it is missing, say this and stop:

> This needs a Firecrawl API key. Sign in or sign up at https://www.firecrawl.dev, open the API keys page in your
> dashboard and copy the key. Then add one line to a file named `.env` in this folder:
> `FIRECRAWL_API_KEY=` followed by the key. Do not paste the key here. Tell me when it is saved.

Never ask for the key in the chat. Never print it, echo it or write it into any other file. In code, read it from the
environment or `.env` by name.

Then make one free check that the key works: `GET https://api.firecrawl.dev/v1/team/credit-usage` with the header
`Authorization: Bearer <key>`. Say how many credits are left. If the call is refused, say the key was not accepted and
stop.

## What this job needs

Ask these **one at a time**, and nothing else:

1. Which website? [the address they gave]
2. How deep? [mini]

Several websites means one run per site.

## The cost, before anything is read

Firecrawl charges credits: 1 credit a page read, 2 credits for each 10 search results (check the current price at
https://www.firecrawl.dev/pricing). Estimate from the depth and show it:

| Depth | Estimate |
|---|---|
| mini | about 2 to 3 credits (2 pages, 1 search) |
| mid | about 10 to 20 credits (up to 6 pages, up to 6 searches, social profiles) |
| rip-it-apart | about 40 to 80 credits (up to 25 pages, past copies of the site, registries, many searches) |

Say: "This is an estimate of about N Firecrawl credits. You have M left. Go ahead? [yes / no]". Wait for a clear yes.
If the real count passes the estimate by more than half during the run, stop, say so, and ask again.

## How to call Firecrawl

- Read a page: `POST https://api.firecrawl.dev/v2/scrape` with JSON `{"url": "<page>", "formats": ["markdown", "rawHtml", "links"], "onlyMainContent": false}`.
- Search the web: `POST https://api.firecrawl.dev/v2/search` with JSON `{"query": "<words>", "limit": 10}`. The answer
  says `creditsUsed`.
- List a site's pages: `POST https://api.firecrawl.dev/v2/map` with JSON `{"url": "<site>"}`.

All with the header `Authorization: Bearer <key>`. Save every raw answer under `crawl-<domain>-<date>/raw/` so nothing
is paid for twice. Keep a running count of credits used.

Firecrawl refuses facebook.com pages. For Meta ads, give the Ad Library address for the person to open:
`https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL&q=<brand>`. Never guess at ads.

## Steps: mini

About ten calls. Pages: the home page, plus contact or about if the home page has no contact details.

1. **What it is**: the kind of business, who it serves, what it offers, the area, in two sentences.
2. **Contact and entity**: email, phone, address, WhatsApp, hours, the company's legal name if the page or footer shows it.
3. **Main call to action**: the one or two things the home page pushes (call, form, booking, sign-up, checkout).
4. **Build and tags**: one `curl` of the home page. What the site is built on, and any Meta Pixel, Google tag, Google
   Ads, Tag Manager, TikTok or LinkedIn IDs. Say that tags added by script after the page loads are missed.
5. **Domain**: `whois` (registrar, created, expires, registrant if public) and `dig` for A, NS and MX (host and mail provider).
6. **Social links on the site**: the links only, as found in the header and footer. Say plainly if there are none.
7. **Meta ads**: the Ad Library address, for them to open.
8. **Links out**: every outbound link on the home page, full address.

Anything not found is marked `not found`. Do not look further.

**Card**: two sentences, then one table (Item, Finding, Source), then the links out as a plain list. Close with one
line: whether mid or rip-it-apart looks worth running, and why. Say how many pages were opened.

## Steps: mid

Everything in mini, at more depth. Two halves; check them against each other at the end.

**Site and domain**

1. **Business**: what it offers, area, prices or packages shown, how it positions itself, legal name, licence or
   registration numbers shown, every contact detail.
2. **How a visitor becomes a customer**: each action the site pushes, and the tool behind it where visible (booking
   widget, form provider, chat widget, payment provider).
3. **Site map**: `/sitemap.xml` and `/robots.txt` with `curl`, then the home page and the pages that matter for this kind
   of business (about, contact, main services, prices, locations). Six pages at most. Say pages opened out of pages listed.
4. **Build and tracking**: from raw HTML, the site builder or framework, host, and every tag ID (Meta Pixel, Google
   tag, Google Ads, Tag Manager, TikTok, LinkedIn), plus email, CRM, chat, analytics and call-tracking tools.
5. **Domain**: `whois`, and `dig` for A, NS, MX and TXT (TXT records often reveal the services they use).
6. **Links out**: every outbound link on the pages read, with where it was found.

**Ads and socials**

1. **Social links** on the site, and any profiles found by search, on whichever platforms this kind of business uses.
   For each: address, handle, followers, bio, link-in-bio target, how recently and how often it posts, what it posts.
   If a platform refuses the read, say so and give what the search result shows, labelled as a search snippet.
2. **Meta ads**: the Ad Library address, for them to open. Offer the competitor-meta-ads skill for the full list.
3. **Other presence**: wherever this kind of business shows up off its own site: map listings, directories, trade
   bodies, review sites, marketplaces, job boards, press. Address and one line each.

**Check the halves**: social links on the site against the profiles found; ad tags in the code against whether ads
are running; claims on the site against claims on the profiles. Name every mismatch.

**Report**: three to five plain sentences (what the business is, how it wins customers, whether it advertises,
where its audience lives), then: Business, How a visitor becomes a customer, Domain, Build and tracking, Meta ads,
Socials, Links out (grouped), Gaps (everything `not found` or `blocked`, every mismatch, every address to open by hand).

## Steps: rip-it-apart

Everything in mid, at full depth, then the people, the network, the history, and an attack on the facts.

1. **Site, deep**: every distinct page type in the sitemap, up to 25 pages; count the rest. Read the legal pages in
   full (terms, privacy, refunds) for company names, addresses, governing law and named officers. Record every claim
   the site makes about itself: numbers served, review counts, years in business, awards, certifications, "as seen
   in", guarantees, founder story, team named. Subdomains, free, from
   `curl "https://crt.sh/?q=%25.<domain>&output=json"`.
2. **Ads, socials, presence, deep**: search each platform directly; record when each profile started where visible;
   collect review counts and ratings from every review site found, with the date read; list who promotes the business.
3. **Company and people**: find the company in its country's official registry (OpenCorporates as the free index,
   then the registry itself). Number, status, date formed, registered office, officers. Owners and officers named by
   the registry, the legal pages, press or professional profiles. Related companies: same officers or same registered
   address. Trademarks for the brand. Regulator actions or court cases naming the company or its officers in their
   business role.
4. **Network and history**: search each tag ID, email, phone and address in quotes to find other sites carrying the
   same one (a shared ad or analytics ID, email, phone or address is a tie; a shared host or theme is not). History,
   free: `curl "https://web.archive.org/cdx/search/cdx?url=<domain>*&output=json&collapse=urlkey&limit=500"` for the
   captures, then open up to ten past copies at `https://web.archive.org/web/<timestamp>/<url>` chosen to show change
   in offer, name, prices, claims and team.
5. **Attack the facts**: for the claims that matter most and the ones resting on one source, look for an independent
   source that contradicts each. Check review counts against the review sites, "as seen in" against the outlet, awards
   against the issuer, years in business against the registry and the first archived copy.

**Limits on people**: people appear only through their role in the business. Record only what is openly published by
the person, the business, an official record or the press. Never use people-search or data-broker sites, leaked data,
or anything behind a login or paywall. Leave out ID numbers, full dates of birth, and family members with no role in
the business. Same name is not same person: link a person to another company only when a second detail matches;
otherwise mark it a hunch. If a registry sells the full record, give its price and stop; never buy.

**Grades**: every material fact is **proven** (a primary record, or two independent sources that agree), **tested**
(one credible source, not contradicted) or **hunch** (an inference, a snippet, one uncorroborated page, a name match).
The site's own words are never independent evidence for its own claims.

**Report**: five to eight plain sentences (what it is, who is behind it, what else they run, how it wins customers,
which claims hold and which do not, the biggest unknown), then: Business, Company (registry facts), People (Name, Role,
Source, Grade, Other companies), Related companies and sites (with the tie), Domain build and tracking, Ads, Socials,
Presence and reputation, History (dated), **Fact table** (Claim, Who makes it, Evidence for, Evidence against, Grade),
Contradictions, Links out, Gaps. Counts throughout: pages opened out of pages listed, archived copies opened out of
captures listed, registries searched.

## Output

Write the card or report to `crawl-<domain>-<depth>-<YYYY-MM-DD>.md` in the working folder, raw answers under
`crawl-<domain>-<date>/raw/`. Other skills look for this file (prospect-audit-page uses the mini card).

## Rules that never bend

- **One tool.** Firecrawl, with the person's own key. No key, no run. No other reader or search in its place.
- **Keys stay out of the chat.** Read from the environment or `.env` only. Never ask for one, never print one.
- **Estimate first.** Show the estimated credits and wait for a yes before the first paid call.
- **No logins, no forms, no contact with the business.** Read public pages only.
- **Facts carry their source.** Unverifiable items are `not found` or `blocked`, never guessed.
- **No assumed business model.** Report what this site has, not what the last one had.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the file name and where it is, pages opened, credits used.
2. **What needs you**: each address to open by hand (the Ad Library at least), each paid record not bought, each gap.
3. **Next**: offer the next depth up if it looks worth it, or competitor-meta-ads for their ads. One short question
   they can answer with "go".
