# Fatigue rules

How the script decides each verdict, and the least data it needs first. These are this skill's own rules of thumb,
chosen so a small account does not get a confident wrong answer. They are not Meta's rules, and Meta publishes no
official fatigue threshold that this skill relies on. Every threshold can be changed with a flag; when the owner
changes one, the report should say so.

## The least data needed

| Rule | Default | Flag | Why |
|---|---|---|---|
| Days of delivery per ad | 14 | `--min-days` | Two separate weeks to compare. Fewer days and the "first week" and "last week" overlap |
| Week length | 7 | `--window` | Weekdays and weekends behave differently; a full week holds both |
| Impressions in each week | 1,000 | `--min-impressions` | Under that, a few clicks either way swing the click rate by a third |
| Results in each week, for cost | 5 | `--min-results` | Cost per result from 1 or 2 leads is a coin toss |

A **day of delivery** is a stored day with at least one impression. Days the ad did not run are skipped, not counted
as zero (`shared/absent-is-not-zero.md`). So an ad paused for a week and turned back on still compares its first
seven running days with its last seven.

If any rule fails, the verdict is **not enough data**, with the reason in numbers ("4 days of delivery (needs 14)";
"210 impressions in the first week and 210 in the last (needs 1,000 in each)").

If the whole account has fewer than 14 stored days, the report opens with **Not enough data yet** and the date of the
first possible verdict: the day after the 14th stored day.

## The two weeks

- **First week:** the ad's first 7 days of delivery in the stored data.
- **Last week:** its last 7 days of delivery before the report date.

The stored data starts 28 days back on the first run, so an ad that started long before has its "first week" at the
start of the store, not at its launch. That is fine: the question is whether it is getting worse.

## The three signals

| Signal | Worked out as | Default trigger |
|---|---|---|
| Frequency up | impressions-weighted average of the daily `frequency`, last week against first week | up 20% or more |
| Link click rate down | link clicks ÷ impressions × 100, each week added up first | down 25% or more |
| Cost per result up | spend ÷ results, each week added up first | up 30% or more, only with 5+ results in both weeks |

Why add up the week before dividing: averaging seven daily click rates gives a quiet Tuesday the same weight as a busy
Saturday. Why not add up reach: the same person can be reached on several days, so daily reach cannot be summed. The
script therefore weights daily frequency by impressions; it shows whether people are seeing the ad more often per
day, which is the early sign of a worn-out audience.

## The verdicts

| Verdict | When |
|---|---|
| **fatigued** | click rate down, and frequency up or cost per result up |
| **watch** | exactly one signal, or two signals without the click-rate fall |
| **fine** | no signal |
| **not enough data** | any least-data rule fails |
| **not running** | no delivery in the 3 days before the report date |

Click rate down is required for "fatigued" because it is the most direct sign people have stopped responding to the
creative. Frequency rising alone often means the audience is small; cost rising alone often means the auction is
dearer this week. Each alone is a "watch".

## The owner's cost limit

With `--target-cpr 25`, any ad whose last-week cost per result is above S$25 gets a note. A note, not a verdict: an
ad can be fresh and still too dear.

## The whole-account check

When at least 14 days are stored, the script compares the account's click rate in its first and last stored weeks.
If it fell 25% or more, the report notes that the season, a public holiday or the auction may be the cause. In
Singapore, the weeks around the year-end holidays and Chinese New Year can move every ad at once. The skill must then
say "read the ad verdicts with care", not "all your ads are tired".

## What the rules cannot see

- Whether the ad's audience was changed, its budget doubled, or its placement edited during the two weeks. Ask the
  owner before acting on a verdict if they changed anything.
- Results that happen off Meta (a call, a walk-in). Cost per result only counts the chosen action.
- Comments and reactions. A tired ad can still draw angry comments; that needs a person to read them.
