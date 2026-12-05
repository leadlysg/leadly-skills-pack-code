# Data sources

Where the audit's input comes from, what the script reads, and every fact about Meta's and Google's tools with the page
it was read from. All pages below were opened on **5 Dec 2026**. Nothing here has been run on a live account.

## The plan file (the main road)

The owner types a short list; the skill writes it as `plan.json`:

```json
{
  "meta_pixel_id": "111122223333444",
  "ga4_id": "G-TEST12345",
  "pages": [
    {"url": "https://www.example.com/", "expect": {"meta": ["PageView"], "ga4": ["page_view"]}},
    {"url": "https://www.example.com/thank-you", "expect": {"meta": ["PageView", "Lead"], "ga4": ["page_view", "generate_lead"]}},
    {"url": "https://www.example.com/book", "fires": "on_submit", "expect": {"meta": ["Lead"], "ga4": ["generate_lead"]}}
  ],
  "ad_links": ["https://www.example.com/offer?utm_source=facebook&utm_medium=paid_social&utm_campaign=dec_offer"]
}
```

- `expect` lists only what the owner says should fire. An event not listed is never called missing.
- `fires: on_submit` marks a page whose lead fires when the form is sent; the audit only says where the call is.

**Where the owner finds the IDs.** In Meta Events Manager and in GA4's admin screens. The clicks are **not checked**.
If the owner does not know, the audit lists the IDs it sees on their pages and asks which are theirs.

**Ad links.** Copied from each ad's website link and URL parameters in Meta Ads Manager and Google Ads. The clicks are
**not checked**.

**The site's code.** A folder on this machine (a repository, or a theme downloaded from the host). The script reads
`.html`, `.js`, `.jsx`, `.ts`, `.tsx`, `.vue`, `.php`, `.liquid` and similar files, and skips `node_modules`,
`.git`, `dist` and `build`. A page-builder site with no code to download is fine: the fixes come as instructions.

## What the browser records (Meta Pixel)

| Fact | Source | Status |
|---|---|---|
| The Pixel's image request is `https://www.facebook.com/tr?id={pixel-id}&ev={standard-event}`; `id` is the Pixel ID, `ev` the event name; custom data goes in `cd[...]` | https://developers.facebook.com/docs/meta-pixel/advanced/ | checked (docs read) |
| Standard events include `Lead`, `Contact`, `Schedule`, `SubmitApplication`, `CompleteRegistration`, `ViewContent`, `Purchase` | https://developers.facebook.com/docs/meta-pixel/reference | checked (docs read) |
| De-duplication: the Pixel's `eventID` (fourth argument of `fbq('track', ...)`) must match the Conversions API's `event_id`, and the event name must match `event_name`; matching events within 48 hours are counted once | https://developers.facebook.com/docs/marketing-api/conversions-api/deduplicate-pixel-and-server-events/ | checked (docs read) |
| The Conversions API sends events from the advertiser's server | https://developers.facebook.com/docs/marketing-api/conversions-api | checked (docs read) |
| The JavaScript Pixel sends the event ID as `eid` in its request, and sends some hits by POST | none found | **not checked**: the script reads `eid` from query or body |
| Two browser events with the same `eventID` are counted once | none found (the page above covers Pixel plus server) | **not checked**: reported as "may be counted once" |
| Event names are case sensitive | not stated on the pages read | **not checked** |

## What the browser records (GA4)

| Fact | Source | Status |
|---|---|---|
| Google Analytics sends data to `*.google-analytics.com` (and, with Ads features, `*.google.com`, `*.g.doubleclick.net`) | https://developers.google.com/tag-platform/security/guides/csp | checked (docs read) |
| The browser request path is `/g/collect` with `tid` (the ID) and `en` (the event name), sometimes several events in one POST body | Google community threads only | **not checked** on a Google documentation page |
| The tag ID looks like `G-XXXXXX`; one snippet can serve several destinations; the page notes `config` is deprecated but keeps working | https://developers.google.com/tag-platform/gtagjs/reference | checked (docs read) |
| `generate_lead` is the recommended event for a lead, sent as `gtag("event", "generate_lead", {...})`; `currency` is needed whenever `value` is set | https://developers.google.com/analytics/devguides/collection/ga4/reference/events | checked (docs read) |

## Campaign tags (UTM)

| Fact | Source | Status |
|---|---|---|
| GA4 reads `utm_id`, `utm_source`, `utm_medium`, `utm_campaign`, `utm_source_platform`, `utm_term`, `utm_content`, `utm_creative_format`, `utm_marketing_tactic` | https://support.google.com/analytics/answer/10917952 | checked (docs read) |
| Always use `utm_source`, `utm_medium` and `utm_campaign`; missing ones show as `(not set)` | same page | checked (docs read) |
| Values are case sensitive (`google` and `Google` are different); lower case is recommended | same page | checked (docs read) |
| Spaces become `_` in the suggested fix | house style of this skill, not a Google rule | stated as ours |

## Optional reads (keys from the environment)

| Fact | Source | Status |
|---|---|---|
| `POST https://analyticsdata.googleapis.com/v1beta/{property}:runReport`, scope `analytics.readonly`; body `dateRanges`, `dimensions`, `metrics`; response `dimensionHeaders`, `metricHeaders`, `rows`, `rowCount` | https://developers.google.com/analytics/devguides/reporting/data/v1/rest/v1beta/properties/runReport and .../RunReportResponse | checked (docs read) |
| Dimensions `sessionSource`, `sessionMedium`, `sessionCampaignName`; metric `sessions` | https://developers.google.com/analytics/devguides/reporting/data/v1/api-schema | checked (docs read) |
| Inner row shape `dimensionValues[].value`, `metricValues[].value` | not on the page read | **not checked** (the fixture assumes it) |
| `GET https://tagmanager.googleapis.com/tagmanager/v2/{parent}/tags` and `.../triggers`, scope `tagmanager.readonly` | https://developers.google.com/tag-platform/tag-manager/api/reference/rest/v2/accounts.containers.workspaces.tags/list and .../triggers/list | checked (docs read) |
| Tag fields `tagId`, `name`, `type`, `firingTriggerId`, `parameter`, `paused` | https://developers.google.com/tag-platform/tag-manager/api/reference/rest/v2/accounts.containers.workspaces.tags | checked (docs read) |
| The list response holds the tags in a `tag` array; `parameter` has `key` and `value` | not on the pages read | **not checked** (the fixture assumes it) |
| How to get `GOOGLE_OAUTH_ACCESS_TOKEN` | not covered | **not checked**: the owner or their developer sets it |

Environment variables: `GOOGLE_OAUTH_ACCESS_TOKEN`, `GA4_PROPERTY_ID`, `GTM_WORKSPACE_PATH`
(`accounts/<id>/containers/<id>/workspaces/<id>`). Never printed.

## Not used

The landing page lists the Meta Conversions API. This skill does not call it: an audit from the browser cannot see
what a server sends. It uses Meta's de-duplication rule above to judge event IDs, and points to **Stop Losing Leads to
Ad Blockers & iPhone Privacy** for server-side sending.
