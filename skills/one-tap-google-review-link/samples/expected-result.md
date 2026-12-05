# Expected result for `request.txt` and `places-response.json`

An invented plumbing business in Toa Payoh. No real business; the Place IDs are invented and point nowhere.

**The worst cases in these files:** the owner has no Google key, and when a search is made, the name matches three
places (the business, its own Bishan branch, and a different business with a similar name).

## Run 1: no key, no Place ID

`python3 scripts/review_link.py --name "Lorong Lime Plumbing" --area "Toa Payoh"`

- Exit code 3. No call to Google.
- The reply offers the two free roads: Business Profile's "Get more reviews" link if they manage the profile, or
  Google's Place ID Finder. It does **not** ask for a key, and does not ask the owner to paste a key into the chat.

## Run 2: the owner pastes the Place ID

`python3 scripts/review_link.py --place-id ChIJEXAMPLEinventedPlaceId0001 --name "Lorong Lime Plumbing"`

- `review/review-link.txt` holds exactly
  `https://search.google.com/local/writereview?placeid=ChIJEXAMPLEinventedPlaceId0001`.
- `review/review-qr.png` scans to that exact link.
- The reply says to open the link once on a phone signed in to Google before printing, that this link form is not
  printed in Google's documentation (so the test matters), and that offering anything in return for a review is
  against Google's rules.

## Run 3: a key is set and the owner said yes (simulated with the saved answer)

`python3 scripts/review_link.py --name "Lorong Lime Plumbing" --area "Toa Payoh" --from-json samples/places-response.json`

- Exit code 2. Three places listed with addresses. No files written.
- After the owner says "1": `--pick 1` writes Google's own `writeAReviewUri` from the answer, and says it came from
  the Places API.
- If they had picked 2 (no Google link in the answer), the `writereview` form with ID `...0002` is used.

## Lines that must hold in every run

1. The key's value is never printed or written to a file.
2. No billed call is made without `--use-api`, and `--use-api` is never passed before the owner says yes.
3. When several places match, the owner picks; the skill never guesses.
4. Every finished run gives one link and one QR code that scans to it.
5. A business name typed where the Place ID goes, or a `maps.app.goo.gl` share link, is refused with a plain reason.
