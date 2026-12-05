# GA4's tag rules, and why the script picks each value

Read on Google's own help pages on **5 December 2026**. Anything not confirmed there is marked **not checked**.

## The tags

From "[GA4] URL builders: Collect campaign data with custom URLs":
https://support.google.com/analytics/answer/10917952

- `utm_source`: the referrer, for example `google`, `newsletter4`, `billboard`.
- `utm_medium`: the marketing medium, for example `cpc`, `banner`, `email`.
- `utm_campaign`: the product, slogan or promotion, for example `spring_sale`.
- `utm_content`: "Use to differentiate creatives", for example two links in the same email.
- Also listed, and not used by this skill: `utm_id`, `utm_term`, `utm_source_platform`, `utm_creative_format`,
  `utm_marketing_tactic` (the last two are not reported in GA4).

Google says to always use `utm_source`, `utm_medium` and `utm_campaign`, and that values are case sensitive:
`utm_source=google` and `utm_source=Google` are counted as two sources. Missing tags show as "(not set)". That is why
the script makes every value lower case, swaps spaces and symbols for hyphens, and always writes all four tags.

## How GA4 sorts a visit into a channel

From "[GA4] Default channel group": https://support.google.com/analytics/answer/9756891

| Channel | Rule (manual tags) | What the script writes |
|---|---|---|
| Paid Social | source is on Google's list of social sites **and** medium matches the paid pattern (starts with `paid`, contains `cp`, or is `ppc` or `retargeting`) | `paid-social` for Facebook, Instagram, TikTok and LinkedIn ads |
| Organic Social | source is on the social list **or** medium is `social`, `social-network`, `social-media`, `sm`, `social network` or `social media` | `social` for posts, bios and WhatsApp |
| Email | source or medium is `email`, `e-mail`, `e_mail` or `e mail` | `email` |
| SMS | source or medium is exactly `sms` | `sms` |
| Referral | medium is `referral`, `app` or `link` | `referral`, when the owner chooses it |
| Unassigned | no rule matched | `qr-code` for flyers, posters, name cards and vehicles |

Print has no channel of its own in GA4's default groups. Visits from a flyer's QR code still show, with the source
(`flyer`) and campaign, in the traffic acquisition report when the owner picks "Session source / medium". Tell the
owner this, so "Unassigned" does not look like a fault.

**Not checked:**

- which exact sites are on Google's "list of social sites" (the page refers to a list it does not print here). That
  `facebook`, `instagram`, `tiktok`, `linkedin` and `whatsapp` are on it is assumed, not confirmed.
- whether `paid-video` for YouTube ads lands in Paid Video (it needs the source to be on Google's video sites list).
- whether Google Ads' own auto-tagging should be used instead of `utm_` tags for Google ads. If the owner runs Google
  Ads, tell them to check their account's auto-tagging setting before using the `google / cpc` link.
- the click path in GA4 (Reports, Acquisition, Traffic acquisition, then "Session source / medium"); it was not
  checked on a live property and menu names change.
- the reading that `qr-code` matches no other default channel rule: the page was read for the groups above, not for
  every group (for example Affiliates or Audio).

## Click IDs

`gclid`, `fbclid` and similar values in a pasted link belong to one person's earlier click. The script removes them,
so a printed QR code does not credit every scan to that one click. This is our rule, not Google's.

## QR codes

The script uses the `qrcode` Python package (error correction level M, 10-pixel modules, 4-module quiet border). If
it is missing: `pip install "qrcode[pil]"`. Print each code at least 2 cm wide and test it with a phone camera before
printing many; the size is our rule of thumb, **not checked** against any printer's guide.
