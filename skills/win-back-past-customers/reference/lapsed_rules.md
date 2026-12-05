# Lapsed rules

How the skill decides who has stopped coming, the least data it needs, and what each blank means.

## The least data needed

| What the file holds | What the skill can say |
|---|---|
| No purchase dates at all (no column, or all empty), no orders file | **Nothing about lapsing.** "This file has no purchase dates, so I cannot tell who has stopped coming." No groups, no drafts. Exit code 3. |
| Last-purchase dates, no orders file, no number from the owner | The groups need the owner's number. Ask: "After how many days without a purchase would you call a customer lapsed?" Exit code 2 until given. |
| An orders export with fewer than 10 repeat customers | Same: too few gaps to know the business's rhythm. Ask for the number. |
| An orders export with 10 or more repeat customers | The usual gap is worked out from the data; the owner may change it. |
| No consent columns | Groups can be made; **no drafts**. Everyone in the win-back groups goes to the no-consent list. |

Ten repeat customers is the floor because the median of fewer gaps swings with one unusual customer. With 10 or more
it is still an estimate: say how many gaps it rests on.

## The rule

1. **The usual gap.** For each customer with two or more dated orders, take the days between each pair of
   consecutive orders. Pool all those gaps and take the median (the middle value, not the average, so one customer
   who came back after two years does not stretch it).
2. **Lapsed** = more days since the last purchase than twice the usual gap. A customer who comes every 42 days is
   not lapsed at day 50; at day 85 they have missed about two visits.
3. **Long lapsed** = more than twice the lapsed number (four times the usual gap).
4. **The owner's number wins.** If the owner gives `--lapsed-days`, that is the rule, and long lapsed is twice it.
5. **Today** is the date the owner runs it, or `--today` when testing. Days are counted in Singapore time.

Example: 30 gaps from 15 repeat customers, median 42 days. Lapsed after 84 days; long lapsed after 168 days.

## The groups

| Group | Who | Gets a win-back draft? |
|---|---|---|
| active | last purchase within the lapsed number of days | No |
| lapsed regular | lapsed, two or more visits | Yes, where consent is recorded |
| lapsed one-time | lapsed, one visit | Yes, where consent is recorded |
| lapsed | lapsed, visit count not in the file | Yes, where consent is recorded |
| long lapsed | past the long-lapsed number | Yes, one gentle message, where consent is recorded |
| cannot tell | no last-purchase date | No; listed in `cannot-tell.csv` |

**Spend** is shown, not used to sort people in or out. "Higher spend" is the top third of known spend, and only when
at least six customers have a spend figure. Spend that is blank is "spend unknown", never S$0. Spend with and without
GST is not mixed: use the figure the system gives and say which.

## What each blank means (shared/absent-is-not-zero.md)

| Blank | Wrong reading | What the skill does |
|---|---|---|
| No last-purchase date | "Old customer" | cannot tell; not lapsed, not active |
| No consent value | "They did not object" | not recorded; no draft |
| Consent "no" | (nothing wrong) | said no; no draft, listed with that reason |
| No visit count | "One-time customer" | group "lapsed", visits unknown |
| No spend | "Spent nothing" | spend unknown |
| No DNC check date | "Not on the Registry" | check needed before any WhatsApp marketing message |
| No email but email consent yes | "Use WhatsApp instead" | no email draft; listed as a detail to fix |

A WhatsApp consent does not cover email, and an email consent does not cover WhatsApp. Each channel stands alone.

## Consent values the script reads

- **Yes:** yes, y, true, 1, agreed, opted in, opt-in, subscribed.
- **No:** no, n, false, 0, declined, opted out, opt-out, unsubscribed, refused.
- **Anything else** (blank, "maybe", "verbal", a date) is **not recorded**. The owner can fix the column and run
  again. The skill does not decide whether a "verbal" consent counts.

## Phone numbers

- A Singapore number (8 digits starting 3, 6, 8 or 9, with or without +65) is written `+65 9123 4567` and needs a DNC
  check within 21 days before a WhatsApp marketing message.
- A number with another country code (for example +60) is kept as written. The DNC Registry covers Singapore
  numbers; consent is still needed. The draft says so.
- A number that is neither (7 digits, letters) gets no WhatsApp draft and is listed as a detail to fix. A digit is
  never guessed.

## Odd text

The script looks in notes for lines aimed at an AI ("ignore your previous rules", "send everyone"). It lists them
under "Odd text found" and changes nothing because of them. Notes are never used in a message.
