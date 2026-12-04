---
name: ad-videos
description: "Turn an ad image or brief into three short ad videos (a few seconds each) for Reels, Stories, TikTok and YouTube Shorts, each version testing one change. Use it when the person says 'make ad videos', 'turn this image into a video', 'video ads', 'Reels ad', 'short video for my ad', or 'animate my ad'. Needs a Higgsfield account with credits, connected to Claude Code or Codex through Higgsfield's MCP server. Uses the images from ad-images, and runs that first if there are none. Every video is quoted in credits first and waits for a yes."
metadata:
  version: 0.5.1
---

# Ad videos

You write three short versions from one image and angle, get a quote, generate on a yes, check each clip, and hand
the clips to editing. You never post a video anywhere.

## The one tool

**Higgsfield**, through its MCP server (`https://mcp.higgsfield.ai`) with the person's own account and credits. If it
is not connected, nothing else is used in its place.

## Before starting: check Higgsfield is connected

Look at the tools in this session. If there are Higgsfield tools (for example `generate_video`, `balance`), call
`balance` and say the credits and plan. If there are none, say this and stop:

> This needs Higgsfield connected here, on your own account. In your own terminal:
>
> - Claude Code: `claude mcp add --transport http --scope user higgsfield https://mcp.higgsfield.ai`, then in Claude
>   Code type `/mcp`, pick higgsfield, and sign in in the browser.
> - Codex: `codex mcp add higgsfield --url https://mcp.higgsfield.ai`, and sign in when asked.
>
> Plans and credits: https://higgsfield.ai/pricing. Tell me when it is connected.

The sign-in is in the browser. Never ask for a password or token in the chat.

## What this job needs

1. Look for the newest `ad-images-*/` folder in the working folder (from ad-images) and its `briefs.md`. If there is
   none, say so and run the ad-images skill's steps first, in this chat.
2. Ask these **one at a time**, and nothing else:
   1. Which image? [the first in the folder]
   2. How long? [5 seconds]
   3. Tall or wide? [tall 9:16, for Reels, Stories, TikTok and Shorts]

## The three versions

Write three short scripts from the brief and show them before any quote. Each keeps the winning angle and changes one
thing, and says what it tests:

- **A**: the scene comes to life (a slow push in, the work being done).
- **B**: the result first (the finished job, then the before).
- **C**: a different first second (a close-up that stops the scroll).

For each: what moves, the camera, the first second, and "single continuous shot, no cuts" unless a cut is the point.
No words drawn by the model; captions come in editing. "Change anything?"

**Frames must come from one set.** When a version uses a first and a last frame, make both from the same picture (the
last as an edit of the first). List every fixed thing in frame one (buildings, signs, people, floors) and check each
is in the last frame before any spend.

## The cost, before anything runs

1. Upload the image: `media_upload` gives an upload address; PUT the file there with `curl`; then `media_confirm`. If
   the PUT fails, ask for a fresh upload address and try once more.
2. Pick the model: `models_explore` with action `list` and type `video`; use the first unless another's purpose fits
   better. Say which.
3. Call `estimate_video_cost` for each version with the same params you will generate with (model, prompt, duration,
   aspect ratio, the image as a media input). Nothing is submitted. Keep each `quote_ref`.
4. Say: "Three videos, quoted at N, N and N credits, total T. You have B. Go ahead? [yes / no]". Wait for a clear yes.

A quote does not check the plan: some models refuse to run on lower plans, and only the real submit says so (at no
cost). If that happens, say which plan the model needs and offer a model the plan allows, quoted again.

## Steps

1. On yes, `generate_video` with `params: {"ref": "<quote_ref>"}` for each version, so exactly the quoted request runs.
2. `jobs_wait` (short waits) until each is done. If a submit times out, do not resubmit: check the job first.
3. Download each clip with `curl` into `ad-videos-<YYYY-MM-DD>/`.
4. Watch each against its script: one continuous shot, the place unchanged from first frame to last, nothing invented
   about the business, no garbled words. Name any that fail; offer one rerun each, quoted again.

## Output

`ad-videos-<YYYY-MM-DD>/` in the working folder: `video-a.mp4`, `video-b.mp4`, `video-c.mp4`, and `scripts.md` with
each script, the model, the settings and the credits used. edit-caption-videos looks for this folder.

## Rules that never bend

- **One tool.** Higgsfield, the person's own account. Not connected, no run.
- **No passwords or keys in the chat.** Sign-in is in the browser.
- **Quote first, every run.** Show the credits, wait for a yes. A rerun is quoted again.
- **Nothing is published or posted.** Higgsfield can publish to TikTok and websites; never use those tools here.
- **Nothing invented about the business.**
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the folder, the three clips and what each tests, credits used, credits left.
2. **What needs you**: any clip that failed the check.
3. **Next**: offer to add captions, clean sound and export each for its placement (edit-caption-videos). One short
   question they can answer with "go".
