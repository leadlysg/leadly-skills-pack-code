# Data sources: what the owner provides, and where each fact comes from

Every fact about Meta, Google and Cloudflare in this skill comes from the maker's own documentation, opened on
5 Dec 2026. Nothing here has been run on a live account: each set of clicks is marked **not checked**.

## What the owner provides

| Item | Where it lives | How the skill reads it |
|---|---|---|
| The enquiry form's code | The site's repository or theme files | Read in the editor; changes shown as a diff |
| Meta Pixel ID | Events Manager, the data source's settings (**not checked**) | `META_PIXEL_ID` environment variable or Worker secret |
| Conversions API token | Events Manager, the data source's settings, "Generate access token" (**not checked**) | `META_CAPI_TOKEN`, never in chat |
| Meta test code | Events Manager > Data Sources > your Pixel > Test Events (from Meta's page) | `META_TEST_EVENT_CODE`, for testing only |
| Google Ads customer ID | The 10-digit number in Google Ads, without hyphens | `GOOGLE_ADS_CUSTOMER_ID` |
| Conversion action ID | Google Ads, Goals > Conversions; source "Website (Import from clicks)" (menu path **not checked**) | `GOOGLE_CONVERSION_ACTION_ID` |
| Google OAuth client and refresh token | Google Cloud console, an OAuth client with the Data Manager scope (**not checked**: the owner's set-up clicks) | `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `GOOGLE_OAUTH_REFRESH_TOKEN` |
| Somewhere to run code | The owner's Cloudflare account, or their own server | Worker secrets, or environment variables |

If the owner already has a Conversions API set-up through a partner plug-in or their site builder, say that a second
route would send every enquiry twice, and stop until they choose one.

## Meta (Conversions API)

| Fact used | Source |
|---|---|
| Send with `POST https://graph.facebook.com/{API_VERSION}/{PIXEL_ID}/events?access_token={TOKEN}`; the page's example uses `v27.0` | developers.facebook.com/docs/marketing-api/conversions-api/using-the-api |
| Up to 1,000 events in `data` per request; send soon after the event | same page |
| `test_event_code` from Events Manager's Test Events; remove it in production | same page |
| Required: `event_name`, `event_time` (Unix seconds), `user_data`, `action_source`; `event_source_url` is required for website events; `event_id` is optional but recommended for de-duplication | developers.facebook.com/docs/marketing-api/conversions-api/parameters/server-event |
| `event_time` may be up to 7 days before sending; one older event makes the whole request fail | same page |
| `action_source` value `website` for a conversion made on the website | same page |
| `em`: trim, lower case, SHA-256. `ph`: remove symbols, letters and leading zeros, always include the country code, SHA-256 | developers.facebook.com/docs/marketing-api/conversions-api/parameters/customer-information-parameters |
| Do not hash `client_ip_address`, `client_user_agent`, `fbc`, `fbp`; `client_user_agent` is required for website events | same page |
| Meta's own examples: `John_Smith@gmail.com` gives `62a14e44...0f62f`; `(650)555-1212` with country code 1 gives `e323ec62...3176` | same page |
| De-duplication: the pixel's `eventID` must match the server's `event_id`, and the pixel's event name must match `event_name`; duplicates within 48 hours are discarded; `fbq('track', 'Lead', {}, {eventID: 'EVENT_ID'})` | developers.facebook.com/docs/marketing-api/conversions-api/deduplicate-pixel-and-server-events |

## Google (Data Manager API, enhanced conversions for leads)

| Fact used | Source |
|---|---|
| New set-ups of offline conversions or enhanced conversions for leads should use the Data Manager API; the Google Ads API route (`ConversionUploadService.UploadClickConversions`) is for existing integrations on the allowlist | developers.google.com/google-ads/api/docs/conversions/upload-offline |
| Send with `POST https://datamanager.googleapis.com/v1/events:ingest`, scope `https://www.googleapis.com/auth/datamanager`; at most 2000 events per request; `validateOnly` checks without sending | developers.google.com/data-manager/api/reference/rest/v1/events/ingest |
| Destination: `operatingAccount` (`GOOGLE_ADS`, 10-digit ID), `loginAccount`, `productDestinationId` = a conversion action of type `UPLOAD_CLICKS` | developers.google.com/data-manager/api/devguides/events/google-ads/offline/send-events |
| Event: `eventTimestamp` and `eventSource` required; `transactionId` de-duplicates within one conversion action (first one wins); at least one identifier: `adIdentifiers` (such as `gclid`), session attributes, `userData` or the device IP | same page |
| Google's examples: `john.smith@EXAMPLE.COM` gives `8E621E3D...022A0`; `+1 (800) 555-0199` gives `78724165...20B90` | same page |
| Email: lower case; remove whitespace; for `gmail.com` and `googlemail.com` remove dots and anything from `+` before the `@`; other domains keep them. Phone: E.164 with `+` and country code. SHA-256, hex (case does not matter for hex) | developers.google.com/data-manager/api/devguides/concepts/formatting |
| Consent: `adUserData` and `adPersonalization`, each `CONSENT_GRANTED`, `CONSENT_DENIED` or `CONSENT_STATUS_UNSPECIFIED`; per event or per request | developers.google.com/data-manager/api/reference/rest/v1/Consent and the ingest page |
| Refresh an access token: `POST https://oauth2.googleapis.com/token` with `client_id`, `client_secret`, `refresh_token`, `grant_type=refresh_token` | developers.google.com/identity/protocols/oauth2/web-server |

## Cloudflare Workers

| Fact used | Source |
|---|---|
| Secrets reach the Worker through `env` in `fetch(request, env, ctx)`; add with `npx wrangler secret put <KEY>` (deploys at once) or the dashboard; `.dev.vars` or `.env` for local work | developers.cloudflare.com/workers/configuration/secrets/ |
| `crypto.subtle.digest('SHA-256', ...)` and `crypto.randomUUID()` are available | developers.cloudflare.com/workers/runtime-apis/web-crypto/ |
| `CF-Connecting-IP` carries the visitor's IP address | developers.cloudflare.com/fundamentals/reference/http-headers/ (written for traffic to an origin; on a Worker's incoming request: **not checked**) |

## Not checked

- Every click path in Events Manager, Google Ads and Google Cloud console.
- `ctx.waitUntil` in a Worker; `wrangler.toml` keys beyond `name` and `main`.
- Google's age limit for importing an enquiry, and how a Google tag conversion and an imported one for the same
  enquiry are counted together.
- Whether either platform's reports show a change for a business with few enquiries.
