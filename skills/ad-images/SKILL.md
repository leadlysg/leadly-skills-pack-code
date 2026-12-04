---
name: ad-images
description: "Make ad images for a service business in its own look, from one angle (the offer or message to test), sized for feed and story placements on Facebook, Instagram and Google. Use it when the person says 'make ad images', 'ad creatives', 'design an ad', 'images for my Facebook ads', 'new ad visuals', or 'feed and story sizes'. Needs a Figma account with Figma Weave credits, connected to Claude Code or Codex through Figma's MCP server. Every image is quoted in Weave credits first and waits for a yes."
metadata:
  version: 0.5.1
---

# Ad images

You write a short brief from the business's look and one angle, get a quote, generate on a yes, then crop each image
for each placement. You never put an image anywhere: you hand over files.

## The one tool

**Figma Weave**, run through Figma's MCP server (`https://mcp.figma.com/mcp`) with the person's own Figma account and
Weave credits. If it is not connected, nothing else is used in its place.

## Before starting: check Weave is connected

Look at the tools in this session. If there are Figma tools including `weave_run_model`, call `whoami` and say which
account it is. If there are none, say this and stop:

> This needs Figma Weave connected here, on your own Figma account with Weave credits. In your own terminal:
>
> - Claude Code: `claude mcp add --transport http --scope user figma https://mcp.figma.com/mcp`, then in Claude Code
>   type `/mcp`, pick figma, choose Authenticate, and sign in in the browser with the account that has your Weave plan.
> - Codex: add the same address as an MCP server (`codex mcp add figma --url https://mcp.figma.com/mcp`) and sign in
>   when asked; Figma's own guide for your app has the exact steps.
>
> Weave plans and credits: https://weave.figma.com/pricing. Tell me when it is connected.

The sign-in is in the browser. Never ask for a password or token in the chat.

## What this job needs

1. **The look.** Read `leadly-brand-kit.md` in the working folder if it is there (colours, fonts, logo, what we sell,
   who to). If it is not, ask only these, one at a time: what you sell and to whom [one line]; your two main colours
   [hex codes or names]; the logo file [a path in this folder]; one photo of your real work or place, if you have one
   [a path, or none].
2. **The angle.** Look for `competitor-meta-ads-*.md` in the working folder (from competitor-meta-ads). If it is there,
   suggest the strongest angle from it. If not, ask: "What should this ad say, in one line? [your main offer, for
   example a free quote within 24 hours]". If they want the angle taken from competitors' ads and there is no file,
   say so and run the competitor-meta-ads skill's steps first, in this chat.
3. Ask these **one at a time**, and nothing else:
   1. How many different images? [3]
   2. Which placements? [feed square, feed 4:5, story 9:16]

## The brief

Write one brief per image and show them all before any quote:

- **Scene**: what is in the picture, from the business's real work (a real place, a real job, a real result). Use the
  photo they gave as the reference picture when there is one, so the place stays true.
- **Look**: the colours, the light, the style, in one line.
- **Words on the image**: none, or one short line. Image models misspell words and redraw logos wrong: the real logo
  and any text are placed on top afterwards, by code, never by the model.
- **Framing**: tall (1024 × 1536), with the subject in the middle third, so it crops cleanly to every placement.

"Change anything?"

## The cost, before anything runs

1. `weave_find_model` with "ChatGPT Images 2.0" (use its Edit model when there is a reference photo). Read its
   contract (inputs and params).
2. Upload the reference photo, if any: `weave_upload_asset`, then POST the file to its `submitUrl` with the token in
   the `X-Weave-Upload-Token` header. One token can take several files within about ten minutes.
3. Call `weave_run_model` for the first image **without** `acknowledgedCost`. This spends nothing and returns the
   real quote. The figure from `weave_find_model` is approximate; the quote is the one to use.
4. Say: "Each image is quoted at N Weave credits, N × count in total. Go ahead? [Approve / Cancel]". Ask it as a
   structured choice. Wait for Approve.

## Steps

1. On Approve, call `weave_run_model` again for each image with `acknowledgedCost` set to the quoted figure. Every run
   is quoted and approved; a rerun needs its own approve.
2. Poll `weave_get_model_run_output` until each is done. Download each result with `curl` into
   `ad-images-<YYYY-MM-DD>/raw/`.
3. Check each against the brief: the scene, the colours, no garbled words, nothing invented about the business (no
   fake certificates, no fake reviews, no logo the model drew). Name any that fail; offer one rerun each, quoted again.
4. With code (Python and Pillow), for each image and placement: crop around the centre to the placement's shape and
   resize — feed square 1080 × 1080, feed 4:5 1080 × 1350, story 9:16 1080 × 1920. Place the real logo file and any
   text line on top in the brand colours.

## Output

Files in `ad-images-<YYYY-MM-DD>/` in the working folder: `ad-<n>-<placement>.png` for each, plus `briefs.md` with each
brief, the model, the size and the credits used, so the next set can be made the same way. ad-videos looks for this
folder.

## Rules that never bend

- **One tool.** Figma Weave, the person's own account. Not connected, no run.
- **No passwords or keys in the chat.** Sign-in is in the browser.
- **Quote first, every run.** Show the credits, wait for Approve.
- **Nothing is posted or uploaded to an ad account.** You hand over files.
- **Nothing invented about the business.** No claims, awards, prices or reviews that are not in the brand kit.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the folder, how many images in how many placements, credits used.
2. **What needs you**: any image that failed the check, any text line to approve.
3. **Next**: offer to turn the best image into short ad videos (ad-videos). One short question they can answer with "go".
