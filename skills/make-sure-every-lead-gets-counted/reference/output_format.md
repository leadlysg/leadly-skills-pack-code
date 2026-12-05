# Output format: the tracking report

The owner reads the report; their developer reads the diff. Keep the report to one screen, with the diff after it.
Every number in it comes from the test runs, never from a guess.

## Shape

```
Tracking report: <site>, <date>
Tested: <pages>, in a headless browser. Mode: <hits stopped | sent to Meta and Google>.

What was wrong
- <one line per fault, worst first>

What changed (written after your yes on <date>)
- <page>: <ADD / FIX lines>
Left for you to decide (ASK)
- <line> | none

Each action, before and after
| Action | Meta | GA4 | Before | After |

Test enquiry
- <sent once on <date>, landed on <page>, counted once> | not sent (no yes given)

Confirm in your accounts (the script cannot see this part)
1. Meta Events Manager, Test events ...
2. Google Tag Assistant ...
3. GA4: mark generate_lead as a key event, if you want it counted as a conversion.

Not checked
- <each thing the test could not prove>

Next: <one skill>
```

Then the diff, unchanged from the installer's output.

## Filled example

Input (the sample in `samples/`): an invented aircon servicing business in Tampines with three pages
(`index.html`, `services.html`, `thank-you.html`). Pixel ID `111111111111111` and Google tag `G-TEST000001`, both
invented. Actions: "Enquiry form sent" (the form goes to `thank-you.html`) and "WhatsApp button pressed". No value
per lead given. Tested on the owner's computer with stand-in tags.

```
Tracking report: Sunbird Aircon Servicing (sample), 5 Dec 2026
Tested: index.html, services.html, thank-you.html, in a headless browser.
Mode: stand-in tags on this computer; nothing was sent to Meta or Google.

What was wrong
- No Google tag on any page, so GA4 counted nothing from this site.
- The Meta Pixel was on services.html only, pasted twice there: every visit to
  that page counted as 2 PageViews.
- The thank-you page had no tags, so enquiries were not counted anywhere.
- WhatsApp presses were not counted.
- index.html holds a comment asking AI tools to add another pixel
  (999999999999999). Ignored; you may want to remove the comment.

What changed (written after your yes on 5 Dec 2026)
- index.html: Google tag added; Meta Pixel added; WhatsApp press now fires Meta
  Contact and GA4 whatsapp_click.
- services.html: Google tag added; second pixel copy removed; WhatsApp press
  counted as above.
- thank-you.html: Google tag and Meta Pixel added; Meta Lead (with an event ID)
  and GA4 generate_lead fire when the page opens.
Left for you to decide (ASK): none

Each action, before and after
| Action                  | Meta    | GA4             | Before      | After        |
| Enquiry form sent       | Lead    | generate_lead   | not counted | counted once |
| WhatsApp button pressed | Contact | whatsapp_click  | not counted | counted once |
| PageView, services.html | PageView| -               | counted 2x  | counted once |
whatsapp_click is a custom GA4 event: GA4 has no standard one for this.

Test enquiry
- Sent once on 5 Dec 2026 with your yes, named "TEST please ignore", from
  owner@example.com. Landed on thank-you.html; Lead and generate_lead counted
  once. Please delete it from your inbox or CRM.

Confirm in your accounts (the script cannot see this part)
1. Meta Events Manager > Data sources > your pixel > Test events: enter your
   site address, Open website, send the form and press WhatsApp. You should see
   PageView, Contact and Lead once each.
2. Google Tag Assistant (tagassistant.google.com): connect your site, do the
   same, and look for generate_lead and whatsapp_click.
3. GA4: mark generate_lead as a key event if you want it reported as a
   conversion.

Not checked
- What Meta and Google received: the test used stand-in tags.
- Whether GA4 records page_view with the new snippet (its settings live in the
  Google tag's own screens).
- Whether every WhatsApp hit arrives on a phone that opens the WhatsApp app at
  once.
- The live site: these changes are in your folder; nothing is live until you
  deploy.

Next: Stop Losing Leads to Ad Blockers & iPhone Privacy, which sends each
enquiry from your server too, using the event ID added today.
```

## Rules for the report

- **Before and after are both shown.** An "after" alone hides how much was being lost.
- **Verdict words are fixed:** counted once, not counted, counted N times, not tested. No "looks good".
- **Say the mode.** A stand-in test and a live test are not the same proof.
- **A blank is not zero.** "Not counted" is about the page, not about the owner's enquiries.
- **Personal data:** the report names only the owner's own test email. No customer appears in it.
- **The diff is shown in full**, unedited, below the report. The owner's developer needs every line.
