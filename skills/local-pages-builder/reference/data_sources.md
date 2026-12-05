# Data sources

Where the input comes from, what each file must hold, and the Google pages this skill rests on.

## The four input files (the main road)

All are plain files the owner can make in a spreadsheet and save as CSV (UTF-8). Column names are not case-sensitive.

### services.csv

| Column | Holds | Example |
|---|---|---|
| `service` | The service as customers say it | Aircon servicing |
| `price_from` | The real starting price, in S$, as the owner charges it | S$40 per unit |
| `what_is_included` | One line in the owner's words | Filter wash, coil and drain-pipe flush |

If `price_from` starts with `S$` and a number, the page's markup carries it as an offer in SGD. Otherwise it appears
as text only. A blank price stays blank: never fill it from a competitor or a guess.

### areas.csv

One column, `area`, one area per line: Jurong West, Tampines, Toa Payoh. Use the names customers type, not postal
districts. Every service is paired with every area; a pair with no facts is refused, not hidden.

### facts.csv: the file that decides everything

| Column | Holds |
|---|---|
| `service` | Exactly as in services.csv |
| `area` | Exactly as in areas.csv |
| `kind` | `jobs_done`, `travel_time`, `building_note`, `price_note`, `schedule`, `customer_quote`, `warranty`, `other` |
| `fact` | One true sentence, in the owner's words |
| `permission` | For `customer_quote` only: `yes` if the customer agreed to be quoted on the website |

Good facts are things a customer in that area would want to know and that differ from the next area: jobs done there
in a stated period, which team covers it and on which days, how long the van takes from the workshop, what the homes
or buildings there need, a parking or access charge, a quote from a customer there who agreed to it.

A fact given for every area ("30-day workmanship warranty") is fine to include: it appears on the page but does not
count towards the three.

### The fill-in sheet to offer the owner

When there is no facts file, offer this, one row per service and area:

```
service,area,kind,fact,permission
Aircon servicing,Jurong West,jobs_done,"We serviced ___ units in Jurong West between ___ and ___.",
Aircon servicing,Jurong West,travel_time,"Our van reaches most Jurong West blocks in about ___ minutes from ___.",
Aircon servicing,Jurong West,building_note,"Many homes in Jurong West ___, so we ___.",
```

The blanks are the owner's to fill. A row left with blanks is deleted, not guessed.

### site.json

`business_name`, `phone` (as `+65 6123 4567`), `whatsapp`, `street_address`, `postal_code`, `base_url` (the live site's
address, used for canonical links and the sitemap) and `pages_path` (the folder the pages are served from). A missing
field is left out of the pages and named in the plan.

## The template

Copy one of the site's existing service pages and put these placeholders where the content goes:

`{{service}}`, `{{area}}`, `{{business_name}}`, `{{price_from}}`, `{{what_is_included}}`, `{{phone}}`,
`{{whatsapp}}`, `{{page_url}}`, `{{schema_json}}` (inside a `<script type="application/ld+json">` tag),
`{{area_facts}}` (required: a list of the facts specific to the area), `{{customer_quotes}}`, `{{shared_facts}}`.

The script stops if `{{area_facts}}` is missing, because a page with no place for area facts can only be a doorway
page. For a Markdown or framework site, the template can be a `.md` or component file with the same placeholders;
the script replaces text and does not care about the format. Text is HTML-escaped.

## Google's own pages this skill rests on (read 5 Dec 2026)

| Fact used | Source | Mark |
|---|---|---|
| Doorway abuse: "Doorway abuse is when sites or pages are created to rank for specific, similar search queries", with the examples "Having multiple domain names or pages targeted at specific regions or cities that funnel users to one page" and "Creating substantially similar pages that are closer to search results than a clearly defined, browseable hierarchy" | https://developers.google.com/search/docs/essentials/spam-policies | checked (read) |
| Scaled content abuse: "many pages are generated for the primary purpose of manipulating search rankings and not helping users", including "Using generative AI tools or other similar tools to generate many pages without adding value for users" | same page | checked (read) |
| Helpful content warning signs: "Are you producing lots of content on many different topics in hopes that some of it might perform well in search results?" and "Are you using extensive automation to produce content on many topics?" | https://developers.google.com/search/docs/fundamentals/creating-helpful-content | checked (read) |
| "The Indexing API can only be used to crawl pages with either JobPosting or BroadcastEvent embedded in a VideoObject." | https://developers.google.com/search/apis/indexing-api/v3/quickstart | checked (read) |
| Search Console API `sitemaps.submit`: `PUT https://www.googleapis.com/webmasters/v3/sites/siteUrl/sitemaps/feedpath`, scope `https://www.googleapis.com/auth/webmasters` | https://developers.google.com/webmaster-tools/v1/sitemaps/submit | read; **not checked** on a real account |
| Submitting a sitemap by hand in Search Console (where the button is) | Search Console help | **not checked** |
| How schema.org `Service`, `areaServed` and `Offer` are treated by Google for rich results | not read for this skill | **not checked**: the markup only restates the page's facts; it promises no rich result |

The 3-fact minimum and the 80% threshold are this skill's own rules, not Google's numbers. Google publishes no count
or percentage; say so if the owner asks "is that Google's rule".
