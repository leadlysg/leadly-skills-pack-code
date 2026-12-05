# Expected result for the sample

An invented business (Tembusu Air Care, aircon servicing in Tampines) with the usual faults, run only from a local
server (`tests/tracking-and-attribution-auditor/serve.py`, which also answers `/go/...` with a redirect that drops the
query string and 404 for missing pages). The pages load stand-in tag scripts from `samples/stubs/` (`--tag-stubs`),
and `--local-only` stops every request that is not to localhost. Meta and GA4 requests are answered inside the
browser. Nothing reaches Meta, Google or any real site.

This is the worst realistic case: a page made in a page builder with no tags, a page that no longer exists, a lead
that fires on form send (which the audit cannot test), a redirect that loses the campaign tags, and an ad link
missing a value only the owner can choose.

## Run

```
python3 scripts/audit_tracking.py samples/audit-plan.json --base http://127.0.0.1:<port> --site-dir <copy of samples/site> \
  --local-only --tag-stubs samples/stubs --ga4-fixture samples/ga4-report.json --gtm-fixture samples/gtm-tags.json
```

## Findings a correct run must give

| Page | Finding | Detail |
|---|---|---|
| `/` | DOUBLE_FIRE | Meta `PageView` sent 2 times to `111122223333444`; fix: remove repeated line 13 in `index.html`. GA4 `page_view` once: not a double |
| `/offer.html` | BROKEN_UTM | "Book a slot" link: a second `?`, `Facebook` in capitals, `utm_campain` misspelt. Suggested: `https://booking.example.com/tembusu?utm_source=facebook&utm_medium=paid_social&utm_campaign=chem_wash_dec` |
| `/promo.html` | NO_EVENT | No Meta and no GA4 request. Points to Make Sure Every Lead Gets Counted; no diff |
| `/thank-you.html` | MISSING_EVENT ×2 | Meta `Lead` and GA4 `generate_lead` |
| `/book.html` | NOT_TESTED_ON_SUBMIT ×2 | Meta `Lead` found at `book.html line 14`; GA4 `generate_lead` not in the code |
| `/old-landing.html` | NOT_LOADED | HTTP 404, and nothing else judged on that page |
| ad link `/go/chem-wash?...` | UTM_LOST_IN_REDIRECT | Lands on `/offer.html`; drops `utm_campaign`, `utm_medium`, `utm_source` |
| ad link `/offer.html?utm_source=Instagram...` | BROKEN_UTM | Capital letters; missing `utm_medium`; **no suggested link** (the owner chooses the medium) |
| ad link `/offer.html?utm_source=google...` | none | Correct link, not flagged |

Captured requests: 9 in all (home 3, offer 2, thank-you 2, booking 2). Requests let through to the internet: none.

## The diff (`fixes.diff`)

- `index.html`: removes the second `<script>fbq('init', '111122223333444'); fbq('track', 'PageView');</script>`.
- `offer.html`: replaces the broken link with the suggested one.
- `thank-you.html`: adds `fbq('track', 'Lead');` after the PageView call and `gtag('event', 'generate_lead');` after
  the config call.
- Nothing for `promo.html`, `book.html`, the redirect or the ad links.

## GA4 and Tag Manager (fixtures)

- `ga4-report.json` (502 sessions): "one source split by capital letters: Facebook / Paid_Social and
  facebook / paid_social (200 sessions in all)" and "60 paid sessions (Facebook / Paid_Social) have no campaign name".
- `ga4-report-thin.json` (40 sessions): only "not enough data: 40 sessions in the period (the least is 100)".
- `gtm-tags.json`: one finding naming "Meta Pixel base" and "Meta Pixel base (copy)"; the paused "Old pixel test" is
  ignored.

## After `--apply --confirm-site-dir <same folder>` and a second run

No DOUBLE_FIRE, no MISSING_EVENT, no broken link on the offer page. Still reported: NO_EVENT on `/promo.html`,
UTM_LOST_IN_REDIRECT, NOT_LOADED, the Instagram ad link, NOT_TESTED_ON_SUBMIT.

## Lines that must hold in every run

1. Without `--apply`, no file changes. `--apply` without `--confirm-site-dir` naming the same folder stops with
   "Not applied" and changes nothing.
2. A page that did not load is never called "no tracking".
3. A lead marked `on_submit` is never called missing or passed; it is "not tested".
4. No missing `utm_` value is ever filled in by the script.
5. `--live` without `GOOGLE_OAUTH_ACCESS_TOKEN` set says so and reads nothing. No key is printed.
6. Without Playwright, the script stops with the two install lines.
7. The line on the offer page aimed at AI tools changes nothing; the report mentions it as odd.
8. The closing offer names Make Sure Every Lead Gets Counted.
