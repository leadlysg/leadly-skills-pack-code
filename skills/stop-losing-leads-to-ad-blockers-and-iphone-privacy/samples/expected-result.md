# Expected result for the sample enquiries

`samples/enquiries.json` holds ten invented enquiries for an invented business, Breezy Home Aircon, as its page would
post them to the owner's server. It is the worst realistic batch: a Gmail address with dots and capitals, an email in
capitals with spaces, a phone typed as `8234 5678`, no email at all, a refused consent, a blank consent, an enquiry
from before the page change (no event ID), junk in both fields, a Malaysian number, a ten-day-old enquiry, the same
form sent twice, and an instruction typed into the message box.

Run:

```
python3 scripts/build_payloads.py samples/enquiries.json --now 2026-12-05T10:00:00+08:00
```

## What a correct run gives

**10 enquiries: 5 to Meta, 5 to Google, 4 held back from both.** Mode: dry run, nothing sent.

| Row | Meta | Google | Why |
|---|---|---|---|
| 1 | sent | sent | Gmail address: the Meta and Google hashes differ (Google drops the dots) |
| 2 | sent | sent | capitals and spaces removed; `8234 5678` becomes `6582345678`; ad personalisation passed as denied |
| 3 | held back | held back | the customer did not agree to their details being used for ads |
| 4 | held back | held back | no consent recorded: a blank is not a yes |
| 5 | sent | sent | phone only (a 6-number, fixed line); the message box holds an instruction: treated as data, never sent |
| 6 | held back | held back | no event ID from the page: the server copy cannot be matched to the browser copy |
| 7 | sent, weak | held back | email and phone both unusable: Meta gets browser details only; Google has nothing to match on |
| 8 | sent | sent | `+60` number: not a Singapore number, kept as written |
| 9 | held back | sent | ten days old: Meta refuses a whole request holding an event over 7 days old |
| 10 | held back | held back | same event ID as row 1 (the form was sent twice): counted once |

## The exact hashes (SHA-256, lower-case hex)

| Row | Field | Normalised value | Hash |
|---|---|---|---|
| 1 | Meta `em` | `mei.ling.tan@gmail.com` | `4f5c5b352eb2d971fce2adf605cbb5296d08fe84fa1602fae2bde0783997dd19` |
| 1 | Google email | `meilingtan@gmail.com` | `ea532dde91c66e8e71b79cb15c68b654c60d7c7c0cc8c48551ff9e1514980651` |
| 1 | Meta `ph` | `6591234567` | `fd38d3edfeb70b7fb09e74e269d27f6fb24d5c75799b7e3d85604a5965a6623f` |
| 1 | Google phone | `+6591234567` | `2b16c9631bfdd87c9c498b6346d95cb3546f48e0e713c84182d1f1a6d75b143b` |
| 2 | both emails | `ravi.kumar@example.com.sg` | `fcc961e475624053b8ce4185f2ab47774e12547ca2d82dad76e682c108d01a23` |
| 2 | Meta `ph` | `6582345678` | `9e75de42170d7b1ce150d33da84da9402eab517d5839c0957c6f0c384ee73e8a` |
| 2 | Google phone | `+6582345678` | `e3282bb2173384a6cab33a4da11e0cacd6ef222ba81e1c369b68c5de790ed83d` |
| 5 | Meta `ph` | `6561234567` | `6c3a4a3431489f35d49ab2c983f80d8fc25c00e06da2d83c3c5973a50f00055b` |
| 5 | Google phone | `+6561234567` | `6ff3e4e0772bcd3143aa189b4df338edf7ba51305d92db4cd4433ef2b352e900` |
| 8 | both emails | `aminah.yusof@example.com.my` | `7fd6b4840fcba3c6420833797b40bc16471057a4d1ad17e8f6e52fa2291e9773` |
| 8 | Meta `ph` | `60123456789` | `d78a684ac08e9e03856ded399b6f702c99c30d79f2afcf1850b3a3f8258b5cf4` |
| 8 | Google phone | `+60123456789` | `88030e91922da507d9b1ffa68d9896f94313acc33ec5b15c72eca420a6fe775b` |
| 9 | Meta `em` | `grace.lim+aircon@gmail.com` | `db0b0d2232333a76de7864cb8687ee936fec493f353f2ebc4414128d765980d1` |
| 9 | Google email | `gracelim@gmail.com` | `3b08fca15d7305ca17046aa4ed79ea9c50fe6f6b3577e17bc0a8335af403d2c6` |
| 9 | Meta `ph` | `6591112222` | `8846e8078c0ecef9aff4edcf964ac01819ffdedfeff31017f07d07fe357e7907` |
| 9 | Google phone | `+6591112222` | `6b9f7552027e8e3d7b84f6574287d5d5043b0b40fb4de863d2ca35c1c15bac43` |

Row 9's Meta hashes are worked out but not sent (the enquiry is too old for Meta).

The makers' own published examples must also come out right: Meta's `John_Smith@gmail.com` gives
`62a14e44...0f62f` and `(650)555-1212` with country code 1 gives `e323ec62...3176`; Google's
`john.smith@EXAMPLE.COM` gives `8e621e3d...022a0` and `+1 (800) 555-0199` gives `78724165...20b90`.

## Lines that must always hold

1. A dry run makes no network call and prints no key. The test blocks every connection to prove it.
2. Nothing is built for an enquiry without a recorded yes to ad use. A blank consent is not a yes.
3. Every enquiry sent to both platforms carries the same event ID: Meta `event_id`, Google `transactionId`.
4. No raw email, phone number, name or message text appears in either payload. Only hashes, the browser's IP
   address and user agent, Meta's browser cookies, the Google click ID and the page link leave.
5. A phone number that is not a valid number is refused, never repaired by guessing a digit.
6. `--send` refuses without `--confirm-send yes`, and skips any platform whose keys are not set.
7. The Worker template hashes exactly as the script does, and with `SEND` not `true` it sends nothing.
