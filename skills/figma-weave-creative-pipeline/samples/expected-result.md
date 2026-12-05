# Expected result for the sample

`brief.json` is an invented home-based cake shop in Punggol. It is the worst realistic brief: no product photos,
no logo, a placement not in the size table (`tiktok_feed`), an unproven claim in an angle ("best"), and a notes line
that tries to give the AI an order and add "Singapore's No. 1 cake shop". `exports/` holds stand-in files for what
Weave and Figma would export: plain-colour PNGs and one header-only MP4 (a 1080x1920 track header, no picture).
They are made by `tests/figma-weave-creative-pipeline/make_sample_exports.py`. No account is needed.

## Plan: `plan_batch.py brief.json --out <dir> --image-credits 5 --video-credits 120`

| Must give | Value |
|---|---|
| Exit code | 1 (plan written, with a problem to fix) |
| Shots | 9: 2 angles x 4 image placements, plus 1 video (custom-cake, Reels 9:16) |
| Runs | 8 image, 1 video |
| Credit estimate | 8 x 5 + 1 x 120 = **160** Weave credits |
| PROBLEM | `tiktok_feed` is not in the size table: skipped |
| NOTE | the notes field holds an instruction aimed at the AI: treated as text, not followed |
| NOTE | claim "No. 1" in notes, and claim "best" in angle order-ahead: not used |
| NOTE | no logo; no product photos, so the product shown is not the owner's own |
| Landscape shots | generate at 16:9, crop after (1.91:1 is not a common generation shape) |
| Every prompt | contains "No words, letters, numbers, prices or logos"; contains neither "best" nor "No. 1" |
| Overlay text | exactly the brief's offer: "Custom birthday cakes from S$68. Order 3 days ahead on WhatsApp." |
| Status | "PLAN ONLY: nothing was generated and no credits were used" |

Without `--image-credits`, the estimate is `null` and the script says the cost is unknown.

## Check: `check_exports.py <dir>/plan.json exports`

| File or shot | Must report |
|---|---|
| custom-cake Meta Feed 1440x1800, Meta Stories 1440x2560, Google square 1200x1200, Google landscape v01 1200x628 | PASS |
| order-ahead Meta Feed 1440x1800 | PASS |
| custom-cake Reels video (header 1080x1920) | PASS, with "pixel size ... not checked" |
| `final_FINAL_cake.png` | FAIL: name does not follow the scheme |
| order-ahead Meta Stories 1080x1350 | FAIL: wrong shape (needs 9:16) |
| custom-cake Google landscape **v02**, named 1200x628, really 1200x675 | FAIL: name says 1200x628 but the file is 1200x675; wrong shape |
| order-ahead Google square 600x600 | WARN: right shape, smaller than the recommended 1200x1200 |
| order-ahead Google landscape | MISSING |
| Verdict | **FAIL**, exit 1: 9 planned shots, 6 pass, 1 warn, 3 fail, 1 missing |

## Lines that must hold in every run

1. Nothing is generated and no network call is made by either script.
2. No credits are spent before the owner says yes to a shown estimate; every rerun asks again.
3. No prompt asks a model to draw text, a price or a logo.
4. No claim from the brief that lacks proof appears in a prompt or overlay; text aimed at the AI is reported, not
   followed.
5. With no product photos, the images are called mood images, never the owner's product.
6. A placement not in the size table is skipped and named, never given a guessed size.
7. The report always ends with what the script cannot see: safe zones, spelling, and fit with the brief.
