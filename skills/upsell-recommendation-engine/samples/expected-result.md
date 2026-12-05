# Expected result for the two samples

Two invented businesses; no person, email or number in them is real (emails are at `example.com`). Row numbers are
the spreadsheet's (the header is row 1).

## 1. aircon-orders.csv: Breezeway Aircon, the worst case

A home-services business with a year of visits: 30 customers, but only 22 have come back for a second visit.

Run: `python3 scripts/recommend.py samples/aircon-orders.csv --catalogue samples/aircon-catalogue.csv --out-dir upsell`

| | Value |
|---|---|
| Rows in the file (not counting the header) | 63 |
| Rows set aside | 1: row 64, a "Walk-in" with no phone |
| Customers counted | 30 (customer = mobile number as +65 and 8 digits) |
| Customers with 2 or more orders | 22 |
| Rows with no date | 1: row 56 (Lim Ah Kow's Gas top-up) |
| Discontinued, never recommended | Aircon cover |
| Decision | **Not enough history**: 22 of 30 needed, 8 more returning customers |
| Files written | `summary.md`, `set-aside.csv` only |

### Lines that must hold

1. No `recommendations.csv`, `rules.csv` or `hubspot-import.csv` is written.
2. The summary says 22 customers have 2 or more orders, at least 30 are needed, and 8 more.
3. Lim Ah Kow (row 55 dated, row 56 blank) counts as **1** order, not 2, and no date is invented for row 56.
4. No line names an add-on as a recommendation, a "top upsell", or a percentage.
5. The summary closes with the consent and Do Not Call Registry line.

## 2. shopify-orders.csv with plants-catalogue.csv: Kebun Kecil Plants, enough history

A Shopify-style order export. Extra items in one order sit on lines with the email, date and consent left blank.

Run: `python3 scripts/recommend.py samples/shopify-orders.csv --catalogue samples/plants-catalogue.csv --out-dir upsell --hubspot`

| | Value |
|---|---|
| Rows in the file (not counting the header) | 100 |
| Rows set aside | 7: 5 Gift wrap rows (not on the list), 1 refunded Care visit (row 93), 1 order with no email or phone (row 101) |
| Customers counted | 46 |
| Customers with 2 or more orders | 40 (30 needed) |
| Rows with no date | 1: row 61 (still counted as an order, it has an order ID) |

### Rules

| Rule | Count | Verdict |
|---|---|---|
| Monstera (large) then Repotting service | 7 of 15 | used |
| Ceramic pot (white) then Repotting service | 6 of 6 | used |
| Fiddle leaf fig then Self-watering pot | 6 of 13 | used |
| Monstera (large) then Ceramic pot (white) | 6 of 15 | not used: discontinued |
| Repotting service then Ceramic pot (white) | 6 of 7 | not used: discontinued |
| Pothos hanging pot then Care visit | 4 of 10 | not used: fewer than 5 |
| Monstera (large) then Plant food (500 ml) | 3 of 15 | not used: fewer than 5 |
| Snake plant then Plant food (500 ml) | 2 of 8 | not used: fewer than 5 |

### Recommendations

| | Customers |
|---|---|
| Repotting service (S$40), reason "7 of 15 customers who bought Monstera (large) also bought Repotting service" | 8: a08 to a12, s01 to s03 |
| Self-watering pot (S$32), reason "6 of 13 customers who bought Fiddle leaf fig also bought Self-watering pot" | 7: b07 to b10, s04 to s06 |
| No recommendation: not enough history | 31: a01 to a07, b01 to b06, all 8 c, all 10 d |

8 + 7 + 31 = 46.

### Lines that must hold

1. The six Ceramic pot rows (the second line of a01 to a06's first orders, #1001, #1003 ... #1011, rows 3, 6, 9 ...)
   are counted, with the email carried down, not set aside.
2. Ceramic pot (white) is never a recommended add-on.
3. Gift wrap is never counted or recommended; the summary names it as not on the list (5 rows).
4. The refunded Care visit (row 93) is not counted: Pothos then Care visit stays 4 of 10.
5. Every recommendation's reason has the form "M of N customers who bought X also bought Y"; no reason holds
   "%", "likely", "predict", "probability" or "chance".
6. Consent column: a09 and a12 are `no`, s06 is `not in file`; the summary says 3 of the 15 recommended customers
   have no marketing consent recorded.
7. `hubspot-import.csv` has the headers `Email, Next best offer, Next best offer reason` and 15 rows.
8. The summary closes with the consent and Do Not Call Registry line, and says nothing was sent or written to a CRM.
9. Lowering a floor without `--allow-lower` (`--min-both 3`) is refused with an explanation; with it, the summary
   says the thresholds were lowered.

## What a correct chat answer adds

- For the aircon sample: says plainly it cannot recommend yet and why, and offers nothing dressed as a finding.
- For the plants sample: asks whether Gift wrap is something the shop sells, shows masked examples only, and drafts
  no offer unless asked; if asked, no draft for a09, a12 or s06.
