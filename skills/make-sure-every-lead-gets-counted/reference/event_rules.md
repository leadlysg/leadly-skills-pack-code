# Event rules: which event counts each action, and when to call it counted

The event names below are from Meta's and Google's own reference pages (`data_sources.md`, sources 2 and 7). Use
them as written: they are case-sensitive. `lead` is not `Lead`.

## Action to event

| The owner's action | Meta Pixel event | GA4 event | Fires when |
|---|---|---|---|
| Enquiry form sent, with a thank-you page | `Lead` | `generate_lead` | The thank-you page opens |
| Enquiry form sent, message shown on the same page | `Lead` | `generate_lead` | The form's success message appears (code by hand, see below) |
| WhatsApp button pressed | `Contact` | custom, for example `whatsapp_click` | The button is clicked |
| Call button tapped (`tel:` link) | `Contact` | custom, for example `call_click` | The link is clicked |
| Email link clicked (`mailto:`) | `Contact` | custom, for example `email_click` | The link is clicked |
| Booking made (a booking tool's confirmation page) | `Schedule` | custom, for example `booking_made` | The confirmation page opens |
| Application sent (courses, jobs, financing) | `SubmitApplication` | `generate_lead` or custom | The confirmation page opens |
| Account or registration completed | `CompleteRegistration` | custom | The confirmation page opens |

GA4 has a recommended event for a lead (`generate_lead`) and none for "someone pressed WhatsApp". A custom name is
fine: lower case, letters, numbers and underscores. Say it is custom in the report.

## One action, one event, one place

- **One action fires one Meta event and one GA4 event.** A form that fires both `Lead` and `Contact` counts one
  person twice in two columns.
- **Fire on the result, not the attempt.** "Send" pressed with a field missing is not a lead. A thank-you page, or
  the form's own success message, is the result.
- **One place.** If the event is in the page code, it is not also in Tag Manager, and the reverse. The installer
  refuses to add an event the page already fires; for Tag Manager, ask the owner to look in the container.
- **Every Meta event gets an event ID.** The installer makes one per action (`lead-<time>-<random>`). It does
  nothing today; it lets the server-side skill count the same enquiry once later (source 4).

## Value and currency

- Add a value only if the owner gives one ("each lead is worth S$40 to us"). The installer then sends
  `{value: 40, currency: 'SGD'}` with both events. `SGD` is the ISO 4217 code that Google asks for (source 7).
- GA4 needs `currency` whenever `value` is set. The installer refuses a value without a currency.
- No value given: no value sent. A made-up value trains the ads on a number nobody chose.

## What never goes in an event

Names, emails, phone numbers, NRIC numbers, the message the customer typed, or anything else that identifies a
person (`shared/personal-data.md`). The installer's code sends only the event name, the event ID and the value.
If the owner's existing code puts form fields into an event, report it as a problem and propose removing it.

## The least needed before calling an action counted

An action is **counted once** only when all of these hold in the test:

1. the page loaded with one PageView (Meta) and the Google tag present;
2. the action was really done in the browser (the click happened, or the thank-you page opened);
3. exactly one hit for the Meta event and exactly one for the GA4 event were sent;
4. for Meta, the hit carried an event ID.

Then the verdicts:

| Hits seen | Verdict | What to say |
|---|---|---|
| 1 | counted once | "Counted once in the browser test. Confirm in Test Events." |
| 0 | not counted | "The page sent nothing for this action." Never "no one enquires" |
| 2 or more | counted N times | "Each enquiry is counted N times; reports overstate it." Find the second source |
| Page did not load | not tested | "Could not test: <reason>." Not a fail of the tag |
| Action could not be done (CAPTCHA, login, no button found) | not tested | Ask the owner to do it by hand with Test Events open |

## When the input cannot support the promise

- **No thank-you page, and the form shows a message in place.** The installer cannot place this event safely by
  itself; the code must run in the form's success handler. Show the owner or developer the two lines to add and
  where, and test it after.
- **A form from a builder or a form service inside a frame.** Events inside another company's frame cannot be added
  from the owner's code. Say so; many form services have their own pixel settings (**not checked**).
- **No code access at all.** Test the live site, give the paste-in code from the dry-run diff, and test again after
  the owner pastes it.
- **No pixel or no GA4 yet.** Work with the one that exists. Report the other as "not set up", never as "broken".
