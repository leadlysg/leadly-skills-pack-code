# Diagnostics: each finding, its rule, and the least data needed

The audit judges what one page load sends. It does not judge a whole account, and it does not guess what a page
"probably" sends on other days. Each finding below says how it is detected and what must be true before it is said.

## The least data for any page

- **The page loaded** (status below 400, no browser error). If not: `NOT_LOADED`, and nothing else is said about it.
  If tags wait for a cookie-consent click, say so before calling the page untracked.
- **The owner's IDs** to judge `OTHER_ID`. Without them, list every ID seen and ask.
- **The owner's list of expected events** to judge `MISSING_EVENT`. Without it, only `NO_EVENT`, `NO_TAG` and
  `DOUBLE_FIRE` can be said.
- **The code folder** to write a diff. Without it, every fix is an instruction.

## Findings

### DOUBLE_FIRE (worst)

- **Rule:** the same event name to the same ID two or more times in one page load, with no event ID, or with
  different event IDs.
- **Why worst:** every visit or lead is counted twice; the ad platform optimises on inflated results.
- **Same event ID twice:** reported as `SAME_EVENT_ID_TWICE`, "may be counted once; not checked". Meta documents
  de-duplication for a Pixel event paired with a server event, not for two browser events.
- **GA4:** two `page_view` hits from one load is a double. GA4 has no event ID for this.
- **Usual causes:** the base code pasted in the theme and again by a plugin or page builder; the Pixel in the code and
  again in Tag Manager; two Tag Manager tags that do the same thing.

### MISSING_EVENT

- **Rule:** an event the owner listed for this page was not sent on load, and the same platform's tag did send
  something (so the tag works and only the event is missing).
- **Least data:** the owner's `expect` list. A lead that fires on form send is never called missing (see below).

### NO_EVENT and NO_TAG

- `NO_EVENT`: not one Meta or GA4 request on the page. Common on pages made in a page builder outside the site's theme.
- `NO_TAG`: one platform sent requests and the other sent none.
- Both point to **Make Sure Every Lead Gets Counted**, which installs the tags. The auditor does not write base code.

### OTHER_ID

- **Rule:** requests went to a Pixel or GA4 ID that is not the one the owner gave.
- Not always wrong: an agency, a booking widget or an old test. Ask before calling it a problem.

### NOT_TESTED_ON_SUBMIT

- **Rule:** the owner says the lead fires when the form is sent. The audit does not send forms, so it searches the
  code for the call and reports where it is, or that it is not in the code (it may be in Tag Manager).
- Never "passed", never "missing". It is not tested.

### BROKEN_UTM

Checked on every ad link and every link on every page that carries a `utm_` tag. A link with no `utm_` tag is not
checked (most internal links have none, and that is right).

| Problem | Why it matters | Auto-fix? |
|---|---|---|
| Missing `utm_source`, `utm_medium` or `utm_campaign` | Google says always use all three; missing ones show as `(not set)` | No: the owner chooses the value |
| Capital letters in a value | GA4 treats `Facebook` and `facebook` as two sources | Yes: lower case |
| Spaces in a value | Spaces get encoded differently by different tools | Yes: `_` (our house style) |
| A second `?` | Everything after it becomes part of the previous value | Yes: `&` |
| A misspelt tag (`utm_campain`) | GA4 ignores it | Yes, if the closest real tag is clear |
| The same tag twice with different values | Unclear which wins | No |
| Empty value | Same as missing | No |

### UTM_LOST_IN_REDIRECT

- **Rule:** an ad link had `utm_` tags, and the page it finally landed on after redirects has fewer.
- **Why it matters:** the visit arrives with no campaign, so a paid click looks like a direct visit.
- Fixed at the redirect (host settings, a link shortener, a plugin), never in the page code.

## GA4 report checks (optional, with `--live` or a fixture)

- **Least data:** 100 sessions in the last 28 days. Fewer: "not enough data", nothing else.
- **Split sources:** two rows whose source and medium differ only in capital letters. Report both spellings and the
  total.
- **Paid sessions with no campaign:** medium `cpc`, `ppc`, `paid`, `paid_social`, `display` or `cpm` with campaign
  `(not set)` or empty.
- These describe past traffic. They say where to look, not which ad is at fault.

## Tag Manager checks (optional)

- Paused tags are ignored.
- **Possible double:** two tags of the same type, with the same firing triggers and, for custom HTML, the same Pixel
  calls. Reported as "look the same and fire on the same trigger", for the owner to compare. Tag types are not
  interpreted further: their meanings are **not checked**.

## Order of the report

`DOUBLE_FIRE`, `MISSING_EVENT`, `NO_EVENT`, `NO_TAG`, `UTM_LOST_IN_REDIRECT`, `BROKEN_UTM`, `OTHER_ID`,
`SAME_EVENT_ID_TWICE`, `NOT_TESTED_ON_SUBMIT`, `NOT_LOADED`. Within each, the pages the owner's ads send people to come
first.
