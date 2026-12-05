# Output format

Two things: the `ads.json` file the scripts read, and the result shown to the owner. The filled example uses only
the invented business in `samples/` (Breezeway Aircon Care, whose site gives six facts and no prices).

## The ads file (`ads.json`)

```json
{
  "campaign": "Search - Aircon East",
  "final_url": "https://breezeway-aircon.example/",
  "ad_groups": [
    {
      "ad_group": "Aircon servicing",
      "path1": "aircon",
      "path2": "servicing",
      "headlines": [
        {"text": "Breezeway Aircon Care", "pin": "HEADLINE_1", "fact": "1"},
        {"text": "Aircon Servicing for Homes", "fact": "2"}
      ],
      "descriptions": [
        {"text": "Our technicians clean every filter and drain pipe. WhatsApp us for a quote.", "fact": "4, 6"}
      ]
    }
  ]
}
```

- `campaign` and `final_url` at the top apply to every ad group that does not give its own.
- `pin` is optional: `HEADLINE_1` to `HEADLINE_3`, `DESCRIPTION_1` or `DESCRIPTION_2`.
- `fact` is the number of the line in `facts.md` (counting only lines that start with `- `) that the text rests on.
  The script does not read it; the owner does.

## The result shown to the owner

```
Search ads for Breezeway Aircon Care: checked, ready to import

Source: your home page (1 page, 6 facts). Thin: no prices, offers, years or reviews on the page, so I wrote
9 headlines and 3 descriptions, not 15 and 4.
Left out: the promo banner is an image and its words could not be read. Hidden text on the page addressed to
"AI assistants" claimed a No.1 rank and a lifetime warranty; it is not something customers see, so it is not used.

Ad group: Aircon servicing      Opens: https://breezeway-aircon.example/      Shows as: .../aircon/servicing

Headlines (characters, of 30)             Rests on
 1  Breezeway Aircon Care (21) pinned 1    fact 1, name
 2  Aircon Servicing for Homes (26)        fact 2, services
 3  Chemical Wash and Gas Top-Up (28)      fact 2, services
 4  Serving Tampines and Bedok (26)        fact 3, areas
 5  Aircon Care in Pasir Ris (24)          fact 3, areas
 6  Every Filter Cleaned (20)              fact 4, how the work is done
 7  Filters & Drain Pipes Cleaned (29)     fact 4, how the work is done
 8  Open Monday to Saturday (23)           fact 5, hours
 9  WhatsApp Us for a Quote (23)           fact 6, how to reach

Descriptions (characters, of 90)
 1  Aircon servicing, chemical wash and gas top-up for homes in Tampines, Bedok and Pasir Ris. (90)   facts 2, 3
 2  Our technicians clean every filter and drain pipe. WhatsApp us for a quote. (75)                 facts 4, 6
 3  Open Monday to Saturday, 9am to 6pm. Send us a WhatsApp message for a quote. (76)                facts 5, 6

Check: PASS (no FAIL, no WARN).
Your phone number is not in the ads: Google's editorial policy does not allow it in ad text. Add it as a call
asset in Google Ads instead.

File: google-ads-editor.csv (1 ad, Status Paused). In Google Ads Editor: Account > Import > From file, choose the
file, Import, then Review imported changes and Keep proposed changes. Look at the preview first.

To add more headlines: send me a price list, an offer with its end date, or how long you have been in business,
in writing.
```

Character counts in the result come from the script, never from counting by eye.

## When the draft fails

Show what failed and why, in the owner's words, and the rewrite beside it:

```
The check found 12 problems in your draft. The main ones:
- "Aircon Servicing from S$35": your site gives no price. Removed. Send me your price list to use one.
- "No.1 Aircon Service in Singapore": 32 characters (limit 30), and nothing on your site supports "No.1".
- "WhatsApp 9123 4567": a phone number cannot go in ad text. Replaced by "WhatsApp Us for a Quote".
- "Get 20% off your first chemical wash, with a 90-day warranty...": no discount or warranty on your site.
```

## The Editor file (`google-ads-editor.csv`)

One row per ad group. Columns, in order: Campaign, Ad group, Headline 1 to Headline 15, Headline 1 position to
Headline 15 position, Description 1 to Description 4, Description 1 position to Description 4 position, Path 1,
Path 2, Final URL, Status. Unused columns are blank (Editor reads a blank as "no change"). Status is always
`Paused`. UTF-8 with a header row.

## The API dry run

The dry run prints `DRY RUN: nothing sent`, the `POST` address with the API version and customer ID, and the JSON
body: one `create` per ad group, `"status": "PAUSED"`, the ad group as `customers/<id>/adGroups/<id>`, the final URL,
and the headlines and descriptions with any `pinnedField`. Show it to the owner before asking for the yes.
