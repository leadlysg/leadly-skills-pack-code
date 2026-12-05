# Fix playbook

For each finding: what the fix is, whether the diff makes it, and the exact words to say to the owner. The diff only
makes a change when the right change is certain from the code alone. Everything else is a clear instruction.

## What the diff may change, and nothing else

1. **Remove a repeated tracking line.** When the page's own file holds the same Pixel line or the same `gtag('config')`
   line twice, word for word, the later copy is removed. If the two copies differ, nothing is removed.
2. **Add a lead event on a thank-you page.** When the owner said the lead fires on load and the page's file holds the
   page-view call, the event is added right after it: `fbq('track', 'Lead');` or `gtag('event', 'generate_lead');`.
3. **Correct a campaign-tagged link in the code.** Only when every problem in the link has a certain fix (lower case,
   `_` for spaces, `&` for a second `?`, a clear misspelling). The whole link is replaced with the corrected one.

The diff never adds base code, never adds a value or currency to an event, never touches Tag Manager, and never
deletes a file.

## Wording for each finding

### DOUBLE_FIRE, repeated line in one file

> **Home page: the Meta Pixel counts every visit twice.** Your page sends PageView twice on each load because the
> Pixel line is pasted twice in `index.html` (lines 9 and 13). The diff removes line 13.

### DOUBLE_FIRE, two places

> **Home page: the Meta Pixel counts every visit twice.** One copy is in `index.html` line 9; the other is not in
> the code, so it comes from Tag Manager or a plugin. Keep one and remove the other. If you use Tag Manager, look for
> two tags that load the Pixel.

Never guess which copy to keep when they live in different places. Say where each is.

### SAME_EVENT_ID_TWICE

> **Thank-you page: Lead was sent twice with the same event ID.** Meta documents that a browser event and a server
> event with the same ID are counted once. Two browser events with the same ID are not covered by what I read, so I
> cannot say how they are counted. Worth removing one.

### MISSING_EVENT on a thank-you page

> **Thank-you page: no lead is counted.** The Pixel and GA4 load, but neither sends a lead. The diff adds
> `fbq('track', 'Lead');` and `gtag('event', 'generate_lead');` after the page-view calls in `thank-you.html`. Only
> people who reach this page after an enquiry should see it; if it can be opened directly or bookmarked, leads will
> be over-counted. Tell me if so.

### NO_EVENT or NO_TAG

> **Promo page: nothing is tracked.** Not one Meta or GA4 request when it loads. Visitors from ads to this page are
> invisible. Installing the tags is a separate job: say "make sure every lead gets counted".

### NOT_TESTED_ON_SUBMIT

> **Booking form: the lead fires when the form is sent, which this audit does not do.** The Meta call is in
> `book.html` line 14; no GA4 call was found in the code (it may be in Tag Manager). To test it with one marked test
> enquiry, say "make sure every lead gets counted".

### BROKEN_UTM in the code

> **Offer page: the "Book a slot" link has broken campaign tags.** A second `?`, `Facebook` in capitals, and
> `utm_campain` misspelt. The diff changes it to `...?utm_source=facebook&utm_medium=paid_social&utm_campaign=chem_wash_dec`.

### BROKEN_UTM in an ad link

> **Instagram ad link: no `utm_medium`, and `Instagram` in capitals.** GA4 will show its visits as `(not set)` medium.
> Which medium do you use for paid Instagram? (`paid_social`, as on your Facebook link) Change it in the ad's URL
> parameters in Ads Manager.

Never fill the missing value without the owner's answer. Suggest the one they already use elsewhere.

### UTM_LOST_IN_REDIRECT

> **Facebook ad link: the campaign tags are lost.** `/go/chem-wash?utm_source=facebook...` redirects to `/offer.html`
> with no tags, so these paid visits look like direct visits in GA4. Fix the redirect so it keeps everything after
> the `?`, or point the ad straight at `/offer.html` with the tags.

### OTHER_ID

> **Every page also sends to Pixel 999988887777666, which is not the ID you gave.** Is this an old Pixel, an agency's,
> or a booking widget's? If it is not needed, it can be removed; tell me and I will find it in the code.

### NOT_LOADED

> **`/old-landing.html` did not load (404).** Not judged. If an ad still points here, the visits are lost before any
> tracking can run.

## GA4 and Tag Manager notes

> **GA4, last 28 days: Facebook appears twice,** as `facebook / paid_social` and `Facebook / Paid_Social`, 200
> sessions in all. One of your links uses capitals. Correcting the links fixes new visits; past reports stay split.

> **Tag Manager: two tags look the same and fire on the same trigger:** "Meta Pixel base" and "Meta Pixel base
> (copy)". Compare them and pause one in Tag Manager. I do not change Tag Manager.

## After applying

Run the dry run again and show the before and after for each page. Then remind the owner to publish through their
usual process and to look at their own Events Manager and GA4 real-time report with the page open.
