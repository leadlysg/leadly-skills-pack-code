# Data sources

Where the input comes from, where the output goes, and the Google pages each fact comes from. Every page below was
read on **5 Dec 2026**. Nothing has been run on a real Google Ads account yet.

## The source of facts (the main road is a file)

| What the owner gives | How to use it |
|---|---|
| A product, service or price list (CSV, Excel, a text file, a pasted list) | Best. Each row becomes one or more facts in `facts.md`, in the list's own words. Prices are copied exactly, with "with GST" if the list says so |
| The text of their site in a file | Good. Same as above |
| Links to their own pages (up to 10) | `scripts/site_text.py` reads the visible text with Playwright. Hidden text is not read. Text in images is not read: say so if a banner looks like it holds an offer |
| Nothing written down | Ask three questions, one at a time: what they sell, where they work, how customers reach them. Each answer is a fact marked "(owner, <date>)" |

The facts file is the contract. `check_ads.py` checks every number and claim word in the ads against it. Facts are
lines that start with `- `; everything else in the file is ignored by the script.

## The brand voice

Any shape. The script reads only bullets under a "Never use" heading; each fails any line holding it. The rest
guides the writing. With no file, three lines in the chat go into `brand-voice.md`, shown to the owner.

## Google's limits and rules (checked against Google's own pages)

| Fact | Source |
|---|---|
| Headlines up to 30 characters, descriptions up to 90, each display path up to 15 | Google Ads Help, "About responsive search ads", https://support.google.com/google-ads/answer/7684791 |
| At least 3 and up to 15 headlines; at least 2 and up to 4 descriptions | same page; also Google Ads API guide, https://developers.google.com/google-ads/api/docs/responsive-search-ads/overview |
| Every character in a double-width language (Korean, Japanese, Chinese) counts as 2 | same Help page |
| Headline 1 and Description 1 usually show in full; positions 2 and 3 only when predicted to do well; pins to Headline 3 or Description 2 may not show | same Help page |
| Pins: `HEADLINE_1`, `HEADLINE_2`, `HEADLINE_3`, `DESCRIPTION_1`, `DESCRIPTION_2`; several assets pinned to one position rotate | API guide above |
| At serve time up to three headlines and up to two descriptions show | API guide above |
| Editorial policy: no phone number in ad text; no capitalisation, punctuation or symbols not used for their purpose; no gimmicky repetition or spacing | Google Ads policy, "Editorial", https://support.google.com/adspolicy/answer/6021546 |

## Google Ads Editor import

| Fact | Source |
|---|---|
| Account > Import, then From file or Paste text; Import; review the list; Review imported changes; Keep proposed changes or Reject proposed changes | "Import a CSV file", https://support.google.com/google-ads/editor/answer/30564 |
| Headers must be in English for Editor to recognise them; case and spaces in headers do not matter; a blank cell means "no change" | "CSV file columns", https://support.google.com/google-ads/editor/answer/57747 |
| Columns that exist: Campaign, Ad group, Headline 1 to Headline 15 (each with a "position" column), Description 1 to Description 4 (with position columns), Path 1, Path 2 (optional, up to 15 characters), Final URL, Status (Enabled, Paused or Removed) | same page |
| Save as CSV; Editor does not import XLS; from Excel on a Mac save as UTF-16 Unicode Text | "Prepare a CSV file", https://support.google.com/google-ads/editor/answer/56368 |

**Not checked:** that Editor treats a row of these columns as a responsive search ad with no "ad type" column (the
columns page lists no such column); the value format for the position columns (the script writes `1`, `2`, `3`);
that Editor accepts the script's UTF-8 file without re-saving; the step that posts changes to the account.

## Google Ads API (paused ads)

| Fact | Source |
|---|---|
| Ads are created with `AdGroupAdService.MutateAdGroupAds` | "Create responsive search ads", https://developers.google.com/google-ads/api/docs/responsive-search-ads/create-responsive-search-ads |
| `AdGroupAd.status` takes ENABLED, PAUSED or REMOVED (Google's own samples use ENABLED; this skill always sends PAUSED) | AdGroupAdStatus reference, https://developers.google.com/google-ads/api/reference/rpc/latest/AdGroupAdStatusEnum.AdGroupAdStatus |
| `ResponsiveSearchAdInfo` has `headlines`, `descriptions`, `path1`, `path2`; `path2` can be set only when `path1` is | https://developers.google.com/google-ads/api/reference/rpc/latest/ResponsiveSearchAdInfo |
| Ad group resource name: `customers/{customer_id}/adGroups/{ad_group_id}` | https://developers.google.com/google-ads/api/reference/rpc/latest/AdGroup |
| `validate_only`: the request is validated but not executed | https://developers.google.com/google-ads/api/reference/rpc/latest/MutateAdGroupAdsRequest |
| The latest version listed is v26 | https://developers.google.com/google-ads/api/reference/rpc/latest/ |
| REST form: `POST https://googleads.googleapis.com/v{N}/customers/{id}/<resource>:mutate`, JSON in camelCase, headers `Authorization: Bearer`, and `login-customer-id` for a manager account | "Examples", https://developers.google.com/google-ads/api/rest/examples and "Authorization and HTTP headers", https://developers.google.com/google-ads/api/rest/auth |
| Access token from a refresh token at `https://www.googleapis.com/oauth2/v3/token` | same auth page |
| Developer tokens were sunset on 9 Sep 2026; access now comes from the Google Cloud project behind the OAuth credentials (Test access when the API is enabled; apply for more in the Cloud Console) | https://developers.google.com/google-ads/api/docs/get-started/dev-token |

**Not checked:** the full request on a live account; whether Test access can create ads in a real (non-test)
account; the exact JSON shape of `adGroupAds:mutate` (built from the RPC reference and the campaign examples in
camelCase); every error message the API may return.
