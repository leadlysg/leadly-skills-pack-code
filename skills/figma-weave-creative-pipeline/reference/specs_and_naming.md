# Specs, safe zones, names and folders

The rules the plan and the checker follow. The size table lives in `scripts/placements.json` so both scripts read
the same numbers. Every number comes from `reference/data_sources.md`. A placement that is not in the table is
skipped, never guessed.

## The size table

| Key | Placement | Shape | Recommended | Minimum | Limit | Safe zone |
|---|---|---|---|---|---|---|
| `meta_feed_4x5` | Meta Feed, vertical | 4:5 | 1440 x 1800 | 750 px high | not checked | keep bottom and sides free |
| `meta_feed_1x1` | Meta Feed, square | 1:1 | 1080 x 1080 | not published on the pages read | not checked | keep bottom and sides free |
| `meta_story_9x16` | Meta Stories and Reels image | 9:16 | 1440 x 2560 | 500 px wide | 30 MB | 14% top, 35% bottom, 6% each side |
| `meta_reels_video_9x16` | Meta Reels and Stories video | 9:16 | **not checked** | **not checked** | **not checked** | as Stories |
| `google_pmax_landscape` | Google Performance Max | 1.91:1 | 1200 x 628 | 600 x 314 | 5 MB | centre 80% |
| `google_pmax_square` | Google Performance Max | 1:1 | 1200 x 1200 | 300 x 300 | 5 MB | centre 80% |
| `google_pmax_portrait` | Google Performance Max | 4:5 | 960 x 1200 | 480 x 600 | 5 MB | centre 80% |

To add a placement (TikTok, YouTube, LinkedIn), open that platform's own spec page, add a row to
`placements.json` with the source and date in `data_sources.md`, and only then plan for it.

## The least data needed

| The brief has | The skill does |
|---|---|
| An offer, one angle, one known placement | Plans and prompts |
| No offer | Stops and asks. Never writes an offer |
| No product photos | Plans mood images only, labelled as such: the product shown is not the owner's |
| No logo | Plans as usual; the logo goes on in Figma later |
| Per-run costs from `weave_find_model` | Shows the credit total |
| No per-run costs | Says "cost unknown" and runs nothing |
| No Weave account or MCP connection | Hands over the plan and prompts; generation waits |

## How the checker judges a file

The checker reads the real pixel size from the file's header (PNG, JPEG, or the MP4/MOV track header), not from the
name.

1. **Name.** Must match `<campaign>_<angle>_<placement>_<W>x<H>_v<NN>.<ext>`. Anything else is FAIL: a file called
   `final_FINAL_cake.png` cannot be traced to a shot.
2. **In the plan.** A well-named file for a shot the plan does not hold is FAIL.
3. **Format.** JPG or PNG for images, MP4 or MOV for video, as the table says.
4. **Name tells the truth.** If the name says 1200x628 and the file is 1200x675, FAIL.
5. **Shape.** The ratio must be within 1% of the placement's. Meta publishes 1% for Stories; Google's tolerance was
   not found, so 1% is used for all. Wrong shape is FAIL.
6. **Size.** Below the published minimum is FAIL. Right shape but below the recommended size is WARN: it will upload,
   and may look soft. Larger with the right shape is PASS.
7. **File weight.** Over the published limit is FAIL.
8. **Folder.** In the wrong placement folder is WARN.
9. **Missing.** A planned shot with no file is MISSING, and counts as a fail.

Verdict: PASS only when nothing is FAIL or MISSING. The checker cannot see safe zones, spelling, or whether the
picture matches the brief. Those are checked by eye, at phone size.

## Generating at the right shape

Models offer set shapes. Most video models in Weave's table offer only 16:9, 9:16 and 1:1, and some image models
offer fixed sizes such as 1024x1536. The plan picks the nearest common shape and marks "crop after" when it is not
exact: 1.91:1 is generated at 16:9 and cropped top and bottom. Crop; never stretch. A stretched cake is an oval cake.

## Names

```
<campaign>_<angle>_<placement>_<W>x<H>_v<NN>.<ext>
bloom-dec26_custom-cake_meta_story_9x16_1440x2560_v01.png
```

- Campaign and angle are lower case letters, digits and hyphens. The placement key is from the table.
- `W x H` is the real exported size.
- `v01`, `v02`: a new version after a change. Never overwrite a file the owner has approved.

## Folders

```
exports/
  meta_feed_4x5/
  meta_story_9x16/
  meta_reels_video_9x16/
  google_pmax_square/
  google_pmax_landscape/
plan/
  plan.json  shot_list.csv  prompts.md
```

One folder per placement makes the upload step simple: each folder goes to one place in Ads Manager or Google Ads.
`plan_batch.py --make-folders <exports>` creates them.
