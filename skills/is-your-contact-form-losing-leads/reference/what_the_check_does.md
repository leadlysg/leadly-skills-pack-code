# What the check does, and what it cannot see

Read this when explaining a result, before the test submission, and when the owner asks about their CRM.

## Inspection (nothing is sent)

`scripts/check_form.py <url>` opens the page in headless Chromium through Playwright, waits for it to settle, and
reads every form in the page and in every embedded frame. It picks the enquiry form (it skips a search box or a
one-field newsletter box), then:

| It checks | How | Reported as |
|---|---|---|
| Fields, labels, which are required | the page's own markup | the field list |
| Phone field accepts `+65 9123 4567`, `9123 4567`, `91234567`, `+6591234567` | types each, asks the browser whether the field is valid, then clears it | FAIL for each format refused |
| Name field accepts `Ravi s/o Kumar`, `Nurul Huda binte Ahmad`, `Chloe O'Neil-Tan` | the same | FAIL for each name refused |
| Email field accepts `tan.weiming@example.com.sg` | the same | FAIL if refused |
| A submit button | buttons inside the form | FAIL if none |
| More than 5 required fields | count | NOTE |
| No address to send to (`action` empty or `#`) | the markup | NOTE: only a test shows where it goes |
| A CAPTCHA | known CAPTCHA frames and markers | NOTE: send the test by hand |
| The form is in a frame from another site | frame address | NOTE |

The validity check is the browser's own (the HTML `required`, `pattern`, `maxlength` and `type` rules). Checks that
the site's script runs only when the button is pressed cannot be seen without sending.

Install, from Playwright's own page (https://playwright.dev/python/docs/intro, read 5 Dec 2026, which shows
`pip install pytest-playwright` then `playwright install`): the plain library is enough here, so
`pip install playwright` then `python3 -m playwright install chromium`. The browser download is about 90 MB. If
only Playwright for Node is installed, the script still needs the Python package.

## The test enquiry (only after a yes)

`--submit --confirm-url <url> --email <owner's email> [--phone <owner's number>]` fills:

- name fields: `TEST please ignore`
- email: the owner's own address, so any auto-reply goes to them
- phone: the owner's own number, only if given; if the phone is required and none is given, nothing is sent
- message: `TEST please ignore. This is a test of the contact form, sent at the owner's request.`
- a required drop-down: its first choice; a required tick box: ticked (both are listed in the report)

It presses the button once, watches what the page sends and how the server answers, and then judges:

| What happened | Verdict |
|---|---|
| Fields still invalid after filling | FAIL: the browser refused to send |
| Nothing sent and the page did not change | FAIL: the enquiry goes nowhere |
| The server answered with an error | FAIL |
| Sent, but no thank-you or confirmation appeared | FAIL: a customer cannot tell it worked |
| Sent, and a confirmation appeared | PASS for the form |

`--confirm-url` must repeat the URL exactly, so a test is never sent to a page by mistake.

## Did it arrive? (the owner's step, or the optional CRM look-up)

A PASS means the page sent the enquiry and said thank you. It does not prove that anyone received it. The owner
checks their inbox and CRM for "TEST please ignore", then deletes the test entry.

For HubSpot, `scripts/crm_check_hubspot.py <owner's email>` looks the contact up, read only, with the token in
`HUBSPOT_ACCESS_TOKEN`. Built from https://developers.hubspot.com/docs/api-reference/search/guide (read
5 Dec 2026): `POST https://api.hubapi.com/crm/objects/2026-09/contacts/search` with `filterGroups` of
`{propertyName, operator: "EQ", value}` and an `authorization: Bearer` header.

**Not checked:** the HubSpot look-up against a real account; that the contact email property's internal name is
`email` (the property page lists labels, not internal names); the exact scope a private app needs. For GoHighLevel
or any other CRM there is no script: the owner looks for the test entry by hand.
