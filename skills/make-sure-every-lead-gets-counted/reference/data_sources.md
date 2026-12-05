# Data sources: the IDs, the site's code, the test tools

Everything this skill states about Meta's and Google's tags comes from the pages below, read on 5 Dec 2026. Clicks
inside the owner's accounts have **not** been checked on a real account; they are written from the maker's help
pages and marked so.

## What the owner gives

| Input | What it looks like | Where it comes from |
|---|---|---|
| Meta Pixel ID | Digits only, for example `111111111111111` (invented) | Events Manager, the pixel's details. **not checked** on a real account |
| GA4 measurement ID | `G-` then letters and numbers | GA4: Admin, Data streams, Web tab, the web stream; the ID is in the first row. Source 6. Clicks **not checked** |
| Tag Manager container ID | `GTM-` then letters and numbers | Tag Manager, the container. **not checked** |
| The site's code | A folder or repository of HTML, a theme, or templates | The owner or their developer |
| The actions to count | "Form sent", "WhatsApp pressed" | The owner |
| A value per lead (optional) | A number, in SGD | The owner; never invented |

None of these is a secret. This skill needs no access token. If the owner offers one, say it is not needed.

If the owner has no pixel or no GA4 property, the skill cannot make one. Tell them to create it in Events Manager or
in GA4 (Admin), and come back with the ID. The creation clicks are **not checked**.

## Facts used, with sources

1. **Meta Pixel base code.** A script that loads `https://connect.facebook.net/en_US/fbevents.js`, then
   `fbq('init', '<pixel ID>')` and `fbq('track', 'PageView')`, plus a `<noscript>` image to
   `https://www.facebook.com/tr?id=<pixel ID>&ev=PageView&noscript=1`. The pixel ID appears twice. Meta recommends
   placing it between `<head>` and `</head>` on every page, and keeping the PageView line.
   https://developers.facebook.com/docs/meta-pixel/get-started (read 5 Dec 2026)
2. **Meta standard events.** `Lead` ("a sign-up is finished"; optional `currency`, `value`), `Contact` ("when a
   person initiates contact with your business via telephone, SMS, email, chat, etc."), `Schedule` (books an
   appointment to visit a location), `SubmitApplication` (applies for a product, service or programme),
   `CompleteRegistration` (registration form completed). `value` is an integer or float. Standard events are sent
   with `fbq('track', ...)`; when the pixel is used with the Conversions API, Meta recommends `eventID` as the fourth
   argument. https://developers.facebook.com/docs/meta-pixel/reference (read 5 Dec 2026)
3. **Firing on a page load or a click.** The base code must be on every page where conversions are tracked; an
   event can be called when a page loads or tied to a button click. Custom event names are strings of 50 characters
   at most. https://developers.facebook.com/docs/meta-pixel/implementation/conversion-tracking (read 5 Dec 2026)
4. **Event ID syntax.** `fbq('track', 'Purchase', {value: 12, currency: '...'}, {eventID: 'EVENT_ID'})`; the
   pixel's `eventID` must match the Conversions API `event_id`.
   https://developers.facebook.com/docs/marketing-api/conversions-api/deduplicate-pixel-and-server-events (read 5 Dec 2026)
5. **Google tag snippet.** Place immediately after the opening `<head>` on every page: an async script from
   `https://www.googletagmanager.com/gtm.js?id=TAG_ID`, then `window.dataLayer = window.dataLayer || [];`,
   `function gtag(){dataLayer.push(arguments);}` and `gtag('js', new Date());`. The page says `gtag('config')` is
   deprecated and no longer in the default snippet; settings are made in the Google tag's own screens.
   https://developers.google.com/tag-platform/gtagjs/install (read 5 Dec 2026)
6. **GA4 measurement ID.** "G-" followed by numbers and letters; found under Admin, Data streams.
   https://support.google.com/analytics/answer/12270356 (read 5 Dec 2026)
7. **GA4 `generate_lead`.** "Measures when a lead has been generated (for example, through a form)." Parameters:
   `currency` (3-letter ISO 4217, required if `value` is set), `value`, `lead_source` (optional). Sent with
   `gtag('event', 'generate_lead', {...})`.
   https://developers.google.com/analytics/devguides/collection/ga4/reference/events (read 5 Dec 2026)
8. **gtag event syntax.** `gtag('event', '<event_name>', {<event_params>});`
   https://developers.google.com/tag-platform/gtagjs/reference (read 5 Dec 2026)
9. **Tag Manager container.** Paste the first block as high in `<head>` as possible; it loads
   `https://www.googletagmanager.com/gtm.js?id=` plus the container ID. The current steps have no `<noscript>` block.
   https://support.google.com/tagmanager/answer/14847097 (read 5 Dec 2026)
10. **Data layer events.** `dataLayer.push({'event': 'event_name'});` and a Custom Event trigger listens for that
    name. Never overwrite or re-assign `window.dataLayer`.
    https://developers.google.com/tag-platform/tag-manager/datalayer (read 5 Dec 2026)
11. **Tag Assistant.** tagassistant.google.com, Add domain, enter the URL, Connect. It shows tags, hits, data layer
    updates and errors as you move through the site. https://support.google.com/tagassistant/answer/10039345 (read 5 Dec 2026)
12. **Meta Test Events.** Events Manager, Data sources, select the pixel, Test events; for website events enter the
    URL and click Open website. Activity is recorded only while the Test events page is open. It also shows which
    events were deduplicated. https://www.facebook.com/business/help/2040882565969969 (read 5 Dec 2026)
13. **Key events in GA4.** Admin, Data display, Events; a toggle "Mark as key event" (shown on the page for a custom
    event being created). Marking an existing event such as `generate_lead`: **not checked**.
    https://support.google.com/analytics/answer/12844695 (read 5 Dec 2026)

## Not checked

- Every click inside Events Manager, GA4 and Tag Manager on a real account.
- Whether GA4 sends `page_view` from the new snippet with no `config` line: settings now live in the Google tag's
  screens (source 5). The tester reports `page_view` hits it sees; it does not judge them.
- The exact address and format of the hits Meta's and Google's libraries send (`facebook.com/tr`, `/g/collect`).
  The tester matches those patterns; if Meta or Google change them, a real site may show "not counted" wrongly.
- Whether a hit sent as the browser leaves for WhatsApp always arrives (see `gotchas.md`).
- How WordPress plugins and site builders insert code (see `install_playbook.md`).
