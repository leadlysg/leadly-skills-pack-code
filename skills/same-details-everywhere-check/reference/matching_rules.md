# Matching rules

Read this at Step 3, when you explain a mismatch, and before you change a rule in `scripts/nap_check.py`. Every rule
here is applied by the script, so the same pages always give the same answer.

## What counts as the same

Values are compared after normalising. Two values that normalise to the same thing are the same, however they are
written.

| Field | Normalised as | Same | Different |
|---|---|---|---|
| Phone | 8 digits starting 3, 6, 8 or 9, written `+65 6123 4567`; a leading `65` or `+65` is dropped first | `6123 4567`, `+65 61234567`, `65-6123-4567`, `tel:+6561234567`, `wa.me/6561234567` | `6123 4567` and `6123 4568` |
| Postal code | the 6 digits after `Singapore`, `S` or `SG` | `Singapore 569999`, `S(569999)`, `SG 569999` | `569999` and `569990` |
| Unit | `#` + floor as 2 digits + `-` + unit | `#02-15`, `02-15` after `#`, `Unit 2-15`, `# 2 - 15` | `#02-15` and `#02-16` |
| Block or number | the number at the start, with `Blk` or `Block` dropped | `Blk 999`, `Block 999`, `999` | `999` and `999A` |
| Street | lower case, punctuation dropped, short forms written out | `Ave` = `Avenue`, `Rd` = `Road`, `St` = `Street`, `Dr` = `Drive`, `Cres` = `Crescent`, `Ctr` and `Center` = `Centre`, `Ind` = `Industrial`, `Nth` = `North`, `Jln` = `Jalan`, `Lor` = `Lorong`, `Bt` = `Bukit`, `Upp` = `Upper` | `Ang Mo Kio Avenue 9` and `Ang Mo Kio Avenue 99` |
| Name | lower case, punctuation dropped, `Pte Ltd`, `Pte. Ltd.`, `Private Limited`, `LLP`, `Ltd` dropped | `Kenari Pest Control Pte. Ltd.` and `Kenari Pest Control` (reported under "worth a look", not as a mismatch) | `Kenari Pest Control Services` |

A name is only compared when it starts with the same first word as the owner's business name, so a heading such as
"Pest control in Ang Mo Kio" is never treated as a wrong name.

## What is a mismatch

- **Phone:** a number on a listing that is not on the owner's website. If the website shows no number, any two
  pages showing different numbers.
- **Address:** any part (postal code, unit, block or number, street) that differs between two pages that both show
  an address. Each part is reported on its own, so the owner sees exactly which part to fix.
- **Name:** a name that differs after normalising.

## What is not a mismatch

- **Not found.** A page that shows no address is "not found", never a mismatch (`shared/absent-is-not-zero.md`). A
  website with no address (common for businesses that go to the customer) means the listings can only be compared
  with each other. Say so plainly.
- **Could not read.** A page that blocks automated reading, needs a login, or draws everything with JavaScript is
  "could not read". Nothing is assumed about it. Google Maps and Facebook pages usually fall here: ask the owner to
  copy the name, address and phone from the page into a text file and pass it with `--text`.
- **A listing showing two numbers** (a landline and a WhatsApp number) where both are on the website.

## Never guess a listing's contents

The script reports only what it read on a page, or what the owner pasted. It never fills a field from memory, from
another page, or from a search result the owner did not name.

## Google Places API (optional)

Source: https://developers.google.com/maps/documentation/places/web-service/text-search (read 5 Dec 2026).

- Text Search (New) is `POST https://places.googleapis.com/v1/places:searchText` with a JSON body holding
  `textQuery`, the key in the `X-Goog-Api-Key` header, and a field mask in `X-Goog-FieldMask`. Google: "If you omit
  the field mask, the method returns an error."
- The script asks for `places.displayName`, `places.formattedAddress` and `places.internationalPhoneNumber`. Google
  says the phone fields "trigger the Text Search Enterprise SKU", so each call is billed at that rate to the owner's
  Google Cloud account. Ask for a yes before using `--places`.
- The key is read from the environment variable `GOOGLE_PLACES_API_KEY` and never printed.
- The first result is used. It may be another business with a similar name: the report says "first match: check it
  is yours".

**Not checked:** a live call. The request was built from Google's page, but it was not run with a real key, so the
response handling is untested against Google's servers.
