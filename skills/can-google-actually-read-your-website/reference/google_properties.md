# Google's properties for the types this skill checks

Read this at Step 3 when you explain a result or write a fix. Everything here comes from Google's own pages or
schema.org, opened on **5 Dec 2026**. If a page has changed since, the page wins: open it again before arguing with
the owner's developer.

## LocalBusiness (and every subtype)

Source: https://developers.google.com/search/docs/appearance/structured-data/local-business (read 5 Dec 2026).

| Property | Google's status | What the script checks |
|---|---|---|
| `name` | **Required** | present and not empty |
| `address` (PostalAddress) | **Required** | present, and an object, not a line of text |
| `address.streetAddress`, `addressLocality`, `addressRegion`, `postalCode`, `addressCountry` | Google: "include as many properties as possible" | lists the parts not given, as a note |
| `telephone` | Recommended; "include the country and area codes" | notes a number with no `+65` |
| `url` | Recommended | listed if missing |
| `geo.latitude`, `geo.longitude` | Recommended; at least 5 decimal places | listed if missing; notes fewer than 5 places |
| `openingHoursSpecification` | Recommended | listed if missing |
| `priceRange` | Recommended; under 100 characters | listed if missing |
| `aggregateRating`, `review` | Only for sites that review *other* businesses | not asked for |
| `menu`, `servesCuisine` | Food businesses only | not asked for |

Google also says: use the most specific LocalBusiness subtype (for example `HVACBusiness`, `Plumber`, `Electrician`),
several may be listed as an array, and `additionalType` is not supported. The list of subtypes in
`scripts/schema_types.json` was built from schema.org's own vocabulary file,
https://schema.org/version/latest/schemaorg-current-https.jsonld (schema.org V30.1, read 5 Dec 2026): 131 types
under LocalBusiness, and 36 other Organization types.

## Organization

Source: https://developers.google.com/search/docs/appearance/structured-data/organization (read 5 Dec 2026).

Google: "There are no required properties; instead, we recommend adding as many properties that are relevant to your
organization." So an Organization block never fails on missing properties here. The script lists the common ones
that are absent: `name`, `url`, `logo`, `address`, `telephone`, `email`, `sameAs`, `description` (Google's full
recommended list also has `legalName`, `alternateName`, `contactPoint`, `foundingDate`, `numberOfEmployees`, tax and
registry numbers and others). For a local business, Google's Organization page points back to LocalBusiness.

## FAQPage

Source: https://developers.google.com/search/updates (Search Central changelog, read 5 Dec 2026). The old FAQ page,
https://developers.google.com/search/docs/appearance/structured-data/faqpage, no longer holds the documentation.

- 8 May 2026: "This feature will no longer appear in Google Search starting May 7, 2026."
- 15 Jun 2026: "Removed documentation for the FAQ rich result feature." and "The FAQ rich result feature is no longer
  shown in Google Search results".

Google does not say whether to remove FAQ markup. So: an FAQ block is checked only for schema.org's shape (a
`mainEntity` list of `Question` items, each with `name` and an `acceptedAnswer` of type `Answer` with `text`;
https://schema.org/FAQPage and https://schema.org/Question, read 5 Dec 2026). A broken shape is a **WARN**, not a
fail, and the owner is told that FAQ markup no longer earns a Google rich result.

## Rules that apply to every type

Source: https://developers.google.com/search/docs/appearance/structured-data/sd-policies (read 5 Dec 2026).

- "Google does not guarantee that your structured data will show up in search results." A pass here is never a
  promise of anything in Google.
- "Don't mark up content that is not visible to readers of the page." Every value in a fix must be on the page.

Source: https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data (read 5 Dec 2026).

- Google reads JSON-LD, Microdata and RDFa, and recommends JSON-LD "in most cases". This script reads JSON-LD only;
  a page using the other two is sent to the Rich Results Test.
- Google's own test: https://search.google.com/test/rich-results. After the fix is live, the owner can watch Search
  Console's rich result reports and the URL Inspection tool.

## Not checked

- Whether Google renders a given page's JavaScript before reading markup on it. The script reads the HTML as served;
  markup added by JavaScript is left to the Rich Results Test.
- Any type not listed above (Product, Event, Review and so on): the script says "not covered" and stops there.
