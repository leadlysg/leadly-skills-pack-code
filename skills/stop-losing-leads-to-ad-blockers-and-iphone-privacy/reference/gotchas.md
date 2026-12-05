# Gotchas

The mistakes that make server-side sending count twice, match nothing, or leak a customer's details.

---

## Gotcha: a new event ID on the server

**Why it matters:** Meta drops the second copy only when the pixel's `eventID` and the server's `event_id` are the
same. If the Worker makes its own ID, every enquiry the pixel also caught is counted twice, and the ads learn from
inflated numbers.

### Bad

```js
event_id: crypto.randomUUID()   // made in the Worker
```

### Good

```js
// page: one ID, used twice
fbq('track', 'Lead', {}, { eventID: eventId });   // and posted to the Worker as event_id
```

---

## Gotcha: the pixel fires Lead somewhere else too

**Why it matters:** A plug-in or Tag Manager may already fire `Lead` on the thank-you page with no event ID. That
copy cannot be matched, so Meta counts it and the server's copy.

### Bad

```
Added the snippet. (The theme still fires fbq('track','Lead') on /thank-you.)
```

### Good

```
The thank-you page also fires Lead without an ID. The diff removes it there; the submit now fires it with the ID.
```

---

## Gotcha: hashing a raw phone number

**Why it matters:** `9123 4567`, `+65 9123 4567` and `6591234567` give three different hashes. Only the normalised
form can match, and nobody can see the mistake once it is hashed.

### Bad

```
sha256("9123 4567")
```

### Good

```
Meta:   sha256("6591234567")    Google: sha256("+6591234567")
```

---

## Gotcha: one email rule for both platforms

**Why it matters:** Google removes the dots and any `+` part in Gmail addresses before hashing; Meta's page does not
say to. Using one rule for both makes one of them wrong for every Gmail customer.

### Bad

```
em and emailAddress both = sha256("mei.ling.tan@gmail.com")
```

### Good

```
Meta em:            sha256("mei.ling.tan@gmail.com")
Google emailAddress: sha256("meilingtan@gmail.com")
```

---

## Gotcha: treating a blank consent as a yes

**Why it matters:** An old form, a broken tick box or a missing field gives a blank. Sending on a blank sends
customers' details to ad platforms without their agreement.

### Bad

```
consent: ""  ->  sent (no "no" recorded)
```

### Good

```
consent: ""  ->  held back: no consent recorded. A blank is not a yes.
```

---

## Gotcha: one old enquiry sinks the whole batch

**Why it matters:** Meta refuses the whole request if any event in it is more than 7 days old. A backlog sent with
today's enquiries loses today's enquiries too.

### Bad

```
Sent 40 enquiries from the last month to Meta in one request.
```

### Good

```
3 enquiries are older than 7 days: held back from Meta, sent to Google only. 37 sent to Meta.
```

---

## Gotcha: a key in the chat, the code or the log

**Why it matters:** A Conversions API token lets anyone send events into the owner's pixel. In a chat, a commit or a
Worker log it is exposed for good.

### Bad

```toml
[vars]
META_CAPI_TOKEN = "EAAB..."
```

### Good

```
npx wrangler secret put META_CAPI_TOKEN      (the owner types it; the Worker logs status codes only)
```

---

## Gotcha: sending more than the job needs

**Why it matters:** The form holds a name, a message, an area. None of it helps matching, and every extra field is
more of a customer's data in another company's hands.

### Bad

```
custom_data: { "message": "Two aircon units in Tampines...", "name": "Mei Ling" }
```

### Good

```
Only the hashed email and phone, browser details, cookies, page link, time, event ID (and consent for Google).
```

---

## Gotcha: promising more leads

**Why it matters:** Server sending changes what the platforms can see, not how many people enquire. An owner told
"this will bring more leads" judges the work on the wrong number.

### Bad

```
This will recover the leads ad blockers are costing you.
```

### Good

```
Meta and Google will see more of the enquiries you already get. Your enquiry count stays the same.
```
