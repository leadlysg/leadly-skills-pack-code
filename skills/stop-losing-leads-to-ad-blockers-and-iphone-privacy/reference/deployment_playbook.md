# Deployment playbook: from dry run to live

The order of work, what the owner says yes to at each step, and how to undo it. Steps that need a click in a
platform's own screens are **not checked**: they are written from the platform's documentation, not run.

## Stage 0: Decide whether this is worth doing

Say plainly, before any work:

- **It needs code access and a place to run code.** A Cloudflare Worker on the owner's own account, or their own
  server. With neither, stop.
- **It needs a consent question on the form.** Without one, every enquiry is held back and nothing is gained.
- **It does not make more leads.** It lets Meta and Google see more of the leads the owner already gets. With very
  few enquiries a week, the owner may not see a difference in the platforms' reports for weeks.

If any of these stop the job, give that one line and offer the closing skill instead.

## Stage 1: Dry run on the owner's machine (no yes needed)

1. Copy a few enquiries into a file in the shape of `samples/enquiries.json`. If the owner has none to hand, run
   the sample file.
2. Run `python3 scripts/build_payloads.py enquiries.json`. It sends nothing and makes no network call.
3. Show the report as in `output_format.md`. Fix anything held back for a reason the owner can change (most often:
   no consent question, or the page not yet making an event ID).

## Stage 2: The page change (yes 1)

1. Adapt `templates/page-snippet.html` to the owner's form: the form selector, the email and phone field names, and
   the consent tick box.
2. Show the change as a diff. Point out the two things it does: fires the pixel's `Lead` with an event ID, and posts
   the enquiry to the Worker address.
3. If the pixel already fires `Lead` elsewhere (a plug-in, Tag Manager), say so: that one must be removed or given
   the same event ID, or Meta counts twice. Do not remove it without a yes.
4. Apply only after the owner says yes. Do not publish the site in the same step; publishing is going live.

## Stage 3: The Worker, with sending off (yes 2)

1. Put `templates/worker.js` and `templates/wrangler.toml` in a new folder. Set `ALLOWED_ORIGIN` to the owner's site
   exactly as the browser sends it (scheme and host, no trailing slash).
2. The owner adds each key as a secret themselves, so it never passes through the chat:
   `npx wrangler secret put META_CAPI_TOKEN`, and the same for each name in the Worker's header. Cloudflare's
   documentation says `wrangler secret put` deploys a new version at once, so treat this step as going live and get
   the yes first.
3. Deploy with `SEND = "false"`. The Worker now answers each enquiry with the payloads it would send. Submit one test
   enquiry from the owner's own details, marked "TEST please ignore", and read the answer in the browser's network
   panel.

## Stage 4: Test events (yes 3)

1. **Meta:** in Events Manager, open the pixel's Test Events and copy the test code (**not checked**: the screen).
   Set it as the secret `META_TEST_EVENT_CODE`. Turn `SEND` to `"true"` for the test only. Submit one test enquiry.
   Meta shows test events in that window; remove the code afterwards, as Meta's page says.
2. **Google:** put the test enquiry in a file and run
   `python3 scripts/build_payloads.py test.json --send --confirm-send yes --test`. With `--test`, Google receives
   the payload with `validateOnly: true` (checked, not recorded), and Meta receives it only if `META_TEST_EVENT_CODE`
   is set. This is a call to both platforms with the owner's keys, so it is part of this yes.
3. Delete the test enquiry from the owner's inbox or CRM.

## Stage 5: Turn sending on (yes 4)

Say exactly: "From now on, each enquiry with a yes to ad use goes, hashed, to Meta and Google from your Worker.
To stop it, set SEND to false and deploy." Then set `SEND = "true"` and deploy.

## Stage 6: Check after 48 hours

- **Meta:** Events Manager, the pixel's overview: `Lead` should show both browser and server, with de-duplication
  (**not checked**: where these appear).
- **Google:** the enhanced conversions for leads diagnostics for the conversion action. Google says imported
  conversions can take up to three hours to show for last-click attribution, and are reported on the date of the
  ad click, not the date sent.
- If Google counts the same enquiry from both a Google tag conversion and this import, tell the owner to decide
  which one their bidding should use (**not checked**: the setting's name and place).

## Undo

| To undo | Do |
|---|---|
| Server sending | Set `SEND = "false"` and deploy. Nothing else changes |
| The Worker | Delete it in Cloudflare (**not checked**: the screen) |
| A key | Remove it with `npx wrangler secret delete <KEY>`, and revoke the token in Meta or Google |
| The page change | Revert the diff |

Events already sent cannot be taken back from Meta. Google offers conversion adjustments; this skill does not make
them.
