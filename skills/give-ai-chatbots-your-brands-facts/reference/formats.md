# The two formats, and what they can and cannot do

Read this at Step 3 before showing the drafts, and whenever the owner asks "will ChatGPT read this?". Sources were
opened on **5 Dec 2026**.

## llms.txt

Source: https://llmstxt.org/ (the page itself, "The /llms.txt file, v2.1", by Jeremy Howard, first published
3 Sep 2024; its own description: "A proposal to standardise on using an `/llms.txt` file to provide information to
help agents use a website"). Changes since v1: https://llmstxt.org/changes.md.

**What it is: a proposal, not a standard.** No standards body has adopted it, and no AI company has promised to read
it when answering questions about a business. The llmstxt.org page says thousands of sites publish one, that some
AI companies publish one for their own developer documentation, and that it is used most for software documentation.
Publishing a file is not the same as promising to read other people's. Say this to the owner in plain words.

The format, in order (from the spec):

1. An H1 with the name of the site or business. **This is the only required part.**
2. A blockquote (`> ...`) with a short summary.
3. Optionally, a line `Base URL: https://.../` for relative links.
4. Zero or more paragraphs or lists with more detail. H3 and lower headings are allowed here; "H1 and H2 are
   reserved".
5. Zero or more sections under H2 headings, each an optional summary line and then a list of links written
   `- [name](url)` or `- [name](url): notes`.

Where it goes: at the root of the site, `https://<site>/llms.txt`. A file at a subpath (`/docs/llms.txt`) covers only
the pages under that path. Version 2.1 dropped the special meaning of a section called "Optional"; ordinary headings
are used instead. The spec also suggests markdown copies of pages (`page.md`); this skill does not make those.

## FAQPage JSON-LD

Sources: https://schema.org/FAQPage and https://schema.org/Question (read 5 Dec 2026) for the shape;
https://developers.google.com/search/updates (Search Central changelog, read 5 Dec 2026) and
https://developers.google.com/search/docs/appearance/structured-data/sd-policies (read 5 Dec 2026) for Google.

Shape: an `FAQPage` with `mainEntity`, a list of `Question` items, each with `name` (the question) and
`acceptedAnswer`, an `Answer` with `text`.

What to tell the owner, plainly:

- **Google no longer shows FAQ rich results.** Changelog, 8 May 2026: "This feature will no longer appear in Google
  Search starting May 7, 2026." 15 Jun 2026: "Removed documentation for the FAQ rich result feature."
- **No AI company has said it reads FAQPage markup** when answering questions. **Not checked**: whether any does.
  The honest case for adding it: it states the questions and answers in a fixed, machine-readable form, at no cost.
- **It must match the page.** Google's general guidelines: "Don't mark up content that is not visible to readers of
  the page." So each block goes on the page that shows those questions, word for word. A site with no visible
  questions gets no block until the owner adds them to a page.

## Facts only

Both drafts are built from `facts.md`, which quotes the site and names the page for every fact. When you reword the
summary or add a detail line, every fact must be one in `facts.md`. Gaps (no address, no hours, no prices) stay out
of both files and are listed for the owner, who may add them to the site first.

## Not checked

- Whether any AI assistant reads `llms.txt` or FAQPage markup on a small business's site.
- Hosting: how to place a file at the site root differs by site builder; some do not allow it. Ask the owner which
  builder they use and say plainly if it is not known whether it allows a root file.
