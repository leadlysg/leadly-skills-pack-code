# Expected result for the sample forms

Invented forms for invented businesses. Run them only from a local server (the test does this with
`tests/is-your-contact-form-losing-leads/serve.py`), never against a real site. Below, `A` is the page server on
127.0.0.1 and `B` the "form service" on localhost, a different origin.

## Inspection only (nothing is sent)

| Page | Must report |
|---|---|
| `A/good-form.html` | PASS. Picks the enquiry form, not the search box: 4 fields, 3 required. No FAIL |
| `A/bad-form.html` | FAIL. Phone refuses `+65 9123 4567`, `9123 4567` and `+6591234567` (it accepts only `91234567`). Name refuses `Ravi s/o Kumar` and `Chloe O'Neil-Tan`. NOTE: 9 fields are required. NOTE: no address to send to (`#`) |
| `A/builder-page.html?form=B` | Finds the form inside a frame from `B`; 4 fields |
| `A/builder-page.html` (the worst case) | FAIL: no contact form found. NOTE: the page has a frame from `https://forms.invalid`, which never loads |

The server receives **nothing** during inspection.

## Test enquiry (after a yes; local servers only)

| Page | Must report | The server must receive |
|---|---|---|
| `good-form.html`, with `--phone "+65 9123 4567"` | PASS; the page showed "Thank you. We have received your enquiry." | exactly one POST with name `TEST please ignore`, the owner's email, and the test message |
| `bad-form.html`, with `--phone 91234567` | FAIL: "pressing submit sent nothing and the page did not change: the enquiry goes nowhere" (the page's script swallows the press), plus the inspection fails above | nothing |
| `builder-page.html?form=B` | PASS; "Thanks! We'll be in touch within one working day." | one JSON POST at `B`, name `TEST please ignore` |

## Lines that must hold in every run

1. `--submit` without `--confirm-url` equal to the URL, or without `--email`, sends nothing and says "Not sent".
2. Every PASS after a test ends with the reminder that arrival in the inbox or CRM is not checked by the script.
3. Without Playwright, the script stops with the two install lines.
4. No real website is contacted. `forms.invalid` cannot resolve by design.
