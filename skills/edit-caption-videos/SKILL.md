---
name: edit-caption-videos
description: "Finish short videos for ads and social posts: add captions, cut the dead air and filler words, clean the sound, and export an MP4 for each placement. Use it when the person says 'caption my videos', 'edit this video', 'add subtitles', 'clean up the audio', 'remove ums', 'export for Reels', or 'finish these clips'. Needs a Descript account and API token in DESCRIPT_API_TOKEN. Works on clips from ad-videos or the person's own footage. Uses the plan's media minutes and AI credits; the usage is shown before each step and waits for a yes."
metadata:
  version: 0.5.1
---

# Edit and caption videos

You bring the clips into Descript, have its editing agent caption, cut and clean them, check the result, and download
an MP4 per placement. Descript's share page is only made on a yes.

## The one tool

**Descript**, through its API (`https://descriptapi.com/v1`), with the person's own token. If it is not set up,
nothing else is used in its place.

## Before starting: check the token

Check, without printing it, that `DESCRIPT_API_TOKEN` is set in the environment or in `.env` in the working folder:

```
test -n "$DESCRIPT_API_TOKEN" && echo set || (grep -qs '^DESCRIPT_API_TOKEN=' .env && echo "set in .env" || echo missing)
```

If it is missing, say this and stop:

> This needs a Descript API token. In Descript, open Settings, then API tokens, and create one (a token works on one
> Drive). Add one line to a file named `.env` in this folder: `DESCRIPT_API_TOKEN=` followed by the token. Do not
> paste it here. API guide: https://help.descript.com/developers. Tell me when it is saved.

Never ask for the token in the chat. Never print it. Send it as `Authorization: Bearer <token>`.

Then one free check: `GET https://descriptapi.com/v1/status`. Say which Drive it is. If refused, say the token was not
accepted and stop.

## What this job needs

1. Look for the newest `ad-videos-*/` folder in the working folder (from ad-videos). If there is none, ask: "Which
   video files? [paths in this folder]". If they want new ad videos made first, run the ad-videos skill's steps.
2. Ask these **one at a time**, and nothing else:
   1. Which placements? [Reels and Stories 9:16, feed 4:5, feed square]
   2. Caption style? [large, two lines at most, centred low, brand colour from the brand kit]
   3. Remove filler words and long pauses? [yes]

## The cost, before each step

Descript charges against the plan, not per call: imports use **media minutes**, and agent edits use **AI credits**
(check your plan and the current prices at https://www.descript.com/pricing, and how usage is counted at
https://help.descript.com/billing-payments-plans/track-and-understand-your-media-minutes-and-ai-credits). Estimate:
media minutes = the total length of the clips, rounded up; AI credits = one agent edit per clip per placement. Say:
"This uses about N media minutes and N agent edits from your plan. Go ahead? [yes / no]". Wait for a clear yes. A
`402` answer means the plan has run out: stop and say so.

## Steps

All calls with `Authorization: Bearer <token>`. Every job returns a `job_id`; poll `GET /v1/jobs/<job_id>` until
`job_state` is `stopped`, then read `result.status`.

1. **Import.** `POST /v1/jobs/import/project_media` with `project_name` (`<business> ads <date>`) and `add_media`: one
   entry per clip, keyed by its file name, with `content_type` (`video/mp4`) and `file_size` in bytes. The answer gives
   `project_id`, `project_url` and an `upload_urls` entry per clip: PUT each file's bytes there with
   `Content-Type: application/octet-stream` (the address expires after 3 hours). A public file address can be given as
   `url` instead.
2. **Edit.** `POST /v1/jobs/agent` with the `project_id` and a plain `prompt`, one job at a time, for example:
   "Add studio sound to every clip. Remove filler words and pauses longer than half a second. Add captions: large,
   two lines at most, centred in the lower third, colour <hex>. Make one composition per clip at 9:16." Pass the
   `conversation_id` from the answer on the next call to keep the agent's context. For other placements, ask the agent
   for a 4:5 and a 1:1 composition of each clip.
3. **Check.** Open `project_url` in your reply for the person, and ask them to look before export. Read the transcript
   back with `POST /v1/export/transcript` and check the captions' words against what is said. Fix with a further
   agent prompt if needed.
4. **Export.** Publishing makes a share page on Descript and a download link. Say exactly that: "To download the MP4s,
   Descript publishes each one to a page at access level `private` (only you). Go ahead? [yes / no]". On yes,
   `POST /v1/jobs/publish` with `project_id`, `composition_id`, `media_type` `Video`, `resolution` `1080p` and
   `access_level` `private` (if the Drive refuses `private`, say so and ask before using `unlisted`). The finished job
   gives `download_url` (time-limited): download each with `curl`.

## Output

`edited-videos-<YYYY-MM-DD>/` in the working folder: `<clip>-<placement>.mp4` for each, and `edits.md` with the
project address, the prompts used and the usage.

## Rules that never bend

- **One tool.** Descript, the person's own token. No token, no run.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Usage shown first.** Wait for a yes before import, before edits, and before publishing.
- **Nothing public.** Publish as `private`; anything wider needs its own yes. Never post to a social account.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the folder, the files per placement, the Descript project address, the usage.
2. **What needs you**: anything to check by eye (a caption word, a cut too tight).
3. **Next**: offer to write the ad text to go with each video. One short question they can answer with "go".
