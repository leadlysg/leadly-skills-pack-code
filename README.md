# Leadly Skills Pack for coding agents

23 marketing skills for Claude Code and Codex, built by [Leadly](https://www.leadly.sg) for small businesses in
Singapore. Version 0.7.3. The pack for the Claude and ChatGPT chat apps is at
[leadlysg/leadly-skills-pack](https://github.com/leadlysg/leadly-skills-pack).

Type **Leadly skills** and your agent asks which job you want. Or ask for a skill by name.

## How these skills behave

- **Dry run first.** Scripts preview what they would do. Nothing is written to an ad account, a CRM, a listing or your
  site until you say yes.
- **Your keys stay yours.** A skill reads each key from an environment variable by name. It never asks you to paste a
  key into the chat and never prints one.
- **Costs are shown first.** Anything that costs money shows the estimate and waits.
- **Beta** skills are written from each tool maker's documentation and have not yet been run on a live account. Parts
  marked **not checked** say so.

## Skills

### Ads & Tracking

| Skill | What you get | What you give | |
|---|---|---|---|
| **Creative Fatigue Monitor** | A daily report on ads people are tired of (frequency, falling click rate, rising cost), with replacement briefs | Your Meta ad account ID and limits, run daily on a schedule | Beta |
| **Search Ad Variant Factory** | Google search ad text, checked against the character limits, added as paused ads or a file for Google Ads Editor | Your website or product list, and a brand voice file | Beta |
| **Figma Weave Creative Pipeline** | A reusable pipeline that turns one brief into batches of ad images and videos, in every size you need | Your offer brief, logo, product photos and the ad sizes | Beta |
| **20 Facebook Ads From One Offer** | 20 ad versions in a file you upload to Ads Manager | A text file with your offer |  |
| **One Image, Every Ad Size** | Crops for every placement, with a preview of the safe zone | One image |  |
| **Tracking & Attribution Auditor** | Missing events, broken campaign tags and double counts found, with the fixes as code changes | Your landing page links, GA4 and Meta Pixel IDs, and access to the site's code | Beta |
| **Make Sure Every Lead Gets Counted** | Meta Pixel and Google tags installed or fixed, tested, with a report | Your website, the actions to count, and your Pixel and Tag Manager IDs | Beta |
| **Stop Losing Leads to Ad Blockers & iPhone Privacy** | Enquiries sent from your server to Meta and Google, counted once | Your ad account IDs, a Meta Conversions API token, Google Ads access and a server | Beta |
| **Know Which Ad Brought the Customer** | Tagged links and a QR code for each channel | Your landing page link, campaign name and channels |  |

### Google & AI Search

| Skill | What you get | What you give | |
|---|---|---|---|
| **Google Business Profile Multi-Location Sync** | Every branch's listing kept the same, with a preview of each change | One file listing every branch's details | Beta |
| **Local Pages Builder** | Service-and-area pages (for example, aircon servicing in Jurong West), built only where you have real local facts, as a code change for you to publish | A file of services and areas, with at least 3 real facts for each area | Beta |
| **AI Citation Tracker** | A weekly chart of how often ChatGPT, Claude and Perplexity name you against rivals | A list of questions customers ask, and your rivals' names | Beta |
| **Can Google Actually Read Your Website?** | A pass or fail for your page's structured data, and the fix | Your website link |  |
| **Same Details Everywhere Check** | Every place your name, address or phone number does not match | Your business name and area |  |
| **Give AI Chatbots Your Brand's Facts** | An llms.txt file and FAQ markup that tell AI tools the facts about your business | Your website link |  |

### CRM & Messaging Automation

| Skill | What you get | What you give | |
|---|---|---|---|
| **CRM Hygiene Agent** | Duplicates and phones in +65 format fixed after your yes, stale deals listed for you to decide, and a log of every change | Your HubSpot, or an export from any CRM | Beta |
| **Clean Up Your Messy Lead Spreadsheet in One Go** | A clean file ready to import into your CRM | Your lead export and the CRM you use |  |
| **Is Your Contact Form Losing Leads?** | What a customer hits on your form, field by field, and a test enquiry after your yes | Your form's link |  |
| **Get Your WhatsApp Messages Approved First Time** | Each message checked against WhatsApp's approval rules, with rewrites | Your draft messages |  |

### Integration & Retention

| Skill | What you get | What you give | |
|---|---|---|---|
| **Universal Lead Router** | Leads from forms, Meta lead ads and WhatsApp merged, scored and put into HubSpot | A web address that receives your leads, and your scoring rules | Beta |
| **Win Back Past Customers** | Customers grouped by how recently, how often and how much they buy, with tested win-back messages. Check consent and the Do Not Call Registry before sending | Your booking or POS system, and approved WhatsApp templates | Beta |
| **Upsell Recommendation Engine** | The add-on each customer is most likely to want next, with the count behind it, as a file to import into your CRM | Your order history, with at least 30 returning customers | Beta |
| **One-Tap Google Review Link** | Your direct review link and a QR code to print for the counter | Your business name and area |  |

## Installation

Claude Code:

```bash
/plugin marketplace add leadlysg/leadly-skills-pack
/plugin install leadly-skills-pack-code@leadly-skills-pack
```

Then run `/plugin`, open **Marketplaces**, choose `leadly-skills-pack` and turn on auto-update.

Codex:

```bash
codex plugin marketplace add leadlysg/leadly-skills-pack
```

Then install **leadly-skills-pack-code** from inside a Codex session. Update with `codex plugin marketplace upgrade`.

## Questions

[Open an issue](https://github.com/leadlysg/leadly-skills-pack-code/issues), or write to hello@leadly.sg.

## License

[MIT](LICENSE).
