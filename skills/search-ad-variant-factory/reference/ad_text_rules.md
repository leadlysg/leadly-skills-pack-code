# Ad text rules

The rules every line must pass before the owner sees it. Google's limits come from Google's pages listed in
`data_sources.md`. The facts-only rule is this skill's own: Google does not check whether a price is true, but a
customer will.

## 1. Google's limits

| Part | Limit | Count per ad |
|---|---|---|
| Headline | 30 characters | 3 to 15 |
| Description | 90 characters | 2 to 4 |
| Display path 1, path 2 | 15 characters each; path 2 only with path 1 | optional |
| Pins | headlines to positions 1 to 3, descriptions to 1 or 2 | optional |

Characters are counted as Google counts them: spaces and punctuation count; a Chinese, Japanese or Korean character
counts as 2. "冷气清洗服务" is 6 characters on screen and 12 against the limit. The script uses Python's East Asian
width table (wide and full-width characters count 2); whether Google's count matches it for every character, such as
emoji, is **not checked**.

## 2. Only what the source says

Every line must rest on at least one fact in `facts.md`. The script enforces the mechanical part:

- **Numbers.** Every number in a line (a price, a percentage, a year, a count, a time) must appear in the facts.
  `S$35` fails if no fact holds 35. `9am` passes if a fact holds "9am".
- **Percentages.** A `%` fails unless a fact holds one.
- **Claim words.** best, No.1, #1, number one, top, leading, cheapest, lowest, cheap, affordable, guarantee(d),
  warranty, award(-winning), certified, licensed, accredited, specialist(s), expert(s), trusted, free, discount,
  sale, promo(tion), fastest, same day, 24/7, years, rated, reviews, official, no obligation. Each fails unless the
  same word is in the facts.
- **Brand voice bans.** Any bullet under "Never use" in the voice file.

The script cannot judge meaning. The writer must also hold to these, which the script does not check:

- No comparison with other businesses ("faster than others") unless the facts hold it with its proof.
- No urgency the facts do not give ("book before Friday", "only 3 slots left").
- No area the business does not serve. If the facts name Tampines and Bedok, "islandwide" is invented.
- No service the facts do not list. "Aircon installation" is not "aircon servicing".
- An offer needs its end date or terms in the facts before it is used.

## 3. Google's editorial policy points the script checks

From Google's editorial policy page, read 5 Dec 2026:

| Policy | Script result |
|---|---|
| Phone number in ad text | **FAIL**. Singapore numbers in any common shape (`9123 4567`, `+65 9123 4567`, `65-9123-4567`) |
| Punctuation or symbols not used for their purpose | **WARN** on a doubled mark (`!!`, `??`, `..`) |
| Capitalisation not used for its purpose | **WARN** on a word of 4 or more letters in capitals that is not written that way in the facts (a brand name like "HDB" in the facts passes) |
| Gimmicky repetition | **WARN** on two lines with the same words |

Policy review is Google's. A PASS from the script does not mean Google will approve the ad; it means the known
mechanical problems are gone.

## 4. The least the source must hold

| Facts in `facts.md` | What the skill does |
|---|---|
| 0 | Writes nothing. The script fails with "no source facts". Asks the owner for a list or three answers |
| 1 to 7 ("thin") | Says so first. Writes only what the facts carry, usually 5 to 9 headlines and 2 or 3 descriptions. Names what would add lines: a price list, an offer with terms, years in business |
| 8 or more | Writes up to 15 headlines and 4 descriptions, still only as many as are different |

A headline that says the same thing as another in new words is padding, not a variant. Google tests combinations;
two lines that mean the same thing give it nothing new to test.

## 5. What each result means

- **FAIL**: the line cannot go out. Rewrite it from the facts. The Editor file and the API step refuse to run while
  any FAIL stands.
- **WARN**: the line may be refused by Google or reads badly. Fix it, or keep it only if the owner says so after
  hearing why.
- **NOTE**: information (facts counted, thin source, file written).

Exit codes: 0 no FAIL, 1 at least one FAIL, 2 a file could not be read.

## 6. Singapore

Money as `S$1,250`. Say "with GST" only if the source does. British spelling ("enquiry", "colour"). Areas by their
names (Tampines, Jurong West), called "areas". WhatsApp can be named as the way to reach the business if the facts say
so; the number itself goes in a call or message asset in Google Ads, never in the text. Owners in healthcare,
financial advice or property are told to check their regulator's advertising rules; the skill does not say what
those rules are.
