# Singapore formats: phone numbers, dates, money, names

**Shared across the pack.** Small mistakes here make a result look foreign, or break it: a date read the American way,
a phone number that will not dial.

## Phone numbers

- A Singapore number has **8 digits**. Mobile numbers start with **8** or **9**, fixed lines with **6**, and
  internet-phone numbers with **3**. The country code is **+65**.
- Write them as `+65 9123 4567`. Accept any of: `91234567`, `9123 4567`, `6591234567`, `+6591234567`, `65-9123-4567`.
- Not valid as a Singapore number: fewer or more than 8 digits after removing 65, or a first digit other than 3, 6, 8
  or 9. Do not "fix" it by guessing a digit. Flag it.
- A number with another country code (for example `+60` for Malaysia) is kept as written and flagged "not a
  Singapore number". It is not wrong; it is a different place.
- Spreadsheets drop the leading `+` and sometimes turn numbers into `6.59E+09`. If a column looks like that, say so
  and ask for the file again as text; do not rebuild the digits.

## Dates and time

- Day first: `05/12/2026` is 5 December 2026. Write dates as `5 Dec 2026`.
- If a file's dates could be read either way (`03/04/2026`), look for one that settles it (a day above 12). If none
  does, ask.
- Time is Singapore time (GMT+8) unless the file says otherwise.

## Money

- Singapore dollars, written `S$1,250` (no space, comma for thousands, cents only when they matter).
- Never mix currencies in one total. If a file holds US$ and S$, keep them apart and say so.
- If prices include GST, say "with GST". Do not add or remove GST unless the owner asks.

## Names

- Names in Singapore come in several orders: `Tan Mei Ling`, `Mei Ling Tan`, `Nurul Huda binte Ahmad`,
  `Ravi s/o Kumar`. Do not split a name into first and last unless the file already does.
- Tidy capital letters (`mei ling tan` → `Mei Ling Tan`), keep `s/o`, `d/o`, `bin`, `binte` in lower case.
- The same words in a different order may be the same person, or two different people. Flag it; never merge on a
  name alone.

## Language

- British spelling ("enquiry", "organise"). Plain English. No Singlish unless the owner writes that way.
