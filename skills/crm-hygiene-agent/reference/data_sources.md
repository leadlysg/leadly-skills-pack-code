# Data sources

Where the CRM data comes from, how the script reads and writes HubSpot, and what has been checked. Every fact about
HubSpot below comes from HubSpot's own pages, read on 5 Dec 2026. Nothing here has been run on a live account yet.

## Road 1: a CSV export (every CRM, the main road)

Ask for contacts, and deals if the business uses deals, with every column. The script finds columns by their
headers, so the owner does not rename anything:

| The script looks for | Header words it accepts |
|---|---|
| Record ID | Record ID, ID, Contact ID, Deal ID |
| Name | First name, Last name, Name, Full name |
| Email | Email, Email address |
| Phone | Phone number, Phone, Contact number; Mobile phone number, Mobile, Handphone, WhatsApp |
| Owner | Contact owner, Deal owner, Owner, Assigned to |
| Dates | Create date; Last activity date, Last activity |
| Deals | Deal name, Deal stage, Pipeline, Amount, Close date |
| Notes | Notes, Message, Enquiry, Remarks |

Export clicks per CRM (HubSpot, GoHighLevel, Zoho, Pipedrive): **not checked**. Ask the owner to use their CRM's own
export of all records and all properties. The labels "Contact owner", "Email", "Phone number", "Mobile phone
number", "Last activity date", "Create date", "Deal stage", "Deal owner", "Close date", "Amount" and "Pipeline" are
HubSpot's default property labels (checked on the two default-property pages below); that they appear as these
exact column headers in an export is **not checked**.

A file export is read only. The script never writes to a CRM it read from a file. The owner applies
`proposals.csv` with their CRM's import or by hand.

## Road 2: HubSpot, read directly

**The token.** The script reads `HUBSPOT_ACCESS_TOKEN` from the environment and sends it as
`Authorization: Bearer <token>`. HubSpot's private apps page says to set the Authorization field to "Bearer
[YOUR_TOKEN]". The same page says legacy private apps can no longer be created from 26 October 2026; existing ones
still work. HubSpot's changelog says **Service Keys** (public beta from 10 February 2026) are meant to replace
legacy private apps for account-level integrations, are created under Settings > Integrations > Service Keys, and
are limited to the scopes chosen. That a service key is sent the same way, as a Bearer header, is **not checked**.
The scope names (for example `crm.objects.contacts.read` and `.write`, and the deals equivalents) are **not
checked**; ask the owner to give read and write access to contacts and deals and nothing else.

**Endpoints the script uses:**

| Job | Request | Status |
|---|---|---|
| Read contacts and deals | `POST /crm/objects/2026-09/{object}/search`, `limit` up to 200 | Path, limit 200 per page, 10,000 results per query and five requests per second per account: checked. The `properties` and `after` paging fields: **not checked** |
| Re-read before writing | `POST /crm/v3/objects/{object}/batch/read` | Exists: checked. Body shape: **not checked** |
| Edit values | `POST /crm/v3/objects/{object}/batch/update`, 100 records per request | Exists and the 100 limit: checked. Body shape `{"inputs":[{"id","properties"}]}`: **not checked** |
| Merge two contacts | `POST /crm/v3/objects/contacts/merge` with `primaryObjectId` (kept) and `objectIdToMerge` | Checked |
| Merge two deals | `POST /crm/v3/objects/deals/merge`, same fields | Checked (the script proposes contact merges only) |

There is no delete request in the script.

**Property names.** `email`, `firstname` and `lastname` appear in HubSpot's contacts guide. `dealname`, `dealstage`,
`pipeline`, `amount`, `closedate` and `hubspot_owner_id` appear in the deals guide. These internal names are **not
checked**: `phone`, `mobilephone`, `createdate`, `notes_last_updated` (used for Last activity date),
`hs_lastmodifieddate`, and `hubspot_owner_id` on contacts. If a read comes back without them, stop and say so;
do not guess other names.

**What HubSpot says about merging.** "It's not possible to unmerge records." The primary record's values take
priority; where it has no value, the other record's value is used. The secondary contact's email is added as a
second email. Records that have been part of 250 or more merges in total cannot be merged again.

**Search limit.** A search returns at most 10,000 results. The script stops at 10,000 and says so; for a bigger
CRM, use the export.

## GoHighLevel and other CRMs

The landing line names the GoHighLevel API. It is not built: no GoHighLevel endpoint has been read or tested, so
GoHighLevel works through the CSV road, proposals only. **Not checked.**

## Sources (read 5 Dec 2026)

- HubSpot contacts API guide: https://developers.hubspot.com/docs/api-reference/crm-contacts-v3/guide
- HubSpot deals API guide: https://developers.hubspot.com/docs/api-reference/crm-deals-v3/guide
- HubSpot CRM search guide: https://developers.hubspot.com/docs/api-reference/search/guide
- HubSpot legacy private apps: https://developers.hubspot.com/docs/apps/legacy-apps/private-apps/overview
- HubSpot Service Keys changelog: https://developers.hubspot.com/changelog/service-keys
- HubSpot merge records: https://knowledge.hubspot.com/records/merge-records
- HubSpot default contact properties: https://knowledge.hubspot.com/properties/hubspots-default-contact-properties
- HubSpot default deal properties: https://knowledge.hubspot.com/properties/hubspots-default-deal-properties
