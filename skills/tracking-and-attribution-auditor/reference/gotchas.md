# Gotchas

The mistakes that make a tracking audit wrong. Each one either tells the owner their tracking is broken when it is
not, or that it works when it does not.

---

## Gotcha: a page that did not load reported as "no tracking"

**Why it matters:** A 404, a timeout or a site that blocks headless browsers sends nothing. Calling that "no Pixel"
sends the owner to install a tag that may already be there.

### Bad

```
/old-landing.html: no Meta Pixel, no GA4. Install both.
```

### Good

```
/old-landing.html did not load (404): not judged. If an ad still points here, those clicks are lost.
```

---

## Gotcha: a form-send lead called "missing"

**Why it matters:** Many sites fire `Lead` when the form is sent, not on a thank-you page. A page load never shows it.
Calling it missing makes the owner add a second lead event, and now every lead counts twice.

### Bad

```
/book.html: Lead event missing. Add fbq('track', 'Lead') to the page.
```

### Good

```
/book.html: the lead fires when the form is sent, which this audit does not do. The Meta call is in book.html
line 14. Not tested.
```

---

## Gotcha: adding a lead event to a page anyone can open

**Why it matters:** If the thank-you page is linked from the menu, bookmarked, or shown after a newsletter sign-up,
a lead event on load counts people who never enquired.

### Bad

```
Added fbq('track', 'Lead') to /thank-you.html. Done.
```

### Good

```
The diff adds the lead event on /thank-you.html. Can this page be opened without sending an enquiry? If so, tell
me before applying.
```

---

## Gotcha: inventing a campaign value

**Why it matters:** `utm_medium` is the owner's naming. A guessed `social` next to their existing `paid_social`
creates a third row in GA4 and splits the numbers again.

### Bad

```
Fixed: added utm_medium=social to the Instagram link.
```

### Good

```
The Instagram link has no utm_medium. Which do you use for paid Instagram? (paid_social, as on your Facebook link)
```

---

## Gotcha: the audit's own visits polluting the owner's reports

**Why it matters:** Loading pages with real tags sends real page views to the owner's Pixel and GA4. Ten audit runs
on six pages is sixty fake visits, some from "Facebook" because the ad links carry tags.

### Bad

```
page.goto(url)   # tag requests go straight to Meta and Google
```

### Good

```
Requests to facebook.com/tr and *.google-analytics.com/g/collect are recorded and answered inside the browser.
They never reach Meta or Google.
```

---

## Gotcha: "fixed" before the owner published

**Why it matters:** `--apply` changes files in a folder. The live site still has the double Pixel until the owner
publishes. Saying "fixed" stops them looking.

### Bad

```
Applied. Your tracking is fixed.
```

### Good

```
Applied to site/. The live site changes when you publish. After that, I will run the audit again on the live pages.
```

---

## Gotcha: removing the wrong copy of a double

**Why it matters:** When one copy is in the theme and one is in Tag Manager, deleting the theme copy may remove the
one with the right ID or the event ID used for server-side de-duplication.

### Bad

```
Removed the Pixel from header.php (the other copy is somewhere else).
```

### Good

```
One copy is in header.php line 22; the other is not in the code, so it comes from Tag Manager or a plugin. Keep
one; I have not changed either.
```

---

## Gotcha: two spellings in GA4 treated as two channels

**Why it matters:** `Facebook / Paid_Social` and `facebook / paid_social` are the same ads. Comparing them as two
channels gives the owner a false winner.

### Bad

```
facebook/paid_social: 140 sessions. Facebook/Paid_Social: 60 sessions, much weaker.
```

### Good

```
Facebook appears twice because of capital letters: 200 sessions in all. Fix the links; past reports stay split.
```
