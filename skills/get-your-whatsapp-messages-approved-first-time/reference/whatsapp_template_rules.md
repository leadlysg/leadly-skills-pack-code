# WhatsApp template rules, with sources

Read on Meta's WhatsApp Business Platform documentation on **5 December 2026**. Anything not confirmed there is
marked **not checked**. Meta changes these rules; WhatsApp's review decides in the end.

## Pages read

- Templates overview: https://developers.facebook.com/docs/whatsapp/business-management-api/message-templates
- Template review: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review
- Template categories: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization
- Template components: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components

## Categories

Every template is **marketing**, **utility** or **authentication** (overview page).

- **Utility**: "typically triggered by a user action or request"; must be "non-promotional", and either "specific to
  or requested by the user" or "essential or critical to the user" (categories page).
- **Marketing**: the most flexible; awareness, offers, sales.
- **Authentication**: verifies identity with a code. "Only authentication templates can be used to send a one-time
  passcode for identity verification."
- **Mixed content** (utility plus marketing) is classed as marketing. A utility template found to be marketing is
  switched to marketing (since 16 April 2025, at once, with an email and webhook notice); it stays approved and
  is then a marketing template (how this changes pricing was **not checked**). Repeated misuse can restrict utility messages on the account.

## Variables

- Two kinds: numbered `{{1}}`, `{{2}}` (starting from 1), or named `{{first_name}}` (lower case and underscores)
  (overview page).
- Rejected (review page): missing or mismatched curly braces; `#`, `$` or `%` inside a variable; numbers out of
  order (example given: `{{1}}, {{2}}, {{5}}, {{4}}`); "too many variable parameters relative to the message
  length"; a message that starts or ends with a variable ("dangling parameters are not allowed").
- Every variable needs a sample value when the template is submitted (review page).

## Lengths (components page)

| Part | Limit |
|---|---|
| Header (text) | 60 characters, 1 variable, no Markdown special characters |
| Body | 1,024 characters |
| Footer | 60 characters (no variables documented) |
| Button label | 25 characters |
| Buttons | up to 10 in total; up to 2 URL buttons; up to 10 quick replies |

The review page adds that body limits can differ by format, and the number of emojis "may also be limited".
**Not checked:** the emoji limit (no number is given).

## Other reasons for rejection (review page)

- Content against WhatsApp's Commerce Policy or Business Policy, or abusive or threatening content.
- "Do not request sensitive identifiers from users."
- The same body and footer wording as an existing template (not for authentication templates).
- Review is by machine learning and can take up to 24 hours; an appeal is decided within 24 hours.

## What the script does with these, and what is ours

From Meta's pages: categories, the brace, `#$%`, order and dangling checks, the code-must-be-authentication check,
the length limits, footer without variables, one header variable.

**Our own thresholds, not Meta's** (Meta gives no number):

- "Too many variables": FAIL when there are fewer than 2 other words per variable, WARN under 4.
- Promotional words in a utility template (discount, % off, promo, sale, offer, free, voucher, book again, and so on).
- Sensitive identifiers: NRIC, FIN number, IC number, passport, card number, CVV, password, PIN number, bank account
  number. Meta's page does not list which identifiers count.
- A utility message with no variables is warned, because nothing in it is specific to the customer's own booking.
- Ending with a variable followed only by punctuation is a warning, not a fail. **Not checked** whether WhatsApp
  rejects it.

**Not checked:** how authentication templates are worded. They appear to be built from WhatsApp Manager's options
rather than free text, so the script only warns on them.

## Singapore

Marketing messages also fall under Singapore's PDPA and the Do Not Call rules for phone numbers. Check consent and
the Do Not Call Registry before sending marketing messages. Not part of WhatsApp's review; see
`shared/personal-data.md`.
