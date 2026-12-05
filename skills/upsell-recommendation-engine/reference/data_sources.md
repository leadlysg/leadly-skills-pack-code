# Data sources

Where the two input files come from, what the script looks for in them, and the sources for every fact this skill
states about a tool or a rule. Each is marked **checked** (read on the maker's or regulator's own page, with the
date) or **not checked**. Nothing here has been run on a live account.

## 1. The orders export (the main road)

One row per item bought. The script finds columns by name, so the owner does not need to rename anything if the
headers are close to these:

| What | Headers the script recognises (any one) |
|---|---|
| Customer | `Customer ID`, `Client ID`, `Member ID`; else `Email`; else `Phone`, `Mobile`, `HP`, `WhatsApp`, `Billing Phone` |
| Order | `Order ID`, `Order`, `Order number`, `Invoice`, `Receipt`, `Booking ID`, Shopify's `Name` |
| Date | `Date`, `Created at`, `Order date`, `Visit date`, `Booking date`, `Paid at`, `Purchase date` |
| Item | `Item`, `Lineitem name`, `Service`, `Product`, `Item name`, `Description` |
| Amount | `Amount`, `Amount (S$)`, `Price`, `Lineitem price`, `Total`, `Net sales` |
| Consent | `Accepts Marketing`, `Marketing consent`, `Marketing opt-in`, `Consent` |
| Status | `Financial Status`, `Payment status`, `Status` |

How the customer and the order are worked out is in `counting_rules.md`. The amount is read but not used; the
price beside a recommendation comes from the owner's list.

### Shopify: **checked** (help page read 5 Dec 2026)

Source: https://help.shopify.com/en/manual/fulfillment/managing-orders/exporting-orders

- From the **Orders** page, click **Export**. In **Export orders**, choose the orders (for example **Orders by
  date** with a start and end date), pick the file format under **Export as**, and click **Export orders**.
- Up to 50 orders download straight away; larger exports and exports by date are emailed to the owner.
- The order export includes, among others: `Name`, `Email`, `Phone`, `Financial Status`, `Accepts Marketing`,
  `Created at`, `Lineitem quantity`, `Lineitem name`, `Lineitem price`.
- Shopify's page says orders with several items show the extra items on separate lines "with many fields left
  blank". The script carries the email, date, consent and status down from the order's first line, matched on the
  `Name` column, which it reads as the order number. Without that, the extra items would be set aside as "no
  customer". The help page lists `Name` but does not say it holds the order number: **not checked**. Look at the
  first rows of the owner's file; if `Name` holds people's names, rename that column before running.

The page does not say what `Accepts Marketing` records; treat it as the shop's record, not proof of consent.

### Square: **not checked**

Square's help page on Dashboard reports (https://squareup.com/help/us/en/article/5072-summaries-and-reports-from-the-online-square-dashboard,
read 5 Dec 2026) confirms only that transactions can be downloaded as a CSV and that an item sales report exists,
not the clicks or whether a customer column is included.

### Stripe: **not checked**

Stripe's documentation was not opened for this version, so nothing is said here about its export clicks or
columns. Whatever the owner exports, the test is the same: if the file has no item column, the skill cannot count
add-ons and says so; if it has no customer column, it cannot count customers and says so.

### Booking systems and POS

Any export with a customer, a date and an item works. Several services in one cell ("Chemical wash + Gas top-up")
must be split first.

## 2. The owner's list of what they sell

A CSV with `Item, Kind, Status, Price (S$)`:

- `Kind`: `main` or `add-on`. Only add-ons are recommended. A main item can be the "bought X" side of a rule.
- `Status`: `current` or `discontinued`. Discontinued items still count as history; they are never recommended.
- `Price (S$)`: shown beside a recommendation. Say "with GST" only if the owner's list says so.

Names match ignoring capitals and extra spaces; "Repot" and "Repotting service" do not.

## 3. HubSpot import: partly checked

- Source: https://developers.hubspot.com/docs/api-reference/crm-contacts-v3/guide (read 5 Dec 2026). **Checked:**
  HubSpot calls `email` the "primary unique identifier to avoid duplicate contacts".
- **Not checked:** the import screens, creating the custom properties `Next best offer` and `Next best offer reason`,
  and how an import matches existing contacts. Writing through the API is not built in this version.
- Shopify, Square and Stripe APIs: not built and **not checked**.

## 4. Marketing messages in Singapore: **checked** (read 5 Dec 2026)

Source: PDPC, *Advisory Guidelines on the Do Not Call Provisions* (issued 26 December 2013, revised 1 February
2021), https://www.pdpc.gov.sg/-/media/files/pdpc/pdf-files/advisory-guidelines/advisory-guidelines-on-the-dnc-provisions-1-feb-2021.pdf

- Before sending a specified message to a Singapore telephone number, the sender must check the DNC Register,
  unless they hold the person's clear and unambiguous consent in evidential form (section 43 of the PDPA).
- The prescribed duration for that check is 21 days.
- The provisions apply to voice calls, SMS, "or any data applications (such as 'Whatsapp', 'iMessage' or 'Viber')
  which use a Singapore telephone number".
- The sender must include information identifying the sender and how to contact them (section 44).

The PDPC's guide for organisations (last updated 22 Apr 2026) points to these guidelines. Whether an offer counts
as a specified message is the owner's call, not the skill's.

## 5. WhatsApp templates: **checked** (read 5 Dec 2026)

Source: https://developers.facebook.com/docs/whatsapp/business-management-api/message-templates. Templates are
categorised as authentication, marketing or utility; they must be `APPROVED` before use; template messages are the
only kind that can be sent outside a customer service window.
