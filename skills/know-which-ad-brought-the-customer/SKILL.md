---
name: know-which-ad-brought-the-customer
description: >
  Makes one tagged link and one QR code for each place the owner promotes a
  page, so Google Analytics 4 shows which ad, post or flyer brought each
  visitor. The owner gives a landing page link, a campaign name and a list of
  channels; they get a CSV of links in GA4's UTM format and a QR code PNG per
  link. Use when the owner says "UTM links", "tracking links", "how do I know
  which ad worked", "QR code for my flyer", "tag my links for GA4", "which
  channel brought the customer", or lists the places they will share a link.
metadata:
  version: 1.0.0-draft.1
---

# Know which ad brought the customer

The owner walks away with one link and one QR code per channel, each tagged the same tidy way, ready to paste or print.

When the same plain link goes on Facebook, a flyer and a WhatsApp broadcast, Google Analytics lumps the visits
together and nobody can say which one paid for itself. A tag on each link fixes that. Tags typed by hand drift
(`Facebook`, `facebook`, `FB`) and GA4 counts each spelling as a different source, so a script makes them.

It writes files. It changes nothing in GA4 or anywhere else.

## Step 1: Get the three things

The owner's message is the main road. You need:

1. the landing page link;
2. a campaign name (suggest one from the offer and month: [year-end-deep-clean]);
3. the channels, as the owner says them ("Facebook ads, flyer, newsletter").

Ask only for what is missing, one at a time, with the suggestion in brackets.

## Step 2: Read it honestly

Before running anything, say back in three lines: the page the links will open, the campaign name as it will appear
(lower case, hyphens), and the channels. Flag anything odd: no `https://`, a link that already has `utm_` tags or a
`gclid` or `fbclid` in it, the same channel twice, or a channel you cannot place.

If the link is not a web address at all (an Instagram handle, a phone number), stop and ask for the page.

## Step 3: Make the links

Run the script in this skill's `scripts/` folder:

```
python3 scripts/make_links.py --url "<page>" --campaign "<name>" --channels "<a, b, c>" --out links
```

It tidies every value, keeps the rest of the link (such as `?ref=home` and `#book`), replaces old tags, removes
click IDs, and writes `links/links.csv` and `links/qr/<channel>.png`. The values it picks and why are in
`reference/ga4_utm_rules.md`.

If it prints an `ASK` line, the channel is one it does not know. Ask the owner how people reach the page from there
and suggest a medium ("Carousell listing: is that a link people click? [referral]"), then run again with
`"Carousell listing=referral"`. Never guess a medium.

If it says the QR codes were not made, the `qrcode` package is missing. Tell the owner the one line to install it,
`pip install "qrcode[pil]"`, and run again after they agree.

## Step 4: Hand over

1. `links/links.csv`: one row per channel, with the four tags and the full link.
2. `links/qr/`: one PNG per channel. Ask the owner to scan one with their phone before printing.
3. In the chat, a short table: channel, source, medium, and the link. Then one line on where to look: in GA4,
   Reports, Acquisition, Traffic acquisition, with "Session source / medium" or "Session campaign" chosen.
   Flyers and posters show there by source; GA4's default channel groups put them under "Unassigned".

## If they already gave everything

If the first message holds the link, the campaign and the channels, run Steps 2 to 4 without stopping. Ask only if
the script prints an `ASK` line.

## Closing offer

"N links and N QR codes, tagged for campaign X." Then the next step: "write 20 ads to use these links on"
(`20-facebook-ads-from-one-offer`), or "make my image fit every ad size" (`one-image-every-ad-size`).

## What not to do

- Do not type tags by hand. Run the script, so the spelling is the same every time.
- Do not use capitals, spaces or underscores in tag values. GA4 counts `Facebook` and `facebook` as two sources.
- Never guess a medium for a channel the script does not know. Ask.
- Do not keep a `gclid` or `fbclid` from a pasted link; it belongs to someone else's click.
- Do not hand over a QR code nobody has scanned. Ask the owner to test one.
- Do not promise the flyer will show as its own channel in GA4. It shows by source, under Unassigned.
- Do not change GA4 settings, the website, or any ad. This skill ends at files.

## Reference files

- `reference/ga4_utm_rules.md`: the tags GA4 reads, how it sorts each medium into a channel, the pages and the date
  read, and what is not checked.
