---
name: named-by-ai
description: "Check whether ChatGPT, Gemini and Google's AI answers name the business when customers ask about its trade and area, which competitors they name instead, which websites they cite, and what to change to be named. Use it when the person says 'am I named by AI', 'does ChatGPT recommend me', 'AI visibility', 'show up in ChatGPT', 'GEO', 'AEO', or 'why does AI recommend my competitors'. Needs an OpenSEO account connected to Claude Code or Codex (OPENSEO_API_KEY). Every paid check is estimated first and waits for a yes."
metadata:
  version: 0.5.1
---

# Am I named by AI

You ask the AI assistants the questions the business's customers ask, read who gets named and which sites get cited,
and say where the business is missing and the few changes most likely to get it named.

## The one tool

**OpenSEO** (openseo.so), its AI visibility tools, connected as an MCP server, with the person's own account. If it
is not connected, nothing else is used in its place.

## Before starting: check OpenSEO is connected

Look at the tools in this session. If there are OpenSEO tools (for example `run_ai_visibility_check`), call `whoami`
and say which account it is. If there are none, say this and stop:

> This needs an OpenSEO account connected here. Sign up at https://openseo.so, then in the OpenSEO app open
> Settings, API keys, and create a key (it is shown once). Put it in a file named `.env` in this folder as
> `OPENSEO_API_KEY=` followed by the key, and keep it out of this chat. Then connect OpenSEO in your own terminal:
>
> - Claude Code: `claude mcp add --transport http --scope user openseo https://app.openseo.so/mcp --header "Authorization: Bearer $OPENSEO_API_KEY"` (after loading the `.env` into your shell), then restart Claude Code.
> - Codex: `codex mcp add openseo --url https://app.openseo.so/mcp --bearer-token-env-var OPENSEO_API_KEY`, then restart Codex.
>
> Full guide: https://openseo.so/docs/mcp. Tell me when it is connected.

Never ask for the key in the chat. Never print it.

## What this job needs

If `leadly-brand-kit.md` is in the working folder, read it first. Ask these **one at a time**, and nothing else:

1. The business name and website. [from the brand kit]
2. Three to five competitors. [suggest the names the brand kit or a past crawl lists]
3. The questions your customers would ask an AI. [suggest eight to ten: "best <trade> in <area>", "<trade> near
   <area> open on Sunday", "how much does <service> cost in <area>", "who should I call for <problem> in <area>"]

Use the customer's words. Do not rewrite their questions without asking.

## The cost, before anything runs

OpenSEO shows credits in dollars (check the current price at https://openseo.so/docs/billing). Saving prompts and
reading saved answers is free. Collecting new answers costs credits.

1. Call `estimate_ai_visibility_cost` with the prompts and engines (`chatgpt`, `gemini`, `google_ai_overview`,
   `google_ai_mode`) as a `patch`. It returns `runNowCostUsd` for one check now and the monthly cost of a schedule.
2. Say: "One check now is estimated at USD N. Go ahead? [yes / no]". Wait for a clear yes.
3. Saving the tracker puts it on a weekly schedule, with its first paid check about a week later. Ask separately:
   "Keep checking weekly, about USD M a month? [no]". On no, pause the schedule straight after saving with
   `set_ai_visibility_schedule`.

## Steps

1. `list_projects`. Use the project for this domain, or `create_project` (free).
2. `update_project_context` (free) with the brand name and the competitors, so answers are scored against them.
3. After the yes: `save_ai_visibility_tracker` with the prompts (topic per group), the four engines, the market's
   country and language. Then pause or keep the schedule as they said.
4. `run_ai_visibility_check` with the approved `runNowCostUsd` as `maxCostUsd`. Follow it with `get_ai_visibility_run`
   until done. Never call the run tool again to poll.
5. Read, all free: `get_ai_visibility_results` once with no filters; `get_ai_visibility_sources` once with the run's
   id; two or three full answers with `get_ai_visibility_answer` where a competitor is named and the business is not.
6. Work out:
   - **Who is named**: per engine, how often the business and each competitor appear.
   - **Where we are missing**: the questions where competitors are named and the business is not.
   - **Who gets cited**: the sites the answers lean on (directories, review sites, articles, competitor pages).
   - **The fixes**, at most five, most likely first: a third-party list or directory to get onto, a page on the
     site to add or improve so it answers the question plainly, a review site to build up, an access problem (for
     example the site blocking AI crawlers).

## Output

Write `named-by-ai-<domain>-<YYYY-MM-DD>.md` in the working folder: one line verdict, the table of who is named per
engine, the questions where the business is missing, the cited sites, the fixes in order.

## Rules that never bend

- **One tool.** OpenSEO, the person's own account. Not connected, no run.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Estimate first.** The check now and any schedule each wait for their own yes.
- **Only what the answers say.** Quote, do not paraphrase into claims the answers did not make.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the file name, how many questions and engines, how often the business was named, dollars used.
2. **What needs you**: whether the weekly schedule is on, and each fix that needs someone outside (a directory, a review site).
3. **Next**: offer to write the missing page for the question it is most often missing from. One short question they
   can answer with "go".
