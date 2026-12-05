# Meta's image sizes and the Stories safe zone

Read on Meta's own ads guide on **5 December 2026**. Anything not confirmed there is marked **not checked**. Meta
changes these pages; if Ads Manager says something different on the day, Ads Manager wins.

| Size | What the script makes | Meta's numbers | Source |
|---|---|---|---|
| 4:5 | 1440 x 1800 | Facebook Feed image: ratio 4:5, resolution 1440 x 1800, minimum width 600, minimum height 750, JPG or PNG, up to 30 MB, 3% ratio tolerance | https://www.facebook.com/business/ads-guide/update/image/facebook-feed/link-clicks and https://www.facebook.com/business/ads-guide/update/image |
| 9:16 | 1440 x 2560 | Facebook Stories image: ratio 9:16, resolution 1440 x 2560, minimum width 500 | https://www.facebook.com/business/ads-guide/update/image/facebook-story/outcome-sales |
| 1:1 | 1080 x 1080 | Facebook right column: ratio 1:1, "at least 1080 x 1080" | https://www.facebook.com/business/ads-guide/update/image/facebook-right-hand-column |
| 1.91:1 | 1200 x 628 | Instagram Feed accepts ratios from 400 x 500 (4:5) to 191 x 100 (1.91:1), minimum width 500 | https://www.facebook.com/business/ads-guide/update/image/instagram-feed |

**Not checked:**

- 1200 x 628 for the 1.91:1 size is our choice, not a number on Meta's pages. Any size at 1.91:1 of at least 600
  wide is accepted by the pages above, as far as we read them.
- The minimum width of 600 for the 1:1 and 1.91:1 sizes is taken from the Facebook Feed page and applied to both;
  Meta does not state a separate minimum for them on the pages read.
- Which placements Meta crops automatically when an ad set uses Advantage+ placements.

## The safe zone

From the Stories page above: "Consider leaving roughly 14% of the top and 35% of the bottom and 6% from each side"
free of text, logos and other key elements, so the profile name, buttons and call to action do not cover them.

The preview shades exactly these bands in red on the 9:16 crop. The same advice for Reels and for the other sizes
was **not checked**; the preview only shades the 9:16 crop.

## Rules the script follows

- **Never enlarge.** If the crop is smaller than the recommended size, it is saved at its own size and the report
  says so. An enlarged photo looks soft on a phone, and Meta may judge it low quality.
- **Too small** means under Meta's minimum width (or height, for 4:5). The script still writes the file, marks it
  TOO SMALL, and the owner is told a bigger photo is needed for that placement.
- **Focus point.** Each crop is centred on the focus point, then pushed back inside the photo where it would run
  off an edge. The default is the centre. The owner gives the point as two fractions from the top left: across, then
  down ("0.65,0.45" is right of centre and a little above the middle).
- A crop that keeps less than half the photo is marked CHECK, because the subject may be cut.
- Photos taken on a phone are turned the right way up first (EXIF orientation).
- Images with transparency are saved as PNG; all others as JPG at quality 90.
