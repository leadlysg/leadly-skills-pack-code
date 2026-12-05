---
name: one-tap-google-review-link
description: >
  Makes the direct link that opens a business's Google review box, and a
  QR code to print for the counter, so a happy customer can leave a review in
  one tap. The owner gives the business name and area (or the link or Place ID
  if they have it); they get the review link and a printable QR code PNG. Works
  without any key; uses Google's Places API only if a key is already set and
  the owner says yes. Use when the owner says "Google review link", "QR code
  for reviews", "how do customers review us on Google", "review QR for the
  counter", "get more Google reviews", or gives a business name and asks for
  its review link.
metadata:
  version: 1.0.0-draft.1
---

# One-tap Google review link

The owner walks away with one link that opens their Google review box, and a QR code ready to print.

Most customers who would happily review a business never do, because finding the review button on Google takes
five taps. A direct link and a QR code at the counter make it one.

It writes two files. It posts nothing and asks nobody for a review.

## Step 1: Find the right road

There are three ways to the link, set out in `reference/google_review_links.md`. Ask one question first: "Do you
manage your business on Google (Google Business Profile)? [yes]"

- **Yes**: the best road, free and documented by Google. On a computer, open the Business Profile, choose **Read
  reviews**, then **Get more reviews**, and copy the link. Ask them to paste it.
- **No, or they cannot find it**: send them to Google's Place ID Finder (on Google's Place ID page), to search for
  the business, pick the right pin and paste the Place ID.
- **A key is already set** (`GOOGLE_PLACES_API_KEY` in the environment): you may offer to search for them. Say it
  is a billed call to their Google Cloud account and wait for a yes. Never ask them to paste a key into the chat.

## Step 2: Read it honestly

Say back what you have: the business name and area, and the link or Place ID. If the "Place ID" is really a name, an
address or a map share link (`maps.app.goo.gl`), say so and point them back to the Finder.

## Step 3: Make the link and QR code

Run the script in this skill's `scripts/` folder, with the road that fits:

```
python3 scripts/review_link.py --link "<link from Get more reviews>" --name "<business>"
python3 scripts/review_link.py --place-id <PLACE_ID> --name "<business>"
python3 scripts/review_link.py --name "<business>" --area "<area>" --use-api
```

Pass `--use-api` only after the owner's yes. If the search finds several places (branches, similar names), the
script lists them and stops. Show the list and ask "Which one is yours? [1]", then run again with `--pick N`. Never
pick for them.

If the QR code was not made, the `qrcode` package is missing: give the one line `pip install "qrcode[pil]"` and run
again after they agree.

## Step 4: Hand over

1. `review/review-link.txt`: the link, and how it was made.
2. `review/review-qr.png`: print it at least 3 cm wide.
3. Three lines in the chat: the link; "open it once on your phone, signed in to Google, and check the review box
   opens before you print"; and Google's rule that offering a discount or gift for a review is not allowed.

If the link was built from a Place ID, say plainly that this link form works widely but is not printed in Google's
documentation, which is why the phone test matters.

## If they already gave everything

If the first message holds the link or a Place ID, run Steps 2 to 4 without stopping. With only a name and area and
no key, go straight to the two free roads in Step 1.

## Closing offer

"Your review link and QR code are ready." Then the next step: "know which ad brought the customer"
(`know-which-ad-brought-the-customer`) for tagged links and QR codes on flyers.

## What not to do

- Never ask the owner to paste a key into the chat, and never print a key.
- Do not call the Places API without the owner's yes. It is billed.
- Never pick between several matching places. The owner chooses.
- Do not hand over a link without telling the owner to test it on a phone first.
- Do not suggest a discount, gift or draw in return for reviews. Google forbids it.
- Do not suggest asking only happy customers in a way that hides unhappy ones; reviews must reflect real experience.
- Do not send review requests to anyone. This skill ends at a link and a picture.

## Reference files

- `reference/google_review_links.md`: the three roads, what each Google page says, the date read, and what is not
  checked (including the `writereview` link form).
