# Meta's text guidance and the import sheet

Every fact here was read on Meta's own pages on **5 December 2026**. Anything not confirmed there is marked
**not checked**. Meta changes these pages without notice; if a number below disagrees with Ads Manager on the day,
Ads Manager wins.

## Text lengths the script enforces

| Field (Ads Manager name) | Import column | The script fails above | Source |
|---|---|---|---|
| Primary text | Body | 125 characters | Carousel design specs, Facebook and Messenger: text 125, headline 40, link description 25. https://www.facebook.com/business/help/1114358518575630 |
| Headline | Title | 40 characters (warns above 27) | Same page for 40. Facebook Feed image ads recommend a 27-character headline and 50 to 150 characters of primary text: https://www.facebook.com/business/ads-guide/update/image/facebook-feed/link-clicks |
| Description | Link Description | 25 characters | Carousel design specs, as above |

These are Meta's **recommendations** for what shows before the text is cut off, not hard upload limits. The import
column page gives older hard limits (Body 500 characters for Feed; Title 25 characters) that are out of step with
the ads guide: https://www.facebook.com/business/help/1471948569691450. Keeping to 125 / 40 / 25 keeps the ads
inside every one of these numbers except the old 25-character Title, which is **not checked** against a real import.

## The import sheet

Meta's page on the import template lists these columns, among many others, by level:
https://www.facebook.com/business/help/1471948569691450

- Ad level: Ad Name (35-character limit), Ad Status, Body, Creative Type ("Page post ad" to show everywhere, with the
  Page ID in Link Object ID), Image (the image filename, for example `image1.jpg`), Link, Link Description, Title,
  URL Tags.
- Ad set level: Ad Set Name (35-character limit). If no Ad Set ID is given, Meta tries to match the name and makes a
  new ad set if it finds none.
- Campaign level: Campaign Name (35-character limit), Campaign Objective, Campaign Status.

The mapping from Ads Manager's names to the sheet's: Text → Body, Headline → Title, Website URL → Link, Facebook Page
→ Link object ID in the form `o:123456789`, Image → Image (a new file, uploaded with the sheet) or Image hash.
https://www.facebook.com/business/help/1462433740708893

Call to action values in the sheet, from the same page: Book now → `BOOK_TRAVEL`, Download → `DOWNLOAD`, Learn more →
`LEARN_MORE`, See details → `SEE_DETAILS`, Shop now → `SHOP_NOW`, Sign up → `SIGN_UP`, Watch more → `WATCH_MORE`.
Other buttons (for example "Send WhatsApp message" or "Get quote") exist in Ads Manager, but their sheet values are
**not checked**; the script leaves them blank and the owner picks them in Ads Manager.

Meta says to start from the template downloaded from the owner's own Ads Manager, and that a custom sheet must have
the same columns: https://www.facebook.com/business/help/837176152970474 and
https://www.facebook.com/business/help/695299180520864.

**Not checked:**

- the exact spelling and capitals of each header in today's downloaded template;
- whether `Off` is accepted for Ad Status on import (the column page lists `On, Off`);
- the click path to the import screen in today's Ads Manager;
- whether an import into an ad set name that does not exist yet fails or makes an empty ad set.

So the import file is a **draft**. The safe road is: download the template from the owner's own ad account, then
copy the Body, Title, Link Description, Link and Call to Action columns across from `meta-import-draft.csv`.
Every ad goes in switched off, and the owner turns it on in Ads Manager.

## What the script counts as an invented claim

Any number, price or percentage in an ad that is not written in the offer file, and any of these words when the offer
file does not use them: best, #1, cheapest, lowest price, guarantee(d), award(-winning), certified, accredited, 100%,
free, limited time, last chance, trusted by, rated, 5-star. This list is ours, not Meta's. Meta's advertising
standards (for example on ads that speak to a person's own body, health or money worries) were **not checked** for
this skill; the script does not test them, so the writer keeps every line about the service, not about the reader.
