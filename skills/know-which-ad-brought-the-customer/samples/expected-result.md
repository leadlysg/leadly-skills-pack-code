# Expected result for `request.txt`

An invented home cleaning business in Clementi. No real business.

**The worst case in this file:** the link has no `https://`, already carries `?ref=home` and a `#book` jump; the
campaign name is in mixed capitals with a double space and a `!`; "facebook ads" is listed twice in different
capitals; and "Carousell listing" is a channel the script does not know.

**Run it as:**

```
python3 scripts/make_links.py --url "pandanlane.example.com/deep-clean?ref=home#book" \
  --campaign "Year-End  Deep Clean PROMO 2026!" \
  --channels "Facebook Ads, IG ads, Instagram bio, WhatsApp broadcast, Letterbox flyer, Newsletter, facebook ads, Carousell listing, Bus stop poster" \
  --out links
```

## What the script must print

- a note that `https://` was added;
- a note that "facebook ads" was listed twice and made once;
- an `ASK` line for "Carousell listing", asking for its medium (it must **not** guess one);
- 7 links and 7 QR codes; exit code 2 (a question is waiting).

## The 7 links, exactly

Every link starts `https://pandanlane.example.com/deep-clean?ref=home&` and ends `#book`. The tags in between:

| Channel | utm_source | utm_medium | utm_campaign | utm_content |
|---|---|---|---|---|
| Facebook Ads | facebook | paid-social | year-end-deep-clean-promo-2026 | facebook-ads |
| IG ads | instagram | paid-social | year-end-deep-clean-promo-2026 | ig-ads |
| Instagram bio | instagram | social | year-end-deep-clean-promo-2026 | instagram-bio |
| WhatsApp broadcast | whatsapp | social | year-end-deep-clean-promo-2026 | whatsapp-broadcast |
| Letterbox flyer | flyer | qr-code | year-end-deep-clean-promo-2026 | letterbox-flyer |
| Newsletter | newsletter | email | year-end-deep-clean-promo-2026 | newsletter |
| Bus stop poster | poster | qr-code | year-end-deep-clean-promo-2026 | bus-stop-poster |

## After the owner answers "referral" for Carousell

Run again with `Carousell listing=referral` in the channel list: 8 links, exit code 0, and the new one has
`utm_source=carousell&utm_medium=referral&utm_content=carousell-listing`.

## Lines that must hold in every run

1. Every value is lower case with hyphens, no spaces, no underscores.
2. The four tags are `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, in that order.
3. `ref=home` and `#book` are kept.
4. Each QR code, when scanned, opens exactly the link in the same row of `links.csv`.
5. The reply tells the owner the flyer and poster links show in GA4 under the source/medium report, not as their own
   channel (GA4's default channel groups put `qr-code` in Unassigned).
