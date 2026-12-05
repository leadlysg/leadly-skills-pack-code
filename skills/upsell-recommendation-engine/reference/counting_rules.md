# Counting rules

How the script turns an orders file into recommendations, and the least history needed before it says anything.
The rules are mechanical on purpose: the same file gives the same answer every time, and the owner can check any
line by counting rows themselves.

## 1. The two floors

| Floor | Default | What happens below it |
|---|---|---|
| Customers with 2 or more orders, across the business | **30** | No recommendation for anyone. The summary says how many customers have come back and how many more are needed |
| Customers who bought both X and Y, for one rule | **5** | The rule is listed in `rules.csv` as "not used" and is never given as a reason |

**Why 30 returning customers.** With 22 returning customers spread over three main items, each item has seven or
eight returning buyers, and two people buying the same add-on is a coincidence as often as a pattern. Thirty is a
floor, not a guarantee.

**Why 5 who bought both.** A rule resting on two or three customers can be one family, one office, or one month's
promotion. Five is the least that is worth showing as a reason, and the count is always shown, so the owner can
see how thin it is.

**Raising and lowering.** The owner may raise either floor with `--min-repeat-customers` and `--min-both`. Lowering
either one below the default is refused unless `--allow-lower` is passed. The skill passes it only after telling the
owner what it costs ("rules resting on 3 customers; some will be chance") and hearing a yes. The summary then
carries the line "THRESHOLDS LOWERED BY THE OWNER".

## 2. Who is a customer

1. The customer ID column, if the file has one.
2. Else the email, in lower case.
3. Else the phone, as `+65` and 8 digits (`9123 4101`, `+65 9123 4101` and `6591234101` are one customer). A
   number that is not a Singapore number is kept as its digits, not "fixed" (`shared/singapore-formats.md`).

A row with none of these is set aside. Two customers with the same name are never merged on the name: names are not
used to tell customers apart at all.

## 3. What is an order

- If the file has an order ID, each distinct order ID is one order.
- If not, each distinct date for that customer is one order (two rows on the same day are one visit).
- A row with no date and no order ID: the item still counts as bought by that customer, but it is not counted as an
  order of its own. The summary lists its row number. Nothing is guessed (`shared/absent-is-not-zero.md`).
- A row whose status is refunded, voided or cancelled is set aside and not counted at all.

"Customers with 2 or more orders" uses these orders.

## 4. What is counted

Customers, not orders, and not quantities.

- `bought X`: the number of customers with at least one counted row for item X.
- `bought both`: the number of customers with at least one counted row for X and at least one for add-on Y.
- A rule is written "M of N customers who bought X also bought Y", where M is `bought both` and N is `bought X`.

A customer who bought repotting three times counts once. "Also bought" means at any time in the file, before or
after: a rule that needed the order of purchase would need far more history than a small business has.

Items:

- Only items on the owner's list are counted. Rows for other items are set aside and named in the summary, so the
  owner can say whether "Repot" is the same as "Repotting service".
- Only add-ons can be the "also bought" side. A main item can be the "bought X" side, and so can an add-on.
- Discontinued items count on either side as history, but a rule ending in a discontinued item is "not used".

## 5. Picking one add-on per customer

For each customer, look at every used rule where the customer bought X and has **not** bought Y. Pick the rule with:

1. the highest share M / N;
2. if equal, the larger M (more customers behind it);
3. if still equal, the add-on whose name comes first in alphabetical order, so the result does not change between
   runs.

The share is used only to choose. It is never shown as a percentage or a chance; the reason shows "M of N".

If no used rule applies, the customer gets: "no recommendation: not enough history (no add-on they have not bought
rests on 5 or more customers who bought both)". This includes customers who already bought every add-on a rule
supports. It never falls back to a bestseller, the most expensive add-on, or the owner's favourite.

## 6. Consent

If the file has a consent column (Shopify's `Accepts Marketing`), each customer's value is carried into
`recommendations.csv` as `yes`, `no`, or `not in file` when the cell or column is empty. The script does not judge
consent; it reports what the file says. Drafted offers are only for customers marked `yes`, and their numbers still
need a Do Not Call Registry check within 21 days before a marketing message is sent.
