---
name: rank-tracking
description: "Track where a business's website sits on Google for its 20 most important searches, every week, and report which moved up or down. Use it when the person says 'rank tracking', 'track my rankings', 'where do I rank', 'am I on page one', 'weekly ranking report', or 'which keywords moved'. Needs an OpenSEO account connected to Claude Code or Codex (OPENSEO_API_KEY). Uses the keyword list from keyword-research, and runs that first if there is none. Every paid check is estimated first and waits for a yes."
metadata:
  version: 0.5.1
---

# Rank tracking

You set up a weekly check of where the business's site ranks for its top 20 searches, and each week you say which
moved and by how much. You never guess a position: every number comes from OpenSEO.

## The one tool

**OpenSEO** (openseo.so), connected as an MCP server, with the person's own account. If it is not connected, nothing
else is used in its place.

## Before starting: check OpenSEO is connected

Look at the tools in this session. If there are OpenSEO tools (for example `list_projects`, `create_rank_tracker`),
call `whoami` and say which account it is. If there are none, say this and stop:

> This needs an OpenSEO account connected here. Sign up at https://openseo.so, then in the OpenSEO app open
> Settings, API keys, and create a key (it is shown once). Put it in a file named `.env` in this folder as
> `OPENSEO_API_KEY=` followed by the key, and keep it out of this chat. Then connect OpenSEO in your own terminal:
>
> - Claude Code: `claude mcp add --transport http --scope user openseo https://app.openseo.so/mcp --header "Authorization: Bearer $OPENSEO_API_KEY"` (after loading the `.env` into your shell), then restart Claude Code.
> - Codex: `codex mcp add openseo --url https://app.openseo.so/mcp --bearer-token-env-var OPENSEO_API_KEY`, then restart Codex.
>
> Full guide: https://openseo.so/docs/mcp. Tell me when it is connected.

Never ask for the key in the chat. Never print it.

Rank checks need a paid OpenSEO plan; on the free plan they do not run. Check the current plans at
https://openseo.so/docs/billing.

## What this job needs

1. Look in the working folder for `keywords-top-1000-*.csv` (from keyword-research). If there is none, say so and run
   the keyword-research skill's steps first, in this chat, then come back.
2. Ask these **one at a time**, and nothing else:
   1. Which website should be tracked? [the domain in the brand kit]
   2. Phone, computer or both? [phone]
   3. Which day and time for the weekly check? [Monday, 8 am your time]
3. Pick the top 20: keywords marked Ad or Article, commercial or transactional first, then by monthly searches. Show
   the 20 in a table. "Change any?"

## The cost, before anything runs

OpenSEO shows credits in dollars (USD 1 of credits buys USD 1 of data). Creating an empty tracker is free. Estimating
is free. Checks cost credits.

1. Call `estimate_rank_tracker_cost` with the 20 keywords as `additionalKeywords`. It gives the most one check can
   cost (most checks cost a little over half of it) and the approximate monthly cost of a weekly schedule.
2. Say: "Each weekly check is estimated at up to USD N, about USD M a month. The first check now is up to USD N. Go
   ahead? [yes / no]". Wait for a clear yes. A yes to the schedule is a yes to the weekly spend; say that plainly.

## Steps

1. `list_projects`. Use the project for this domain, or `create_project` (free) with the domain and its market.
2. `get_rank_tracker` to avoid a duplicate. If none exists, `create_rank_tracker` with the domain, the device, and
   `scheduleInterval: weekly` with `scheduleTime` (`weekday`, `hour`, `minute`, `timeZone`).
3. After the yes: `add_rank_tracking_keywords` with the 20, passing the approved weekly estimate as
   `maxEstimatedScheduledCheckCredits`.
4. First check now: `run_rank_tracker` with the approved figure as `maxCostCredits`. Poll `get_rank_tracker` until it
   is done.
5. Read `get_rank_history` (free). A position of `—` means the site was not found in the results checked; "not
   checked" means no result came back, which says nothing.

## Each week after

When asked "how did my rankings move", read `get_rank_history` (free) for the last two checks and list:

- **Movers up**: keyword, last week, this week, change.
- **Movers down**: the same.
- **New on page one** and **fell off page one**.

## Output

Write `rank-tracking-<domain>-<YYYY-MM-DD>.md` in the working folder: the tracker's settings (project, tracker, device,
schedule), the 20 keywords with today's positions, and the movers once there are two checks.

## Rules that never bend

- **One tool.** OpenSEO, the person's own account. Not connected, no run.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Estimate first.** Show the cost of one check and of a month, and wait for a yes. Never schedule without one.
- **Only positions OpenSEO returned.** Never fill a gap.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the tracker, its schedule, the file name, today's positions in one line (how many on page one).
2. **What needs you**: the weekly spend they agreed to, and how to stop it (ask me to pause the tracker, or change its
   schedule in OpenSEO).
3. **Next**: offer to audit the site (site-seo-audit) for the keywords that sit just off page one. One short question
   they can answer with "go".
