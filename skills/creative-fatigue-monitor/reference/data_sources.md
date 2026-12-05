# Data sources

What the script asks for and what each fact rests on, read on the tool maker's own page on **5 Dec 2026**. Nothing
here has run on a live account: every live step is **not checked** until it has.

## The Meta key

An access token that can read the account's results, set as `META_ACCESS_TOKEN`. Never pasted into the chat,
never printed; the script hides it in errors.

- Meta's permissions reference: "The ads_read permission allows your app to access the Ads Insights API to pull Ads
  report information." `ads_management` "allows your app to both read and manage the Ads account". Suggest `ads_read`
  only: this skill needs no more. Source: https://developers.facebook.com/docs/permissions/ (read 5 Dec 2026).
- **Not checked:** the clicks to create an app, a system user and a token in Meta Business Settings. Point the owner
  to Meta's own pages; do not describe buttons from memory.

## The request

One read, paged:

```
GET https://graph.facebook.com/<version>/act_<AD_ACCOUNT_ID>/insights
    ?level=ad&time_increment=1&time_range={"since":"YYYY-MM-DD","until":"YYYY-MM-DD"}
    &fields=ad_id,ad_name,impressions,reach,frequency,spend,inline_link_clicks,actions,account_currency,date_start,date_stop
```

What each part rests on, from Meta's Ad Account Insights reference
(https://developers.facebook.com/documentation/ads-commerce/marketing-api/reference/ad-account/insights, read
5 Dec 2026):

| Part | Meta's words |
|---|---|
| `level` | enum {ad, adset, campaign, account}; "Represents the level of result" |
| `time_increment` | "If it is an integer, it is the number of days from 1 to 90"; `1` gives one row per day |
| `time_range` | `{'since':YYYY-MM-DD,'until':YYYY-MM-DD}`; UNIX timestamps are not supported |
| `frequency` | "The average number of times each person saw your ad. This metric is estimated." |
| `impressions` | "The number of times your ads were on screen." |
| `reach` | estimated; "The number of Accounts Center accounts that saw your ads at least once." |
| `inline_link_clicks` | "The number of clicks on links to select destinations or experiences, on or off Facebook-owned properties." The reference also says they "use a fixed 1-day-click attribution window" |
| `inline_link_click_ctr` | "The percentage of time Accounts Center accounts saw your ads and performed an inline link click." The script works it out itself from clicks and impressions |
| `spend` | estimated; "The estimated total amount of money you've spent" |
| `actions` | "The total number of actions ... attributed to your ads", a list of `action_type` and `value` |
| `cost_per_result`, `results` | exist ("The average cost per result from your ads"); their shape was **not checked**, so the script does not use them. It divides spend by the owner's chosen action instead |
| `account_currency` | "Currency that is used by your ad account." |
| `date_start`, `date_stop` | the start and end of each row's period |

The action list's fields, from https://developers.facebook.com/docs/marketing-api/reference/ads-action-stats (read
5 Dec 2026): `action_type`, "The kind of actions taken on your ad ..."; `value`, "Metric value of default attribution
window".

**Version.** Meta's insights overview page shows `v27.0` in its example
(https://developers.facebook.com/docs/marketing-api/insights/, read 5 Dec 2026); the reference page shows `v25.0`.
The script uses `v27.0` and can be changed with `META_GRAPH_VERSION`. Which versions are live today is **not
checked**.

**Paging.** From https://developers.facebook.com/docs/graph-api/results (read 5 Dec 2026): each page has a `paging`
object with `cursors` and a `next` URL; "If not included, this is the last page of data", and "Stop paging when the
`next` link no longer appears." The script follows `next` and does not store cursors.

**Freshness and limits.** From https://developers.facebook.com/docs/marketing-api/insights/best-practices/ (read
5 Dec 2026): "Insights refresh every 15 minutes and do not change after 28 days of being reported"; "metrics may
continue to update for a couple of days after an ad has completed". So the script re-reads the last three stored
days on every run. Rate limits: "When you exceed that limit, your requests fail", with error code 4; the reference
also lists 613. The script makes one paged request a day and does not retry.

**Attribution.** The same best-practices page says "The default behavior of the API is different from the default
behavior of Ads Manager", and the reference gives the default window as `["7d_click","1d_view"]`. So counts may
not match Ads Manager's exactly; the skill compares each ad with itself, which stays fair.

**Not checked:** the exact `action_type` name for leads or WhatsApp conversations in the owner's account. The script
lists the types it finds and the owner picks.

## Slack (optional)

From https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/ (read 5 Dec 2026): send an HTTP POST
with `Content-type: application/json` and a JSON body with `text`; success is usually HTTP 200 with `ok`. "Your
webhook URL contains a secret. Don't share it online". The channel "cannot override the default channel (chosen by
the user who installed your app)". The owner sets the URL as `SLACK_WEBHOOK_URL`. **Not checked:** the clicks to
create the webhook in Slack.

## Adyntel (optional, costs credits)

From Adyntel's own docs, read 5 Dec 2026: https://docs.adyntel.com/ad-libraries/meta.md and
https://docs.adyntel.com/authorization.md. `POST api.adyntel.com/facebook` with `Content-Type: application/json`;
`api_key` and `email` are required, and "One of facebook_url, company_domain or facebook_page_id is required";
optional `country_code` and `continuation_token`. A 204 response is not charged. The authorization page says the key
goes "as a query string" while its example puts it in a JSON body; the script follows the example. **Not checked:**
which placement works, the exact shape of each ad's `snapshot`, the format of `country_code`, and the credit cost
per page on the owner's plan.

## The file road

No token yet? Run with `--fixture` on the samples: a JSON list of pages shaped like Meta's answer.
