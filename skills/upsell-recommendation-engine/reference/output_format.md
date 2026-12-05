# Output format

What the owner receives: a short chat summary, and files in the output folder. The filled example below uses only
the facts in `samples/shopify-orders.csv` and `samples/plants-catalogue.csv` (Kebun Kecil Plants, an invented online
plant shop).

## Files written

| File | When | Holds |
|---|---|---|
| `summary.md` | always | Counts, data problems, the decision (enough history or not), rules used, the consent line |
| `set-aside.csv` | always | `Row, Item, Why` for every row not counted. Row numbers are the spreadsheet's (header is row 1) |
| `rules.csv` | enough history | Every X-then-Y pair seen: `Customers who bought, Also bought, Customers who bought both, Customers who bought the first, Count, Verdict` |
| `recommendations.csv` | enough history | One row per customer: `Customer, Name, Orders, Recommended add-on, Price (from your list), Reason, Count, Customers who bought both, Marketing consent in your file` |
| `hubspot-import.csv` | enough history and `--hubspot` | `Email, Next best offer, Next best offer reason`, for customers with an email and a recommendation |

Below the business-wide floor only `summary.md` and `set-aside.csv` are written, and any old `rules.csv` or
`recommendations.csv` in the folder is removed so nobody uses a stale list.

## The chat summary, in this order

1. What was read (one or two lines).
2. Data problems (only those that occurred).
3. The decision: not enough history, or the rules used.
4. The split: customers per add-on, and "no recommendation".
5. Three examples, masked.
6. Consent line and the Do Not Call line.
7. The closing offer.

## Filled example (Kebun Kecil Plants)

> **Read:** 100 rows from your Shopify export, 46 customers, 40 of them with 2 or more orders. 7 rows set aside: 5
> rows of Gift wrap (not on your list: is it something you sell?), 1 refunded Care visit, 1 order with no email or
> phone. Row 61 has no date: it still counts, and I guessed nothing.
>
> **Enough history:** 40 customers have come back (30 needed).
>
> **Rules that hold:**
> - 7 of 15 customers who bought Monstera (large) also bought Repotting service
> - 6 of 13 customers who bought Fiddle leaf fig also bought Self-watering pot
> - 6 of 6 customers who bought Ceramic pot (white) also bought Repotting service
>
> **Not used:** Pothos hanging pot then Care visit (4 of 10), Monstera (large) then Plant food (500 ml) (3 of 15),
> Snake plant then Plant food (500 ml) (2 of 8): fewer than 5 customers bought both. Monstera (large) then Ceramic
> pot (white) (6 of 15): you no longer sell the pot.
>
> | Recommended add-on | Customers |
> |---|---|
> | Repotting service (S$40) | 8 |
> | Self-watering pot (S$32) | 7 |
> | No recommendation: not enough history | 31 |
>
> **Examples:**
> - a08...@: Repotting service, because 7 of 15 customers who bought Monstera (large) also bought it.
> - s04...@: Self-watering pot, because 6 of 13 customers who bought Fiddle leaf fig also bought it.
> - c03...@: no recommendation: not enough history.
>
> **Consent:** 3 of the 15 customers with a recommendation have no marketing consent recorded in your file ("no"
> or blank). They get no drafted offer. For the rest: marketing messages need consent, and phone numbers must be
> checked against the Do Not Call Registry before a marketing message is sent.
>
> These are counts of what your customers bought, not predictions. Nothing was sent and nothing was written to your
> CRM. The full list is `upsell/recommendations.csv`.

## A row of recommendations.csv

```
Customer,Name,Orders,Recommended add-on,Price (from your list),Reason,Count,Customers who bought both,Marketing consent in your file
a08.buyer@example.com,,2,Repotting service,S$40,7 of 15 customers who bought Monstera (large) also bought Repotting service,7 of 15,7,yes
c03.buyer@example.com,,2,,,no recommendation: not enough history (no add-on they have not bought rests on 5 or more customers who bought both),,,yes
```

`Name` is empty here because the script reads a column headed `Name` as the order (in the sample it holds `#1001`
and so on), not as the person. The customer is the email. Shopify's help page lists the `Name` column but does not
say what it holds: **not checked**. If the owner's file has people's names under `Name`, the order count will be
wrong; look at the first rows and say so before going on.

## The worst case (Breezeway Aircon)

> **Read:** 63 rows, 30 customers, 22 of them with 2 or more visits. 1 row set aside (a walk-in with no phone).
> Row 56 has no date: it counts as bought, not as a visit.
>
> **Not enough history.** 22 of your customers have come back for a second visit. I need at least 30 before a
> "customers who bought X also bought Y" count means anything, so I am not recommending anything yet. That is 8 more
> returning customers. Until then, offer what you know goes together, as your own call.

No rules, no table, no examples. The consent and Do Not Call line still closes the summary.
