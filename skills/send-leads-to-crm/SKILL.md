---
name: send-leads-to-crm
description: "Load a sheet of prospects or leads into a GoHighLevel sub-account as contacts, creating new ones and updating ones already there, with tags, after showing the first three and getting a yes. Use it when the person says 'send leads to my CRM', 'import prospects into GoHighLevel', 'add these to HighLevel', 'load the sheet into the CRM', or 'create contacts from this list'. Needs a GoHighLevel Private Integration token for the sub-account in GHL_API_KEY and the sub-account's location ID in GHL_LOCATION_ID. Uses the sheets from prospect-list and find-prospect-emails, and runs those first if missing."
metadata:
  version: 0.5.1
---

# Send leads to my CRM

You match the sheet's columns to GoHighLevel's contact fields, show the first three contacts exactly as they will be
saved, and on a yes create or update every contact and tag it. You never send a message.

## The one tool

**GoHighLevel**, through its API (`https://services.leadconnectorhq.com`), with a Private Integration token made inside
the person's own sub-account. If it is not set up, nothing else is used in its place.

## Before starting: check the token

Check, without printing them, that `GHL_API_KEY` and `GHL_LOCATION_ID` are set in the environment or in `.env` in the
working folder:

```
for k in GHL_API_KEY GHL_LOCATION_ID; do (test -n "$(printenv $k)" || grep -qs "^$k=" .env) && echo "$k set" || echo "$k missing"; done
```

If either is missing, say this and stop:

> This needs a Private Integration token from your GoHighLevel sub-account (not the agency). In the sub-account, open
> Settings, then Private Integrations, create a new integration with the scopes to view and edit contacts
> (`contacts.readonly`, `contacts.write`) and to view custom fields (`locations/customFields.readonly`), and copy the
> token. The location ID is the code after `/location/` in the address bar when you are in that sub-account. Add two
> lines to a file named `.env` in this folder: `GHL_API_KEY=` and `GHL_LOCATION_ID=`, each followed by its value. Do
> not paste them here. Tell me when they are saved.

Never ask for the token in the chat. Never print it. Send it as `Authorization: Bearer <token>`, with the header
`Version` set to the value GoHighLevel's API documentation lists for each call (`2021-07-28` was accepted in use in
December 2026; if a call is refused for its version, check https://marketplace.gohighlevel.com/docs/ and use the
listed value). Use `curl`, or set a normal `User-Agent` header in code: GoHighLevel's front door has refused Python's
default one with a bare 403.

Then one free read: `GET /locations/<GHL_LOCATION_ID>`. Say the sub-account's name. If it is refused, say the token or
location ID was not accepted and stop.

## What this job needs

1. Look for the newest `prospects-*-emails.csv` in the working folder (from find-prospect-emails), else the newest
   `prospects-*.csv` (from prospect-list). If neither exists, say so and run the prospect-list skill's steps first, in
   this chat. If only the plain prospect sheet exists, ask whether to find emails first (find-prospect-emails).
2. Ask these **one at a time**, and nothing else:
   1. Which rows? [all rows with a working email or a phone]
   2. Which tags? [`prospect`, `<trade>`, `<area>`, `<YYYY-MM>`]
   3. Do any workflows in this sub-account start when a contact is created or gets a tag? If you are not sure, check
      Automation, Workflows. [not sure: I will use only new tags no workflow uses]
3. Read the sub-account's custom fields (`GET /locations/<GHL_LOCATION_ID>/customFields`, free) so columns like
   website or audit page address can go into an existing field. Do not create fields without a separate yes.

## The map

Show the column map as a table and ask "Change anything?":

| Sheet column | GoHighLevel field |
|---|---|
| name | `companyName` (and `name` when no person's name is known) |
| email (Works only) | `email` |
| phone_e164 | `phone` (E.164, with country code) |
| website | `website` |
| address | `address1` |
| rating, review_count, maps_url, page_address | an existing custom field each, or left out |
| (fixed) | `source`: `prospect-list <date>` |

## The first three, then the yes

Show the first three contacts exactly as they will be sent (field by field), and say what will happen:

> I will create or update N contacts in the sub-account `<name>`, matched by email or phone under your duplicate
> settings, and add the tags `<tags>` to each. Existing contacts keep their other tags. No message, email or SMS is
> sent by me. If a workflow starts on these tags or on new contacts, it will run. Go ahead? [yes / no]

Wait for a clear yes. GoHighLevel's plan has no per-contact charge from this skill; messages a workflow sends may cost
(check your plan at https://www.gohighlevel.com/pricing).

## Steps (after the yes)

1. For each row: `POST /contacts/upsert` with `locationId` and the mapped fields. Do **not** put `tags` in the upsert:
   on an update it replaces all the contact's tags. Read the answer's `new` field (created or updated) and the
   contact's `id`.
2. Then `POST /contacts/<id>/tags` with `{"tags": [...]}`: this adds tags and keeps the ones already there.
3. Pace the writes: on a `429` (too many requests, about a dozen writes a minute has triggered it), wait 30 seconds and
   retry that row. Stop on any other error and say which row.
4. Write each row's outcome as you go, so a stopped run can resume without doubling.

## Output

`crm-import-<YYYY-MM-DD>.csv` in the working folder: the rows sent, plus `contact_id, created_or_updated, tags_added,
error`. Never write the token into it.

## Rules that never bend

- **One tool.** GoHighLevel, the person's own sub-account token. No token, no run.
- **Keys stay out of the chat.** Never ask for one, never print one.
- **Nothing is written to the CRM without a yes**, after the map, the first three and the exact effect are shown.
- **Nothing is sent.** Never call a messaging, email or conversation endpoint. Warn about workflows before the yes.
- **No tag is removed, no contact is deleted, no field is created** without its own yes.
- **One question at a time**, with a suggested answer in brackets.

## Hand over

End every run in this order, in twelve lines or fewer:

1. **What you have now**: the file name, contacts created, contacts updated, rows skipped and why.
2. **What needs you**: rows that failed, columns left out of the map, any workflow that may have started.
3. **Next**: offer a smart list filter for the tag so they can work the list in GoHighLevel. One short question they
   can answer with "go".
