# Hashing and payload rules

The rules the Worker and `scripts/build_payloads.py` follow. Sources are in `data_sources.md`. Both files apply
the same rules; the test checks that they give the same hashes.

## 1. The least data needed before anything is sent

An enquiry is built into a payload only when all of these hold. Otherwise it is **held back** from both platforms,
with the reason shown.

| Must have | Why | If missing |
|---|---|---|
| An event ID made by the page | Without it Meta cannot match the server copy to the pixel's copy | Held back: "no event ID from the page" |
| A recorded yes to ad use (`consent_ad_user_data` granted) | The customer's details go to ad platforms only with their yes | Held back: "no consent recorded" or "did not agree" |
| A readable time | Both platforms need when it happened | Held back |
| An event ID not already seen in this batch | A form sent twice is one enquiry | Held back: "counted once" |

Then per platform:

- **Meta** also needs the browser's user agent and the page link (both required for website events), and the
  enquiry must be no more than **7 days** old. One older event makes Meta refuse the whole request, so an old one is
  held back from Meta alone. If email and phone are both unusable, the event still goes with the browser details,
  marked **weak**: Meta will rarely match it.
- **Google** needs at least one of: a hashed email, a hashed phone or a Google click ID. The Worker does not send the
  IP address to Google.

A blank consent field is not a yes (`shared/absent-is-not-zero.md`). The script never fills it in.

## 2. Email

| Step | Meta (`em`) | Google (`emailAddress`) |
|---|---|---|
| Spaces | Trim the ends | Remove all whitespace |
| Case | Lower case | Lower case |
| Gmail | Keep as is | For `gmail.com` and `googlemail.com` only: remove every dot, and everything from the first `+`, before the `@` |
| Shape check | Must look like `name@domain.tld`, or it is not sent | Same |
| Hash | SHA-256, lower-case hex | SHA-256, hex |

So `Mei.Ling.Tan@Gmail.com` becomes `mei.ling.tan@gmail.com` for Meta and `meilingtan@gmail.com` for Google.
The two hashes differ, correctly.

## 3. Phone

Singapore rules from `shared/singapore-formats.md`, then each platform's format:

1. Strip everything that is not a digit.
2. Starts with `+65`, or is 10 digits starting `65`, or is 8 digits: the 8-digit part must start with 3, 6, 8 or 9.
   An 8-digit number gets `65` in front.
3. Starts with `+` and another country code: keep the digits as written, flag "not a Singapore number". It is not
   wrong; it is another country.
4. Anything else: refused and not sent. Never add, drop or guess a digit.

| Typed | Meta `ph` before hashing | Google `phoneNumber` before hashing |
|---|---|---|
| `+65 9123 4567` | `6591234567` | `+6591234567` |
| `8234 5678` | `6582345678` | `+6582345678` |
| `6123 4567` | `6561234567` | `+6561234567` |
| `+60 12-345 6789` | `60123456789` | `+60123456789` |
| `1234 567` | refused | refused |

## 4. The event ID, and counting once

- The page makes the ID at the moment of submit (`'lead-' + crypto.randomUUID()`), passes it to the pixel as
  `eventID` and posts it to the Worker.
- Meta: the Worker sends it as `event_id` with `event_name` `Lead`, matching the pixel's `Lead`. Meta keeps the first
  and discards a matching copy within 48 hours.
- Google: the same ID goes as `transactionId`. Google keeps the first event with that ID in one conversion action and
  treats a later one as an adjustment.
- An enquiry that reached the server before the page change has no ID. It is held back, not given a new one, because
  a new ID would not match the pixel's copy and Meta would count it twice.

## 5. Consent

| Form says | Meta | Google |
|---|---|---|
| Yes to ad use | Sent | Sent with `adUserData: CONSENT_GRANTED` |
| Yes to ad use, no to personalised ads | Sent | Sent with `adPersonalization: CONSENT_DENIED` |
| Yes to ad use, personalisation not asked | Sent | `adPersonalization: CONSENT_STATUS_UNSPECIFIED` |
| No | Held back | Held back |
| Blank | Held back | Held back |

Meta's Conversions API has no consent field in this payload; holding the event back is how a "no" is respected.

## 6. What each payload holds, and nothing else

**To Meta:** `event_name` (`Lead`), `event_time`, `action_source` (`website`), `event_source_url`, `event_id`, and in
`user_data`: hashed `em` and `ph`, unhashed `client_ip_address`, `client_user_agent`, `fbc` and `fbp`.

**To Google:** destination IDs, `encoding` `HEX`, and per event: `transactionId`, `eventTimestamp`, `eventSource`
(`WEB`), `consent`, `adIdentifiers.gclid` if there is one, and hashed `emailAddress` and `phoneNumber`.

Never sent: the name, the message, the address, the area, or anything else the form holds. The message box is
never read by the Worker.

## 7. Checks before sending

The script refuses to send if any of these fail: a required field is missing, a hash is not 64 hex characters, an
event has no identifier, the same event ID appears twice in one Meta request, or a request is over 1,000 events
(Meta) or 2000 (Google).
