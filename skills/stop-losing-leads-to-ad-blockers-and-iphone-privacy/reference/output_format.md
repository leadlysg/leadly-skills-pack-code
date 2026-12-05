# Output format: the dry-run report

The owner sees one short report after the dry run, and again after each test. It always has these six parts, in
this order. Emails and phones are shortened in chat (`shared/personal-data.md`); full hashes appear only in the
payloads.

1. **One line on the result**: how many enquiries, how many would go to Meta, to Google, and how many are held back.
2. **What can be set up**: code access, where the Worker runs, whether the form asks for consent, whether the
   pixel already fires `Lead` somewhere else.
3. **Per enquiry**: row, shortened email and phone, Meta, Google, the reason or note.
4. **What leaves and to whom**: the two lists from `hashing_and_payload_rules.md` section 6, in plain words.
5. **The payloads**: one Meta event and one Google event in full, hashed; the rest summarised.
6. **Not checked, and the next yes**: what this run could not prove, and the one thing the owner is asked to approve.

## Filled example

Input: the ten enquiries in `samples/enquiries.json` (invented business, Breezy Home Aircon), run with
`--now 2026-12-05T10:00:00+08:00`. The owner said the site is a repository they can change, they want a Cloudflare
Worker, and the form has a tick box named `ads_consent`.

---

**10 enquiries: 5 would go to Meta, 5 to Google, 4 held back from both. Nothing was sent.**

**Set-up.** The form posts to the site's own script; the Meta Pixel loads and fires `Lead` on the thank-you page
without an event ID; the form has a consent tick box. The `Lead` on the thank-you page would count every enquiry twice
on Meta once server sending starts, so the page change moves it to the submit with the shared event ID.

**Per enquiry**

| Row | Who | Meta | Google | Reason or note |
|---|---|---|---|---|
| 1 | me...@gmail.com, ....4567 | sent | sent | Gmail: the two platforms' hashes differ, as their rules say |
| 2 | ra...@example.com.sg, ....5678 | sent | sent | personalised ads: no, passed to Google |
| 3 | si...@example.com, ....5432 | held back | held back | did not agree to ad use |
| 4 | da...@example.com, ....2345 | held back | held back | no consent recorded: a blank is not a yes |
| 5 | (no email), ....4567 | sent | sent | message box held an instruction; treated as data, never sent |
| 6 | hu...@example.com, ....6789 | held back | held back | no event ID: sent before the page change |
| 7 | ja...@@mail, ....4567 | sent, weak | held back | email and phone unusable; Meta gets browser details only |
| 8 | am...@example.com.my, ....6789 | sent | sent | +60: not a Singapore number, kept as written |
| 9 | gr...@gmail.com, ....2222 | held back | sent | ten days old: too old for Meta |
| 10 | me...@gmail.com, ....4567 | held back | held back | same event ID as row 1: the form was sent twice, counted once |

**What leaves and to whom.** To Meta: the hashed email and phone, the customer's IP address and browser name, Meta's
two browser cookies, the page link, the time and the event ID. To Google: the hashed email and phone, the Google
click ID when there is one, the time, the event ID and the customer's two consent answers. Names, messages and
anything else on the form stay with you.

**Meta, row 1**

```json
{"event_name": "Lead", "event_time": 1796433120, "action_source": "website",
 "event_source_url": "https://breezyhome-aircon.example/contact", "event_id": "lead-7f3c9a20-0001",
 "user_data": {"em": ["4f5c5b352eb2d971fce2adf605cbb5296d08fe84fa1602fae2bde0783997dd19"],
               "ph": ["fd38d3edfeb70b7fb09e74e269d27f6fb24d5c75799b7e3d85604a5965a6623f"],
               "client_ip_address": "203.0.113.10", "client_user_agent": "Mozilla/5.0 (iPhone; ...)",
               "fbc": "fb.1.1764896400000.IwAR0sampleclickid", "fbp": "fb.1.1764896400000.1122334455"}}
```

**Google, row 1**

```json
{"transactionId": "lead-7f3c9a20-0001", "eventTimestamp": "2026-12-05T09:12:00+08:00", "eventSource": "WEB",
 "consent": {"adUserData": "CONSENT_GRANTED", "adPersonalization": "CONSENT_GRANTED"},
 "adIdentifiers": {"gclid": "Cj0KCQsampleGCLID001"},
 "userData": {"userIdentifiers": [
   {"emailAddress": "ea532dde91c66e8e71b79cb15c68b654c60d7c7c0cc8c48551ff9e1514980651"},
   {"phoneNumber": "2b16c9631bfdd87c9c498b6346d95cb3546f48e0e713c84182d1f1a6d75b143b"}]}}
```

Problems found in the payloads: none.

**Not checked.** Nothing was sent, so neither platform has accepted these payloads yet; matching rates are unknown;
the Events Manager and Google Ads screens named in the playbook are written from documentation.

**Your yes, next:** "May I apply the page change shown in the diff (event ID on submit, `Lead` moved from the
thank-you page)? Nothing is published by this step."

---

## Rules for the report

- Numbers in the first line must add up with the table.
- Every held-back row gives its reason in words the owner understands.
- Never show a full email, phone, key or token in chat.
- One yes per message. Never bundle "apply" and "turn on sending".
