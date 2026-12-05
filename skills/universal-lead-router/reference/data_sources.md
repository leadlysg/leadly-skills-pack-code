# Data sources: what each source sends, and what access it needs

Every fact below comes from the tool maker's own page, read on 5 Dec 2026. Nothing here has been run on a live
account, so every live step is **not checked**. The samples in `samples/` stand in for the real payloads.

## Web form (the main road)

The owner's own form posts JSON to `/form` with a header `X-Form-Secret` that matches `FORM_SHARED_SECRET`. Any
fields are accepted; the router recognises name, email, phone and message by common labels and keeps every other
field as a form answer. A form that cannot post JSON can be handled by its own export: `--form-csv form-export.csv`.
How a given site builder sends a webhook is **not checked**; it differs by builder.

## Meta lead ads (Facebook and Instagram)

**What arrives.** A webhook with `object: page`, an `entry` list with `id` and `time`, and `changes` items with
`field: "leadgen"` and a `value` holding `leadgen_id`, `page_id`, `form_id`, `adgroup_id`, `ad_id` and
`created_time`. The webhook carries **no name, email or answers**, only the lead's ID.

**Reading the lead.** `GET https://graph.facebook.com/v27.0/<LEAD_ID>` with an access token returns `created_time`,
`id`, `ad_id`, `form_id` and `field_data`, a list of `{name, values}`. The router reads `full_name`, `email` and
`phone_number` from it and keeps every other field (such as a custom "which service" question) as an answer. The
exact standard question names are **not checked**: the page's example shows a custom field (`car_make`).

**Access.** For webhooks: `ads_management`, `pages_read_engagement`, `pages_show_list`, and `pages_manage_metadata`.
To read leads: `leads_retrieval` with `ads_management`, `pages_show_list`, `pages_read_engagement`,
`pages_manage_ads`. The token goes in `META_ACCESS_TOKEN`. Getting these through Meta's app review is **not checked**.

Source: https://developers.facebook.com/docs/marketing-api/guides/lead-ads/retrieving (read 5 Dec 2026).

## WhatsApp (Cloud API)

**What arrives.** A webhook with `object: "whatsapp_business_account"` and `changes` items with `field: "messages"`.
The `value` holds `messaging_product`, `metadata` (`display_phone_number`, `phone_number_id`), `contacts` (each with
`profile.name`, `wa_id` and `user_id`) and `messages` (each with `from`, `from_user_id`, `id`, `timestamp`, `type`,
and for text, `text.body`).

**The phone number may be missing.** `user_id` and `from_user_id` are business-scoped user IDs (BSUIDs) and are
always present. `wa_id` and `from` are always present for people without a WhatsApp username, but for people with
one, only "if the phone number is available". Meta advises identifying people by BSUID. The router keeps the BSUID
and does not match such a lead on phone. The format of a BSUID in the samples is invented.

Source: https://developers.facebook.com/docs/whatsapp/cloud-api/webhooks/payload-examples (read 5 Dec 2026).

Only text messages are read. Images, voice notes and other types are listed as "not read".

## The receiver: Meta's webhook rules

- **Verification.** When the webhook is set up, Meta sends a GET with `hub.mode` (always `subscribe`),
  `hub.challenge` and `hub.verify_token`. The endpoint checks the token against the Verify Token typed in the App
  Dashboard (`LEAD_VERIFY_TOKEN`) and returns `hub.challenge`.
- **Signature.** Each POST has `X-Hub-Signature-256: sha256=<signature>`, a SHA256 signature of the payload made with
  the app's App Secret (`META_APP_SECRET`). Meta's words: "You don't have to validate the payload, but you should."
  The receiver always checks it. That the signature is an HMAC of the raw body is how the script computes it; the
  page does not use the word HMAC, so this is **not checked** against a live payload.
- **HTTPS.** The endpoint must use HTTPS with a valid certificate; "Self-signed certificates are not supported."
- **Reply.** Respond to every event notification with `200 OK`.

Source: https://developers.facebook.com/docs/graph-api/webhooks/getting-started (read 5 Dec 2026).

## HubSpot

- **Create a contact:** `POST /crm/v3/objects/contacts`. Email is HubSpot's "primary unique identifier to avoid
  duplicate contacts"; a new contact needs at least one of `email`, `firstname` or `lastname`. Batch endpoints take
  up to 100 records. Source: https://developers.hubspot.com/docs/api-reference/crm-contacts-v3/guide (read 5 Dec 2026).
- **Search:** a POST to the object's search path, shown in the guide as `/crm/objects/2026-09/{object}/search`, with
  `filterGroups` of `{propertyName, operator, value}`; up to 200 per page, 10,000 results per query, five search
  requests per second per account. Source: https://developers.hubspot.com/docs/api-reference/search/guide (read
  5 Dec 2026). Mixing this path with the v3 create path in one script is **not checked**.
- **Merge cannot be undone:** "It's not possible to unmerge records." Source:
  https://knowledge.hubspot.com/records/merge-records (read 5 Dec 2026). The router never merges in HubSpot.
- **The token.** A legacy private app token is sent as `Authorization: Bearer <token>`. Legacy private apps can no
  longer be created from 26 Oct 2026; existing ones keep working
  (https://developers.hubspot.com/docs/apps/legacy-apps/private-apps/overview, read 5 Dec 2026). The replacement,
  Service Keys, is in public beta, made under Settings > Integrations > Service Keys, limited to the scopes chosen,
  and does not support webhooks (https://developers.hubspot.com/changelog/service-keys, read 5 Dec 2026). That a
  Service Key works in the same Bearer header is **not checked**. The scope names for contacts are **not checked**.
- The `phone` property's internal name is **not checked**; `email` and `firstname` are from the contacts guide.

## Not built, from the landing-page line

- **GoHighLevel:** not built; its API is **not checked**. HubSpot is the only CRM the router writes to.
- **Apollo:** not built. Looking a lead up in a data broker adds facts the person never gave, which
  `shared/personal-data.md` rules out.
