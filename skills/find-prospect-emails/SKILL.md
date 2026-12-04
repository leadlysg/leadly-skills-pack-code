---
name: find-prospect-emails
description: "Find the email address each business on a prospect list publishes on its own website, then test each address with an email checker and keep only the ones that work. For agencies and freelancers. Use it when the person says 'find their emails', 'get emails for my prospect list', 'verify these emails', 'email finder', 'which emails bounce', or 'add emails to the sheet'. Needs a Firecrawl API key in FIRECRAWL_API_KEY with Firecrawl's data library (Alexandria) enabled. Uses the sheet from prospect-list, and runs that first if there is none. Every paid step is estimated in credits and waits for a yes."
metadata:
  version: 0.5.1
---

# Find prospects' emails

You read each prospect's own website for the email address it publishes, test each address with MillionVerifier, and
add only the working ones to the sheet. You never guess an address and you never send anything.

## The one tool

**Firecrawl**, through its API, with the person's own key. Firecrawl reads the websites, and the MillionVerifier email
check in Firecrawl's data library (Alexandria) tests the addresses, with the same key. If Firecrawl is not set up,
nothing else is used in its place.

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

1. Look for the newest `prospects-*.csv` in the working folder (from prospect-list). If there is none, say so and run
   the prospect-list skill's steps first, in this chat.
2. Ask these **one at a time**, and nothing else:
   1. How many prospects from the top? [all of them]
   2. Keep addresses that accept all mail but cannot be proven? [no, keep them in a separate column]

## How to call it

Both with `POST https://api.firecrawl.dev/v2/scrape` and `Authorization: Bearer <key>`:

- **Read a page**: `{"url": "<page>", "formats": ["markdown", "rawHtml", "links"], "onlyMainContent": false}`.
- **Test an address**: `{"alexandria": {"provider": "millionverifier", "capability": "people/email-verify",
  "options": {"email": "<address>"}}}`. The answer is in `data.alexandria[0].data`: `result` is `ok`, `catch_all`,
  `unknown`, `invalid` or `disposable`; `role` is true for addresses like info@ or sales@. Credits used are in
  `data.creditsCost`.

Save every answer under `emails-<date>/raw/` so nothing is paid for twice.

## The cost, before each step

Check the current price at https://www.firecrawl.dev/pricing.

- **Reading sites**: 1 credit a page. Up to 3 pages a prospect (home, then contact and about if the home page shows no
  address). Estimate: prospects with a website × 2.
- **Testing addresses**: the check's contract in Firecrawl's library states 10 credits for `ok`, `invalid` or
  `disposable`, and nothing for `catch_all` or `unknown`. Estimate: addresses found × 10 (the most it can cost).

Show each step's estimate before it runs: "Reading N sites is about N credits. Go ahead? [yes / no]", then after
the reading, "Testing N addresses is at most N credits. I will test one first and tell you its real cost. Go ahead?
[yes / no]". Test one address first, read its real `creditsCost`, and re-estimate if it differs.

## Steps

1. **Read each site.** The home page first. Collect addresses from `mailto:` links (strongest) and from the text.
   Throw away junk: image and script file names, the site builder's own addresses, `noreply` and `donotreply`,
   placeholders such as `example`, `yourname`, `email.com`. If the home page has none, read up to two more pages on
   the same site whose address mentions contact, about or team, contact first.
2. **Pick one address per business**: the one linked as `mailto:` most, then one on the business's own domain, then
   any other. Note the page it came from. A free mail address (Gmail, Outlook) is fine if the business publishes it.
3. **Test** each picked address with the email check, one at a time, stopping if credits pass the approved figure.
4. **Label** each: `ok` = Works; `catch_all` = Accepts all, unproven; `unknown` = Unknown; `invalid` or `disposable` =
   Invalid. Keep only Works in the main email column. Put Accepts all in its own column if they said so.
5. Businesses with no website, or no address found: leave the email blank and say "no address published".

## Output

`prospects-<trade>-<area>-<YYYY-MM-DD>-emails.csv` in the working folder: the prospect sheet's columns plus `email,
email_source_page, email_test, email_is_role, email_unproven`. Never overwrite the original sheet. send-leads-to-crm
looks for this file.

## Rules that never bend

- **One tool.** Firecrawl, with the person's own key. No key, no run.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Estimate first, each step.** Show the credits, wait for a yes.
- **Only published addresses.** Never guess a pattern (such as firstname@), never use people-search or data-broker
  sites, never read behind a login.
- **Nothing is sent.** No test emails, no messages. The check talks to the mail server; it sends no mail.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the file name, prospects read, addresses found, how many Work, Accept all, Unknown,
   Invalid, credits used.
2. **What needs you**: prospects with no published address (call or message them instead), role addresses (info@)
   that may not reach the owner.
3. **Next**: offer to make each prospect an audit page (prospect-audit-page) or load them into the CRM
   (send-leads-to-crm). One short question they can answer with "go".
