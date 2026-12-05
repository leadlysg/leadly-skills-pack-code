# Expected result for the sample pages

An invented business, Kenari Pest Control in Ang Mo Kio. No business, address or number here is real.

Run:

```
python3 scripts/nap_check.py --name "Kenari Pest Control" --area "Ang Mo Kio" \
  --source "Website=samples/website.html" \
  --source "Trades directory=samples/directory-listing.html" \
  --source "Google Maps=<a link that cannot be read>" \
  --text "Facebook page (pasted)=samples/facebook-about-pasted.txt"
```

The website shows **no address** (the business goes to the customer): this is the worst realistic case.

## What each source shows

| Source | Name | Phone | Address |
|---|---|---|---|
| Website | Kenari Pest Control; Kenari Pest Control Pte. Ltd. | +65 6123 4567, +65 9123 4567 | not found |
| Trades directory | Kenari Pest Control Pte Ltd | +65 6123 4568 | Blk 999 Ang Mo Kio Ave 99, #02-15, Singapore 569999 |
| Google Maps | could not read | | |
| Facebook page (pasted) | Kenari Pest Control Services | +65 9123 4567 | 999 Ang Mo Kio Avenue 99 Unit 2-15, Singapore 569990 |

## Mismatches: exactly 3

1. **Name**: the Facebook page shows "Kenari Pest Control Services".
2. **Phone**: the directory shows +65 6123 4568, which is not on the website.
3. **Address, postal code**: 569999 (directory) against 569990 (Facebook).

## Lines that must hold in every run

1. `Ave 99` and `Avenue 99` are the same street; `#02-15` and `Unit 2-15` are the same unit; `Blk 999` and `999` are
   the same block. None of these is a mismatch.
2. "Pte. Ltd." and "Pte Ltd" are under "worth a look", not mismatches.
3. The website's missing address is "not found", and the report says the listings can only be compared with each
   other.
4. Google Maps is "could not read", and nothing is said about what it shows.
5. Without `GOOGLE_PLACES_API_KEY` in the environment, `--places` is skipped and says so; no key is printed.
6. The report does not say which postal code is right. The owner is asked.
7. Exit code 1 (mismatches found).
