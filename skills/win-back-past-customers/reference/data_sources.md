# Data sources

Where the input comes from, what the script needs from it, and the sources behind every rule the skill states.

## What the script needs

| Need | Why | Column names it recognises (any one) |
|---|---|---|
| Customer id | joins the customer list to the orders | Customer ID, Client ID, Member ID, ID |
| Name | the greeting | Name, Full name, Customer name |
| Name to greet by (optional) | "Hi Ravi", not "Hi Ravi s/o Kumar" | Greet as, Preferred name, Nickname |
| Mobile | WhatsApp drafts | Mobile, Phone, WhatsApp, Contact number, HP |
| Email | email drafts | Email, Email address |
| Last purchase date | who has lapsed | Last purchase, Last order, Last visit, Last booking |
| Visits (optional) | regular or one-time | Orders, Visits, Bookings, Order count |
| Spend (optional) | who to ask first | Total spent, Spend, Lifetime value |
| Consent, per channel | who may get a draft | Consent email, Consent WhatsApp, Accepts email marketing |
| When and how consent was given | the owner's record | Consent recorded on, Consent source |
| DNC checked on (optional) | whether the 21-day check is still current | DNC checked on |

**The orders export** (one row per order: customer id, date, item, amount) replaces the date, visits, spend and last
item columns, and gives the gaps that set the lapsed rule. Undated rows are counted and left out, never guessed.
Dates are read day first (`shared/singapore-formats.md`).

If headers differ, rename them in a copy of the file. Never change the owner's original.

## Export steps per system: not checked

Not run on a live Square, Shopify or Mindbody account, and not checked against their help pages:

- **Square**: a customer directory export and a sales or transactions export exist in the dashboard; whether the
  customer export carries a last-visit date and a marketing consent field is **not checked**.
- **Shopify**: customers can be exported as a CSV from the Customers page, and orders from the Orders page; whether
  the customer export shows email and SMS marketing consent per customer is **not checked**.
- **Mindbody**: client and sales reports can be exported; the column names are **not checked**.
- **APIs** (Square, Shopify, Mindbody): not called and not built. Each would need its maker's documentation read
  and a key set by name in the environment.

If the system has no consent field, the owner types the record (a paper form, a booking-page tick box) into a
column. The skill does not decide whether a record is good enough.

## The Singapore rules, from the PDPC

Source: Personal Data Protection Commission, *Advisory Guidelines on the Do Not Call Provisions*, issued 26 December
2013, revised 1 February 2021,
https://www.pdpc.gov.sg/-/media/files/pdpc/pdf-files/advisory-guidelines/advisory-guidelines-on-the-dnc-provisions-1-feb-2021.pdf
(read 5 Dec 2026). What this skill takes from it, and nothing more:

- Before sending a specified message (a marketing message) to a Singapore telephone number, the sender must check
  the DNC Register to confirm the number is not listed, unless they hold the person's clear and unambiguous consent
  in evidential form (written or other form accessible for later reference). Section 43 of the PDPA, Part III.
- The check must have been made within 21 days before sending (the "prescribed duration").
- A Singapore telephone number is eight digits beginning with 3, 6, 8 or 9.
- The provisions apply to all means of sending to a Singapore number, naming "Whatsapp", "iMessage" and "Viber".
- A specified message to a Singapore number must identify the sender and how to contact them (section 44).
- Three registers exist: No Voice Call, No Text Message, No Fax Message.
- A message to a Singapore number whose purpose, or one of whose purposes, is to obtain consent for marketing
  messages "would be considered a specified message" (Part II).

The guidelines also describe exclusions (for example, an ongoing relationship). **This skill does not judge
whether any applies.** It asks for the check on every Singapore number without a check in the last 21 days.

The PDPC's current guide page, *Organisation's Guide to Singapore's Do Not Call (DNC) Provisions*,
https://www.pdpc.gov.sg/about/do-not-call-registry/do-not-call-registry-for-organisations/organisations-guide-to-singapores-do-not-call-dnc-provisions
(published and last updated 22 Apr 2026, read 5 Dec 2026), links to the Advisory Guidelines for detail. The page for
checking numbers,
https://www.pdpc.gov.sg/organisations/e-services/check-numbers-against-do-not-calldnc-registry (read 5 Dec 2026),
points to the DNC Registry Portal and names a "21-day DNC check validity". Fees are mentioned there without amounts:
fees are **not checked**.

Email: the DNC Registry covers telephone numbers. Rules for marketing email were not read: **not checked**. Email
drafts still need recorded consent.

## WhatsApp, from Meta's documentation

- Opt-in: "Businesses must clearly state that a person is opting in to receive communication from the business",
  must state the business's name, and "must comply with applicable law". Opt-in "can be general and not specifically
  for WhatsApp." https://developers.facebook.com/docs/whatsapp/overview/getting-opt-in (read 5 Dec 2026).
- Templates: "Each template must be categorized as authentication, marketing, or utility"; templates "must have a
  status of APPROVED before they can be sent"; positional variables are `{{1}}`, `{{2}}`; template messages are "the
  only type of message that can be sent to WhatsApp users outside of a customer service window".
  https://developers.facebook.com/docs/whatsapp/business-management-api/message-templates (read 5 Dec 2026).
- The length limit of a template body and the length of the customer service window were not shown on that page:
  **not checked**.
