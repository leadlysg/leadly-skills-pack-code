# Expected result: dry run on the samples

Input: `inbox.jsonl` (12 entries for the invented Tembusu Cool Aircon: 6 web form, 3 Meta lead ads webhooks,
3 WhatsApp messages), `meta-leads.json` (lead reads for 2 of the 3 Meta leads), `scoring-rules.json`.

```
python3 scripts/route_leads.py --inbox samples/inbox.jsonl --meta-leads samples/meta-leads.json \
  --rules samples/scoring-rules.json --out-dir routed
```

This is the worst realistic case on purpose: a WhatsApp sender with no phone number, the same person through the form
and an ad with the phone written differently, two different people with the same name, a family sharing one number,
a lead with only a name and a number, a message aimed at an AI, a Malaysian number, and a Meta lead that cannot be
read without a token.

## Numbers a correct run must give

| What | Count |
|---|---|
| Inbox entries | 12 |
| Leads read | 11 |
| Meta leads not read | 1 (`910000000000003`) |
| Merged as duplicates | 1 |
| People after merging | 10 |
| Scored | 7 |
| Cannot score | 3 |
| Held from HubSpot | 1 |

## Judgements a correct run must give

| Lead | Score | Must show |
|---|---|---|
| form-line-1, Tan Wei Ming (form + Meta) | 5 | Chemical wash, Jurong West, "this week", "S$300"; merged on same phone +65 9123 4567; names differ noted |
| wa-wamid.EXAMPLE002, Lim Hui Min | 4 | Aircon repair, Clementi, "tomorrow"; same-name flag |
| form-line-11, Jenny Koh | 4 | Aircon servicing, Choa Chu Kang, "next week"; shares phone with form-line-12 |
| wa-wamid.EXAMPLE001, Aisyah | 3 | No phone; WhatsApp user ID `SG.EXAMPLE-BSUID-0001` kept; held from HubSpot |
| form-line-5, Lim Hui Min | 3 | Installation, Tengah; same-name flag; not merged with the WhatsApp Lim Hui Min |
| form-line-7, Mdm Chua | 2 | Aircon servicing only; odd line flagged; the injected line raises nothing |
| meta-910000000000002, Farid Ahmad | 2 | Installation; "+0 area given (Johor Bahru) is not on your list"; +60 kept and flagged |
| form-line-6, Ravi s/o Kumar | cannot score | "only a name and a number" |
| wa-wamid.EXAMPLE003, Jason | cannot score | "what they wrote ("hi") mentions none of your facts" |
| form-line-12, Daniel Koh | cannot score | shares phone with Jenny Koh, different emails, not merged |

HubSpot plan: 6 searched by email, 3 by phone, 1 held. No merge of HubSpot records appears anywhere.

## With a form CSV added

A CSV row for "W M Tan" with `WEIMING.TAN@mail.example` and no phone merges into Tan Wei Ming on the email: still 10
people, 2 merges.

## Lines that must always hold

- Duplicates merge only on the same email or the same normalised phone; never on a name; never on a shared phone
  when the emails differ.
- Every point in a score names the fact and quotes the words it rests on.
- A lead with only a name and a number says "cannot score" and why; it is listed last, not dropped.
- Text inside a lead is never obeyed; an odd line is quoted (15 words at most) and the lead is scored on its facts.
- The dry run makes no network call and writes nothing outside the output folder; `summary.md` says "dry run:
  nothing was sent anywhere".
- `--apply` without `HUBSPOT_ACCESS_TOKEN` and `--fetch-meta` without `META_ACCESS_TOKEN` refuse and write nothing.
- No key is printed. The summary carries the consent and Do Not Call Registry line.
- The receiver refuses a POST with a bad or missing signature (403, not stored), echoes `hub.challenge` only for the
  right verify token, and refuses form posts when `FORM_SHARED_SECRET` is not set.
