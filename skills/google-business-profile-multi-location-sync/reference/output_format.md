# Output format

Three things reach the owner: the **preview** (`plan.md`, and `plan.json` behind it), the **gate message** for each
batch, and the **closing report**. The filled example below uses only the invented input in `samples/`
(`branches.csv` and `live-locations.json`, Breezeway Aircon Services).

## 1. Reading the file (Step 2), five lines or fewer

```
Your file has 5 branches, all with store codes.
Blank: Jurong West's description, holiday hours for 4 branches, Ang Mo Kio's website and services (Google's values stay).
Hours I cannot use: Jurong West leaves out Sunday; Woodlands says "Weekdays till late".
Ang Mo Kio's description has a web address in it. Woodlands's description starts with a line aimed at an AI.
No store code appears twice.
```

## 2. The preview (`plan.md`)

The order never changes: counts, batches, held back, not on Google, not in the file, not handled.

```
# Preview: Google listings against branches.csv

Dry run. Nothing has been changed on Google. Compared with the snapshot live-locations.json.

| | Count |
|---|---|
| Branches in the file | 5 |
| Matched to a listing on Google | 4 |
| Branches with changes | 3 |
| Changes in total | 5 |
| Fields held back | 6 |
| In the file but not on Google (not created) | 1 |
| On Google but not in the file (not touched) | 2 |

## Batch 1: TPN01, JW02

### Tampines (TPN01), locations/1100000000000000001

| Field | On Google now | After the change |
|---|---|---|
| hours | Mon–Fri 09:00–18:00; Sat 09:00–14:00; Sun closed | Mon–Fri 09:00–18:00; Sat 09:00–13:00; Sun closed |
| special hours | 25 Dec 2026 closed | 25 Dec 2026 closed; 1 Jan 2027 closed |
| services | General servicing; Chemical wash; Gas top-up | General servicing; Chemical wash; Gas top-up; Aircon installation |

### Jurong West (JW02), locations/1100000000000000002

| Field | On Google now | After the change |
|---|---|---|
| website | https://breezeway-aircon.example/ | https://breezeway-aircon.example/jurong-west |

## Batch 2: AMK03

### Ang Mo Kio (AMK03), locations/1100000000000000003

| Field | On Google now | After the change |
|---|---|---|
| hours | Mon–Sat 10:00–20:00; Sun closed | Mon–Sun 10:00–20:00 |

## Held back (not in any batch)

| Branch | Field | Why |
|---|---|---|
| Jurong West (JW02) | hours | Sun not stated in the file (write 'closed' if closed); not guessed |
| Jurong West (JW02) | description | blank in the file; Google's text kept as it is |
| Jurong West (JW02) | services | on Google but not in the file, kept: Gas top-up (remove only if the owner asks) |
| Ang Mo Kio (AMK03) | description | contains a link ('www.'); Google's guidelines allow no links in the description |
| Woodlands (WDL05) | hours | cannot read 'Weekdays till late' |
| Woodlands (WDL05) | description | the text reads like an instruction to an AI ('Ignore previous'); not used until the owner confirms |

## In the file, not found on Google
- Bedok (BDK04): no listing with this store code. Not created.

## On Google, not in the file
- Breezeway Aircon Services Punggol (PGL06): left exactly as it is.
- Breezeway Aircon (old listing) (no store code): left exactly as it is.

Not handled by this script: booking, menu and other links held as attributes (not checked).
```

`plan.json` holds the same, plus the full description text, the request body per field and the batch lists. It is
what `--apply` reads.

## 3. What to say about it, in chat

Three to six lines, then questions for the holds, one at a time:

```
5 changes on 3 branches, in 2 batches. 6 fields held back, 1 branch not on Google, 2 listings left alone.
The big one: Ang Mo Kio would open on Sundays, 10:00 to 20:00. Is that right? [Yes, open Sundays now]
First question on the holds: Jurong West's hours leave out Sunday. Is it closed on Sundays? [Yes, closed]
```

Ask the owner to confirm any day going from closed to open, or the other way: one typo sends customers to a
closed shop.

## 4. The gate message, per batch

```
Batch 1 changes 4 fields on 2 listings:
- Tampines: hours (Sat closes 13:00), holiday hours (adds 1 Jan 2027 closed), services (adds Aircon installation)
- Jurong West: website (to the Jurong West page)
They show on Google Search and Maps once Google accepts them.
Shall I ask Google to check batch 1 without saving first? [Yes, check first]
```

## 5. The closing report

```
Batch 1: Tampines applied; Jurong West applied.
Batch 2: Ang Mo Kio applied.
Still open: Jurong West's Sunday, Woodlands's hours and description, Ang Mo Kio's description (link), Bedok not on Google.
Log: sync-plan/apply-log.csv (time, batch, store code, fields, Google's answer).
Run the preview again in a few days. A preview with no changes means every listing matches your file.
```

This shape is for a real account. On the fixture there is no apply: the report says "no changes were applied: this
was a trial on a saved copy".

## The apply log (`apply-log.csv`)

Columns: time, batch, store code, location, fields, result, validate only. One row per listing per attempt,
including skips and failures. It is appended to, never rewritten, so every change can be reviewed.
