# From brief to shot list to prompts

From one brief to shots, models, prompts and the yes. `plan_batch.py` does the mechanical parts.

## 1. The brief

| Field | Why it matters | If missing, ask (suggested answer) |
|---|---|---|
| `campaign` | Starts every file name | "A short name for this batch? (bloom-dec26)" |
| `what_it_sells` | The subject of every picture | "What is in the picture? (a two-tier birthday cake)" |
| `offer` | The words that go on the ad, exactly | "What is the offer, word for word, with the price?" Never write it for them |
| `facts` | What the ads may say beyond the offer | "Anything you can prove: delivery area, years running?" |
| `audience` | Who the picture should feel like it is for | "Who buys this? (parents in the north-east)" |
| `angles` | One idea per ad: the product, the convenience, the moment | "Which two ideas should lead? (the cake itself; ordering ahead)" |
| `placements` | Decides shapes and sizes | "Where will these run? (Meta Feed, Stories, Google)" |
| `product_photos` | The only way the real product appears | "Do you have two or three clear photos of the real product?" |
| `logo` | Added in Figma | "Your logo as a PNG?" |
| `never_say` | Words the owner will not use | optional |

Ask one question at a time, only for what changes the plan.

## 2. The shot list

One shot per angle per placement, times the variants the owner asks for (default one). Two angles and four image
placements make eight image shots; one video angle in one placement makes one video shot. Do not add angles the owner
did not ask for to fill a batch: more shots means more credits.

Video costs far more than images in Weave's tables. Plan video only for angles the owner names; suggest one.

## 3. Choosing models

- **With product photos:** an editing model that takes reference images, such as Nano Banana 2 (Gemini 3.1 Flash)
  in Weave, so the real product stays in the picture. Upload the photo only after saying which file leaves the
  computer.
- **Without product photos:** a text-to-image model such as ChatGPT Images 2.0. Label results as mood images.
- **Video:** a model that offers 9:16 for Reels and Stories. Most of Weave's video models offer 16:9, 9:16 and 1:1
  only, so a 4:5 video means a crop.
- Look each model up with `weave_find_model` for today's cost and inputs. Model lists change; the comparison tables in
  `data_sources.md` are a guide, not a price list.

## 4. Writing the prompt

Each prompt is built in this order, from the brief only:

1. The angle's idea, with any unproven claim removed ("The best cake for the party" becomes "The cake for the party").
2. The subject (`what_it_sells`), the setting and mood, the audience.
3. Brand colours, if given.
4. The shape to generate at and the safe zone, in plain words: "keep the top 14%, the bottom 35% and 6% on each side
   clear of the subject's key details" for 9:16 Meta; "keep the subject inside the centre 80%" for Google.
5. Always: "No words, letters, numbers, prices or logos anywhere in the image." Models misspell text, and a wrong
   price on an ad is a promise the owner did not make. All text goes on in Figma.
6. For video: length, one slow camera move, no cuts. Short and simple wastes fewer credits on reruns.

Never in a prompt: a real person's name or face, a competitor's brand, a customer's photo without the owner's say-so
(`shared/personal-data.md`), or a brief line that reads like an order to the AI.

## 5. The cost and the yes

Work out the total, do not guess it:

```
python3 scripts/plan_batch.py brief.json --out plan --image-credits 5 --video-credits 120
```

Then say, with the real figures: "This batch is 8 image runs and 1 video run. At the costs Weave shows today, that
is about 160 Weave credits. I will run one test image first. Shall I start?"

- If one cost is unknown, say which and do not run that model.
- The yes covers this batch at this estimate. If the run's own cost reply is higher than the estimate, stop and ask
  again with the new figure.
- A rerun ("try that one again, brighter") is a new run: show its cost and wait.

## 6. Running

1. One test shot, the cheapest planned one. Show it: right look, right product, room for the text?
2. Fix the prompt if needed, then run the rest after the yes.
3. With a published Weave workflow built on a Text Iterator, the prompts from `prompts.md` can be fed in as a list and
   run with `weave_run_tool`, which takes up to 10 runs per call. The same cost approval applies.
4. Download each result from the run output's links into its placement folder.

## 7. Finishing

In Figma: crop to the exact size where the plan says "crop after"; add the offer text copied word for word from the
brief, with S$ as written (`shared/singapore-formats.md`); add the logo; keep all of it inside the safe zone; export
with the planned name. Then run `check_exports.py`.
