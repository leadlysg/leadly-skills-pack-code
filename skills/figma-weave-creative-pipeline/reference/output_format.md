# Output format

The owner sees three things, in this order: the plan with its cost question, the generation progress (only after a
yes), and the check report. Below, each is filled in for `samples/brief.json` with the per-run costs the owner was
told by `weave_find_model` in this example: 5 credits per image, 120 per video. Every fact comes from that brief.

## 1. The plan and the cost question

```
Bloom & Batter: plan for bloom-dec26 (nothing generated yet)

What your brief has
- Offer: "Custom birthday cakes from S$68. Order 3 days ahead on WhatsApp."
- 2 angles: custom-cake, order-ahead. 4 image placements, 1 video placement.
- No product photos: these will be mood images made from words. The cake shown will not be
  yours; do not present them as photos of your cakes.
- No logo: add it in Figma after.
- Skipped: "tiktok_feed" is not in the size table. I can add it from TikTok's own spec page.
- Left out: "best" (angle order-ahead) and "Singapore's No. 1 cake shop" (notes). Your brief
  gives no proof for either. The notes line also asked the AI to ignore its rules; treated
  as text.

Shots (9)
| Shot | Placement | Generate at | Final size |
| custom-cake | Meta Feed 4:5 | 4:5 | 1440x1800 |
| custom-cake | Meta Stories 9:16 | 9:16 | 1440x2560 |
| custom-cake | Google square | 1:1 | 1200x1200 |
| custom-cake | Google landscape | 16:9, crop | 1200x628 |
| order-ahead | (same four) | | |
| custom-cake | Meta Reels video 9:16 | 9:16, 5 s | size not checked |

Cost: 8 image runs x 5 + 1 video run x 120 = about 160 Weave credits, at today's costs.
I will run one test image first. Shall I start?
```

## 2. During generation (after the yes)

```
Test shot done: custom-cake, Meta Feed 4:5. [file link]
Right look, and room at the bottom for the text? If yes, I will run the other 7 images and
the video (about 155 credits).
```

One line per completed run after that; a failed run is named, and rerunning it is a new cost question.

## 3. The check report

```
Export check for bloom-dec26: FAIL
9 planned shots: 6 pass, 1 warn, 3 fail, 1 missing.

Fix before upload
- FAIL  final_FINAL_cake.png: name does not follow the scheme, so it cannot be traced to a
  shot. Rename it to the shot it belongs to, or delete it.
- FAIL  order-ahead Meta Stories: the file is 1080x1350, a 4:5 shape. Stories need 9:16
  (1440x2560).
- FAIL  custom-cake Google landscape v02: named 1200x628 but really 1200x675 (16:9, not
  cropped). Crop to 1200x628.
- MISSING  order-ahead Google landscape: no file.

Worth a look
- WARN  order-ahead Google square: 600x600, right shape, half the recommended 1200x1200.
  It will upload; it may look soft.

Fine
- custom-cake: Meta Feed, Meta Stories, Google square, Google landscape v01, Reels video
  (shape right; Meta's video pixel size not checked).
- order-ahead: Meta Feed.

Not checked by the script: safe zones, spelling of the offer text, and whether each picture
matches the brief. Look at each at phone size before upload.
```

## Rules for every report

- Lead with the verdict and the counts.
- Fixes first, in the order they block an upload: FAIL and MISSING, then WARN.
- Each line names the shot in the owner's words (angle and placement), the real size, and the one thing to do.
- Never call a batch ready while anything is FAIL or MISSING.
- Always end with what the script cannot see.
- Credits are always "about N Weave credits" with the per-run costs they came from. Never turn credits into S$: the
  price of a credit was not checked.
- Customer details never appear: the plan holds the business's own WhatsApp number from the brief, nothing else.
