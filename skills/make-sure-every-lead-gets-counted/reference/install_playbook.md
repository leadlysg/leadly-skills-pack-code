# Install playbook: four kinds of site

The installer (`scripts/install_tags.py`) edits HTML files in a folder. That covers a static site, an exported
theme and most template folders. For the other kinds of site the skill does the same thinking, gives the exact code
from the dry-run diff, and tests the result in the browser. Every route ends with the same test (SKILL.md Step 6).

## Route 1: a static site or a repository (the main road)

1. Copy the plan from `samples/count-plan.json`; fill in the IDs, the pages and the actions.
2. List every page the site has, not only the home page. A pixel on the home page alone misses the thank-you page,
   which is where the lead is counted.
3. Run the dry run. Read each page's notes:
   - **ADD**: new code; show the lines.
   - **FIX**: the installer removes a second copy of the same pixel.
   - **ASK**: a different pixel or Google ID, a Google tag loaded twice, or an event already firing. The owner
     decides. Never remove someone else's ID on a guess.
4. After a yes, run with `--apply`. Run the dry run again: it must say there is nothing to change.
5. If the site is in git, the change is now a normal code change: the owner (or their usual process) reviews,
   commits and deploys it. Deploying is the owner's step, or a separate yes.
6. Serve the changed folder on the owner's computer (`python3 -m http.server 8000` in the folder) and test it at
   `http://localhost:8000/` before it goes live.

If the site uses shared templates (one header file for every page), put the base codes in the shared header once,
and the event code only in the thank-you page or the template for it. Running the installer on every built page
of a generated site works but is undone at the next build: change the template instead and say so.

## Route 2: WordPress

**not checked** on a real WordPress site. The skill does not log in to WordPress.

- If the owner or their developer has the theme files, use Route 1 on the theme's header file and thank-you
  template, in a child theme so an update does not wipe it.
- If they use a plugin that inserts code into the header, paste the two base codes from the dry-run diff there,
  and the event code into the thank-you page only.
- If an existing plugin already installs the Meta Pixel or Google Analytics, do not add a second copy: either the
  plugin does it or the code does. Two of them is the commonest double count. Ask which they want to keep.
- After any change, clear the site's cache plugin, if any, before testing. A cached page shows the old code.

## Route 3: Wix, Squarespace, Shopify and other builders

**not checked** on any builder. Builders usually have a setting for code in the header or for "tracking" and some
have their own Meta and Google connections. The skill:

1. Tests the live site as it is (Step 2) and reports what fires.
2. Gives the base codes and the event code from the dry-run diff, each with one line on where it belongs (every
   page's header, or only the thank-you page).
3. Warns: if the builder's own Meta or Google connection is switched on, adding the code by hand counts everything
   twice. Use one or the other.
4. After the owner pastes it, tests the live site again.

Never ask for the builder's password. The owner pastes; the skill tests.

## Route 4: Google Tag Manager

Use this when the owner already runs Tag Manager, or has many tags to manage. Put `gtm_id` in the plan. The
installer then adds only the container at the top of `<head>` (source 9 in `data_sources.md`), and each action's
code becomes one data layer push:

```
dataLayer.push({event: "generate_lead", event_id: id});
```

Inside Tag Manager the owner (or the skill, talking them through it) sets up, by hand:

1. a Google tag with their `G-` ID, fired on all pages;
2. the Meta Pixel base code as a Custom HTML tag on all pages;
3. a Custom Event trigger for each data layer event name (source 10);
4. for each trigger, a GA4 event tag and a Custom HTML tag with the Meta event, using the `event_id` from the data
   layer as Meta's `eventID`.

Tag Manager's own screens and tag types are **not checked** here. Use Preview (Tag Assistant, source 11) to watch
each trigger fire, then publish the container only after the owner's yes: publishing is going live.

Never mix routes for the same event: if the Lead event is in Tag Manager, it is not also in the page code.

## When the form shows its thanks on the same page

The installer will not guess where a form's success code is. Find the place where the site shows the success
message (often a `.then(...)` after a `fetch`, or a form service's "on success" setting) and add, there only:

```
var id = 'lead-' + Date.now() + '-' + Math.random().toString(36).slice(2, 10);
if (window.fbq) fbq('track', 'Lead', {}, {eventID: id});
if (window.gtag) gtag('event', 'generate_lead', {});
```

Show it as a diff, wait for the yes, then test with one test enquiry (it is the only way to reach that code).
