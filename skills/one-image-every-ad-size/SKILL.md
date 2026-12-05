---
name: one-image-every-ad-size
description: >
  Turns one photo into the four shapes Facebook and Instagram ads use (square
  1:1, portrait 4:5, Stories 9:16 and landscape 1.91:1), never enlarging it,
  with a preview that shades the parts Stories cover. The owner gives one image
  and, if the subject is off centre, where it is; they get four image files, a
  preview and a short report that says plainly if the photo is too small. Use
  when the owner says "resize this for ads", "make this fit Instagram stories",
  "crop for every placement", "ad sizes", "this image for Facebook and
  Instagram", or attaches one photo and asks for ad sizes.
metadata:
  version: 1.0.0-draft.1
---

# One image, every ad size

The owner walks away with four crops of their photo, ready for every Facebook and Instagram placement, and a
preview to check them by eye.

Meta shows the same ad in a square, a tall portrait, a full-screen story and a wide banner. Left to itself it crops
the photo where it likes, and the owner's face or logo ends up under the "Learn more" button. Cropping it once, on
purpose, fixes that. A small photo cannot be rescued by stretching it, so this skill says so instead.

It writes files. It uploads nothing.

## Step 1: Get the image

The file is the main road: a JPG or PNG, the original, not a screenshot of it. If the owner sends a photo pasted
into WhatsApp or a screenshot, ask once for the original file, because those are often much smaller.

## Step 2: Read it honestly

Open it with code, not by eye. Tell the owner in two or three lines: its size in pixels, whether it is big enough
for each placement (see `reference/meta_image_sizes.md`), and where the subject seems to be.

If the subject is not in the middle, ask one question: "Where is the main thing in the photo? [right of centre, a
little above the middle]". Turn the answer into a focus point, across then down, as fractions: right of centre and
a little high is `0.65,0.45`. If they say "the middle" or do not mind, use the centre.

If the file is not an image, or will not open, say so and stop.

## Step 3: Crop

Run the script in this skill's `scripts/` folder:

```
python3 scripts/crop_all.py <photo> --focus 0.65,0.45 --out ad-sizes
```

It needs Pillow. If it says Pillow is missing, give the owner the one line, `pip install Pillow`, and run again
after they agree.

The script crops each size around the focus point, shrinks it to Meta's recommended size when the photo is big
enough, and never enlarges it. It writes the four files, `preview.png` and `report.txt`.

## Step 4: Look, then hand over

Open `preview.png` yourself and check that the subject is inside every crop and, on the 9:16 one, below the top red
band and above the bottom one. If a crop cuts the subject, adjust the focus point and run again.

Then give the owner:

1. the four files, named by shape;
2. `preview.png`, with one line: the red bands on the tall version are where Stories cover the picture, so keep
   text and logos out of them;
3. the report in plain words. Most important first: any size marked **TOO SMALL** needs a bigger photo, and that
   placement should be switched off until there is one. Sizes marked WARN will work but are below Meta's
   recommended size.

## If they already gave everything

If the first message holds the photo and where the subject is (or says "centre"), run Steps 2 to 4 without stopping.

## Closing offer

"Four sizes made; N need a bigger photo." Then the next step: "write 20 ads to go with this image"
(`20-facebook-ads-from-one-offer`), or "tag my link so I know which ad worked" (`know-which-ad-brought-the-customer`).

## What not to do

- Never enlarge a photo to reach a recommended size. A soft image costs more than a small one.
- Do not hide a TOO SMALL size in the report. Say it first, in plain words.
- Do not hand over crops you have not looked at. Open the preview.
- Do not guess where the subject is when it is clearly off centre. Ask.
- Do not add text, logos or filters to the photo. This skill only crops.
- Do not work from a screenshot or a WhatsApp copy when the original exists. Ask for it.
- Do not upload the images anywhere.

## Reference files

- `reference/meta_image_sizes.md`: Meta's ratios, recommended sizes, minimums and the Stories safe zone, with the
  pages and the date read, and what is not checked.
