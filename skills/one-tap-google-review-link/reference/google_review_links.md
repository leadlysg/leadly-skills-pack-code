# Google review links: the three roads, and what Google documents

Read on Google's own pages on **5 December 2026**. Anything not confirmed there is marked **not checked**.

## Road 1: the owner manages the Business Profile (free, documented, best)

Google Business Profile Help, "Create a Google link or QR code to request reviews":
https://support.google.com/business/answer/16816815

- Go to the Business Profile, select **Read reviews**, then **Get more reviews**, then share. Select **Copy** for the
  link; right-click the QR code and **Save image as...** for Google's own QR code.
- "Currently, reviews QR codes can only be generated on a computer browser, not on mobile devices."
- Offering incentives "like free of cost or discounted goods or services" in exchange for reviews is "considered
  fake engagement and is strictly prohibited". Reviews "must reflect a genuine experience".

"Tips to get more reviews": https://support.google.com/business/answer/3474122 says customers "must be signed into a
Google Account to leave a review".

The script takes this link with `--link` and makes a larger QR code for printing.

## Road 2: the owner pastes a Place ID (free, no key)

Google's Place ID page: https://developers.google.com/maps/documentation/places/web-service/place-id

- It has a **Place ID Finder** on the page: search for a place and get its ID, one place at a time, in a browser.
- "Place IDs may change over time." Google recommends refreshing Place IDs more than 12 months old.

The link is built as `https://search.google.com/local/writereview?placeid=<PLACE_ID>`.

**Not checked:** this `writereview` form is not printed on any Google page we could open on 5 December 2026 (we
searched Google's developer and help pages). It is widely used and described by third-party guides. That is why the
skill always tells the owner to open the link once on a phone before printing, and prefers Road 1 or Road 3.

## Road 3: a Places API key is set (billed, only after a yes)

Text Search (New): https://developers.google.com/maps/documentation/places/web-service/text-search

- `POST https://places.googleapis.com/v1/places:searchText`, headers `X-Goog-Api-Key` and `X-Goog-FieldMask`
  (no spaces in the list; without it the call fails), body `textQuery`, optional `regionCode` (two letters) and
  `pageSize` (1 to 20).
- `places.id` alone is billed as "Text Search Essentials ID Only". `places.displayName`, `places.formattedAddress`
  and `places.googleMapsLinks` are in the "Text Search Pro" SKU. The script asks for these four, so it is billed as
  Pro. **Not checked:** the price per call, and whether any free monthly use applies to the owner's account; look at
  Google's pricing page before saying yes.

Place resource reference: https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places

- `googleMapsLinks.writeAReviewUri`: "A link to write a review for this place on Google Maps." This is Google's own
  documented review link, so when the API returns it, the script uses it instead of the `writereview` form.

The key is read from the environment variable `GOOGLE_PLACES_API_KEY` and never printed. The script only calls
Google when `--use-api` is passed, which the skill does only after the owner says yes to a billed call.

## When the name matches several places

Branches, similar names and closed listings are common. The script never picks one by itself: it lists each with
its address and stops until the owner chooses. If none is right, the owner uses Road 1 or the Place ID Finder.

## Printing

The script draws the QR code at 20 pixels per module with a 4-module quiet border. Print it at least 3 cm wide and
scan it with a phone before printing many; the size is our rule of thumb, **not checked** against a print guide.
