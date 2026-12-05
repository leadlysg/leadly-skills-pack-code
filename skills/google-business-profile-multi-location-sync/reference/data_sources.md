# Data sources: the source file, API access and the calls used

Facts about Google's API were read on Google's own pages on **5 Dec 2026**. Anything not seen there is marked
**not checked**. Nothing here has run on a real account.

## The source file (the main road)

One row per branch. CSV or JSON with the same keys. Save from Excel or Google Sheets as CSV (UTF-8).

| Column | What goes in it | Example |
|---|---|---|
| `store_code` | The listing's store code. The key that joins a row to a listing | `TPN01` |
| `branch_name` | A name for the owner's eyes only; not sent to Google | `Tampines` |
| `hours` | Every day of the week, separated by `;` | `Mon-Fri 9am-6pm; Sat 9am-1pm; Sun closed` |
| `special_hours` | Holiday hours, day first, separated by `;` | `25/12/2026 closed; 24/12/2026 09:00-14:00` |
| `description` | The listing's description, no links | |
| `website` | The page for this branch, starting `https://` | `https://yourbiz.example/tampines` |
| `services` | Service names separated by `;` | `General servicing; Chemical wash` |

A blank cell means "leave Google's value as it is". It never means "remove".

Hours: days as `Mon`, `Mon-Fri`, `Mon to Fri`, `Daily`, `Weekdays`; times as `9am`, `09:00` or `0900`; `closed`;
a split day with a comma (`Mon 09:00-12:00, 13:00-18:00`). Every day must be stated. Overnight hours are held.

**Store codes.** Each listing can carry a store code. The API reference describes `storeCode` as an optional
external identifier that must be unique within an account. Where the owner sees or sets it in the Business Profile
screens is **not checked**. A listing without a store code cannot be matched and is left alone.

## API access: approval comes first

From Google's prerequisites page (https://developers.google.com/my-business/content/prereqs, read 5 Dec 2026):

- Steps: a Google account, a Business Profile, a Google Cloud project, an organisation account, and a request for
  API access.
- To apply, the person must manage a verified, active Business Profile for 60 days or more and have a website for
  the business. The request goes through Google's GBP API contact form, choosing "Application for Basic API Access",
  from an email address that is an owner or manager on the listing.
- "If your quota is 0 QPM (Queries Per Minute), your project has not yet been approved." Approved projects get
  300 queries a minute.

From the basic setup page (https://developers.google.com/my-business/content/basic-setup, read 5 Dec 2026):

- Several Business Profile APIs are enabled in the Google Cloud console, including the My Business Business
  Information API, which this script uses.
- Every request carries an OAuth 2.0 token; the scope given is `https://www.googleapis.com/auth/business.manage`.
- There is no sandbox. Some calls accept `validateOnly`, which checks a request without making changes.
- Google Workspace users need Business Profile turned on for their organisation, or they get a 403.

Say this before promising a live run. How long approval takes is **not checked**.

## The key

The script reads `GBP_ACCESS_TOKEN` from the environment: an OAuth 2.0 access token with the `business.manage`
scope. The owner sets it in their own shell. The skill never asks for it in the chat; the script never prints it. How the owner gets a token (OAuth client, consent screen,
refresh) is set out on the basic setup page; the exact clicks are **not checked**. Access tokens expire; when Google
answers 401, the owner makes a new one.

## The calls the script makes

| Call | Used for | Source (read 5 Dec 2026) |
|---|---|---|
| `GET https://mybusinessbusinessinformation.googleapis.com/v1/{parent=accounts/*}/locations` with `readMask` (required), `pageSize` (up to 100), `pageToken` | `--fetch`: save a snapshot | https://developers.google.com/my-business/reference/businessinformation/rest/v1/accounts.locations/list |
| `PATCH https://mybusinessbusinessinformation.googleapis.com/v1/{location.name=locations/*}` with `updateMask` (required, comma-separated field names) and `validateOnly` (optional) | `--apply` | https://developers.google.com/my-business/reference/businessinformation/rest/v1/locations/patch |
| `GET .../v1/locations/{id}?readMask=...` | re-read each listing just before changing it | The `get` method is listed on the locations page; its exact URL and `readMask` parameter are **not checked** |

## The fields compared

From the Location reference (https://developers.google.com/my-business/reference/businessinformation/rest/v1/locations
and .../accounts.locations, read 5 Dec 2026):

- `regularHours.periods[]`, each with `openDay`, `openTime`, `closeDay`, `closeTime`; times run 00:00 to 24:00.
  The inner shape of `openTime` (`hours`, `minutes`) is **not checked**.
- `specialHours`: overrides regular hours; "This field cannot be set without regular hours." The inner shape used
  (`specialHourPeriods`, `startDate` with year, month, day, `closed`) is **not checked**.
- `profile.description`: the description in the business's own voice. A length limit is not stated on the pages
  read (**not checked**). Writing it with the mask `profile.description` is **not checked**.
- `websiteUri`: Google recommends a link for this branch rather than a brand-wide page.
- `serviceItems[]`: each is either `structuredServiceItem` (with a Google `serviceTypeId`) or
  `freeFormServiceItem` (with `category` and `label.displayName`). "Duplicated service items will be removed
  automatically." New services are filed under the listing's primary category; that Google accepts that category
  name there is **not checked**.

Links in the description: Google's guidelines for representing a business say "No links of any type are allowed",
and the description should not focus on promotions or prices
(https://support.google.com/business/answer/3038177, read 5 Dec 2026).

## Not handled

Booking, menu and order links, and attributes (`getAttributes`, `updateAttributes`, the Place Actions API) are
outside this script: **not checked**. Names, addresses, phone numbers and categories are not changed by this
script: what Google does when they change through the API was not read, so the owner edits those by hand.
