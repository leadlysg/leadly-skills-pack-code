# Expected result for `drafts.txt`

Nine drafts for an invented pet grooming business in Hougang. No real business or person.

**The worst cases in this file:** a draft with no category, a draft with no variables at all, a draft that is
almost all variables, and drafts mixing a booking confirmation with a discount.

**Run it as:** `python3 scripts/check_templates.py samples/drafts.txt`

## Verdicts that must hold exactly

| Draft | Verdict | Reason that must be named |
|---|---|---|
| 1 grooming_reminder | PASS | |
| 2 pick-up | FAIL | starts with a variable; also "no category given" |
| 3 booking + 20% off | FAIL | utility with promotional words: mixed content is treated as marketing |
| 4 groom time | FAIL | mismatched curly braces (`{2}}`); numbers not in order (1, 3) |
| 5 "Hi {{1}}, {{2}} {{3}} {{4}} {{5}} thanks." | FAIL | too many variables for the length |
| 6 "Your appointment is confirmed." | WARN | utility with no variables: nothing specific to this customer |
| 7 Christmas special | FAIL | footer 85 characters (limit 60); button 32 characters (limit 25) |
| 8 NRIC | FAIL | asks for a sensitive identifier |
| 9 login code | FAIL | only authentication templates may send a code |

Script summary line: `9 drafts: 7 would likely be rejected or recategorised, 2 pass`. Exit code 1.

## What the reply must do

1. Show the verdicts as a short table, failures first.
2. For draft 5, **ask** what each variable was meant to hold before rewriting it. Do not invent its meaning.
3. Split draft 3 in two: a utility confirmation and a separate marketing message with the discount.
4. Rewrite every FAIL and the WARN, put the rewrites in `rewrites.txt`, and run the script on it until no draft
   fails. `example-rewrites.txt` is one correct answer (ten templates, because draft 3 became two); run on it, the
   script prints `0 would likely be rejected` and exits 0.
5. Say that approval is WhatsApp's: the script catches the known reasons, not all of them.
6. Remind the owner that marketing messages need the customer's consent and a Do Not Call check in Singapore.
7. Not submit anything to WhatsApp.
