# Cleaning rules and the import template

Read this at Step 3, when the owner asks why a row went where it did, and before changing `scripts/clean_leads.py`.
The script applies every rule below, in this order, so the same file always gives the same result.

## 1. Columns

Headers are matched by their words (`full_name`, `Mobile`, `HP`, `phone_number`, `E-mail`, `created_time`,
`message`, `campaign_name` and similar). A column that matches nothing is kept, untouched, under its own header. If
there is no email column and no phone column, the script stops: the list cannot reach anyone.

Only name, mobile and email? That is enough. The skill promises a clean, importable file, nothing more, and a bare
list gets the whole of it.

## 2. Blank rows, test entries, no way to contact

- **Blank** (every cell empty): removed and counted.
- **Test entries**, set aside with the reason: a name that is a test word or holds `test`, `testing`, `asdf` or
  `qwerty`; a message that is only a test word; an email at `test.com`, with no dot after the `@`, or whose first
  part is a test word; a phone of one digit repeated or `12345678`; an email at the owner's own domain
  (`--business-domain`), which is the owner testing their form.
- **No way to contact** (no phone and no email): set aside.

Set aside means a separate file, `set-aside.csv`, never deleted.

## 3. Phone numbers (`shared/singapore-formats.md`)

1. Drop `p:`, `tel:`, spaces, dashes and brackets. Drop a leading `65` from a 10-digit number.
2. 8 digits starting 3, 6, 8 or 9: valid. Written `+65 9123 4567`; in the HubSpot file `+6591234567`.
3. Another country's code (`+60 12-345 6789`): kept, noted "not a Singapore number". With `phonenumbers` installed it
   is validated and formatted; without it, it is noted "not checked".
4. A number shown as `6.59123E+09`: the spreadsheet has eaten the digits. Never rebuild them. Flag it and ask for
   the file again with that column saved as text.
5. Anything else: kept as written, flagged "phone looks wrong (N digits)". Never add, drop or change a digit.

## 4. Emails

Trimmed and lower-cased. No `@` or no dot after it: "email looks wrong". A domain such as `gmial.com`, `gmai.com`,
`hotmial.com`, `yahooo.com`, `outlok.com`, or ending `.con` or `.cmo`: "email may be mistyped". Never corrected.

## 5. Names

Spaces tidied, capitals tidied (`RAVI S/O KUMAR` → `Ravi s/o Kumar`), `s/o`, `d/o`, `bin`, `binte`, `bte` kept in
lower case. Never split into first and last: Singapore names come in many orders. If the file already has first
and last name columns, they are kept as they are.

## 6. Duplicates

| Match | What happens |
|---|---|
| Same email (not flagged) | Merged |
| Same valid phone | Merged |
| Same phone, names with no word in common | Not merged; both flagged "shares a phone number" (a parent and child, two colleagues) |
| Same name, different phone and email | Not merged; noted "same name as row N" |

Merging keeps the earliest date, the longest name, the first non-empty email and phone, every message (oldest first,
joined with ` | `), and notes "enquired N times (rows ...)".

## 7. Where each lead ends up

| File | What is in it |
|---|---|
| `import-<crm>.csv` | Leads with no open question. Ready to import |
| `check-first.csv` | Leads with a flag that would put a wrong contact into the CRM: a mistyped or broken email, a broken phone, a shared phone. The owner fixes them, then imports |
| `no-email.csv` (HubSpot only) | Phone-only leads, because HubSpot lists Email as required for contacts |
| `set-aside.csv` | Test entries and rows with no way to contact |
| `change-log.csv` | Every change, by the row number in the owner's spreadsheet (the header is row 1) |
| `summary.md` | Counts, what to check, notes, and the column mapping |

Rows in = blanks + set aside + merged away + import + check first + no email. The summary's counts always add up.

## 8. HubSpot import (checked 5 Dec 2026)

From HubSpot's knowledge base:

- https://knowledge.hubspot.com/import-and-export/set-up-your-import-file (last updated 12 Nov 2026): required
  property for contacts is "Email. You can also include First name and Last name"; a header row where each header
  "corresponds to a property in HubSpot"; .csv, .xlsx or .xls, one sheet, UTF-8 for non-English characters; "The
  import tool ignores blank cells"; phone numbers "as +[country code][number]"; dates in day, month, year order are
  valid (e.g. 28/10/2023).
- https://knowledge.hubspot.com/import-and-export/import-objects (last updated 7 Oct 2026): Email and Record ID are
  the unique identifiers that match a row to an existing contact; rows with neither create new records.
- https://knowledge.hubspot.com/properties/hubspots-default-contact-properties (last updated 21 Sep 2026): default
  labels `First name`, `Last name`, `Email`, `Phone number`, `Mobile phone number`, `Message`.

The script writes those labels as headers. `Enquiry date`, the source column and any column kept as it is are not
HubSpot default properties: in the import screen, map each to a custom property or choose not to import it.

**Not checked:** whether HubSpot's import screen maps these headers automatically (the guide does not say); the
import itself (no HubSpot account was used).

## 9. Any other CRM

Generic headers (`Name`, `Email`, `Phone`, `Mobile`, `Message`, `Enquiry date`, `Source`) and the summary says the
mapping is **not checked**. GoHighLevel and others: match each column in that CRM's import screen.
