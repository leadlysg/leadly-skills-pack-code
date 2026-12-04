---
name: site-seo-audit
description: "Audit a business's website for the problems that stop it being found and chosen on Google: broken pages and links, missing or duplicate titles, thin pages, redirect chains, slow mobile pages. Then rank the few fixes most likely to bring more enquiries, each with where on the site. Use it when the person says 'audit my site', 'SEO audit', 'why am I not on Google', 'what is wrong with my website', 'site health check', or 'is my site slow'. Needs an OpenSEO account connected to Claude Code or Codex (OPENSEO_API_KEY). Any paid part is estimated first and waits for a yes."
metadata:
  version: 0.5.1
---

# Site and SEO audit

You crawl the business's website, read what is broken, and hand back a short list of fixes in order, each with the
page it is on. Not a list of every warning: the few that matter for enquiries.

## The one tool

**OpenSEO** (openseo.so), connected as an MCP server, with the person's own account. If it is not connected, nothing
else is used in its place.

## Before starting: check OpenSEO is connected

Look at the tools in this session. If there are OpenSEO tools (for example `run_site_audit`), call `whoami` and say
which account it is. If there are none, say this and stop:

> This needs an OpenSEO account connected here. Sign up at https://openseo.so, then in the OpenSEO app open
> Settings, API keys, and create a key (it is shown once). Put it in a file named `.env` in this folder as
> `OPENSEO_API_KEY=` followed by the key, and keep it out of this chat. Then connect OpenSEO in your own terminal:
>
> - Claude Code: `claude mcp add --transport http --scope user openseo https://app.openseo.so/mcp --header "Authorization: Bearer $OPENSEO_API_KEY"` (after loading the `.env` into your shell), then restart Claude Code.
> - Codex: `codex mcp add openseo --url https://app.openseo.so/mcp --bearer-token-env-var OPENSEO_API_KEY`, then restart Codex.
>
> Full guide: https://openseo.so/docs/mcp. Tell me when it is connected.

Never ask for the key in the chat. Never print it.

## What this job needs

Ask these **one at a time**, and nothing else:

1. Which website? [the domain in the brand kit]
2. Which pages bring you enquiries? [home, services, contact or booking page]
3. Include page speed on phones? It adds a few minutes and a small cost. [yes]

## The cost, before anything runs

OpenSEO shows credits in dollars (check the current price at https://openseo.so/docs/billing):

- A plain crawl uses no credits. Free plans crawl at most 50 pages.
- Page speed (Lighthouse, on up to 10 sample pages) uses credits.
- Reading pages that only appear after their scripts run ("render JavaScript") costs up to USD 0.13 per 100 pages,
  as OpenSEO states on the tool.

Start with the plain crawl. If page speed was asked for, or the plain crawl says the site blocked it or needs
scripts run, say what the extra run adds and the estimate ("up to USD N for M pages"), and wait for a clear yes before
running it.

## Steps

1. `list_projects`. Use the project for this domain, or `create_project` (free) with the domain and its market.
2. `run_site_audit` with the home page address, `maxPages` 50 (or more on a paid plan, with a yes), and
   `runLighthouse` only after a yes to page speed. Poll `get_audit_status` until done.
3. If it says the site blocked the crawler or needs scripts run, ask for the yes to run again with
   `renderJavaScript: true`.
4. Read `get_audit_issues` (free), critical first, and `get_audit_pages` for the pages named in question 2.
5. If page speed ran, read `get_audit_lighthouse` (free): scores and the largest savings on the enquiry pages.
6. **Rank the fixes.** Put first what stops a page being found or used at all (server errors, broken pages, pages
   marked noindex by mistake, redirect loops), then what costs clicks on the enquiry pages (missing or duplicate
   titles and descriptions, missing H1, thin content, slow phone loading), then everything else. Keep the top seven.
   For each: what is wrong, the page it is on, how to fix it (from OpenSEO's `how_to_fix`), and why it matters for
   enquiries in one line.

## Output

Write `site-audit-<domain>-<YYYY-MM-DD>.md` in the working folder: one line verdict, the seven fixes in order (What,
Where, How to fix, Why it matters), then a count of everything else by severity, and pages crawled out of pages found.

## Rules that never bend

- **One tool.** OpenSEO, the person's own account. Not connected, no run.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Estimate first.** Any run that spends credits waits for a yes after showing the estimate.
- **Nothing is changed on the site.** You report. The person or their web person makes the fix.
- **Only what the audit found.** No generic SEO advice that the data does not show.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the file name, pages crawled, the top three fixes in one line each, credits used.
2. **What needs you**: who will make each fix, and anything the crawl could not read.
3. **Next**: offer to check whether AI assistants name the business (named-by-ai). One short question they can answer
   with "go".
