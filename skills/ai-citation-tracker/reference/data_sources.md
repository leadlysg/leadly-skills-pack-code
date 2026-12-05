# Data sources

Where the answers come from, what the script reads in each, and what was checked. Every fact here was read on the
maker's own page on **5 Dec 2026**. Nothing was run against a live account: no key was used and no paid call was
made. Anything not confirmed on those pages is marked **not checked**.

## What the skill can and cannot see

The skill asks each maker's **API** with web search switched on. The apps people use (ChatGPT, Claude, Perplexity)
are separate products: they choose their own model and settings, may use the person's history and location, and
change without notice. So:

- an API answer is a **repeatable sample**, good for a trend over weeks;
- it is **not** what a particular customer sees in the app;
- the same question gives different answers on different runs, so one run proves nothing.

There is no API that returns "what the app showed a customer". Never present the results as that.

## OpenAI (Responses API, `web_search` tool)

Source: https://developers.openai.com/api/docs/guides/tools-web-search (read 5 Dec 2026; the old
platform.openai.com address redirects there).

- The tool type is `web_search`. `web_search_preview` is kept for older integrations only.
- Request: `POST https://api.openai.com/v1/responses` with `model`, `tools: [{"type": "web_search"}]` and `input`.
  The endpoint path is taken from the SDK example's `client.responses.create`; the raw URL is **not checked**.
- Citations: the `message` item's `content[0].annotations`, each `type: "url_citation"` with `url`, `title`,
  `start_index`, `end_index`. The script reads every `url_citation` in every message item.
- `user_location`: `type: "approximate"`, `country` (two letters), `city`, `region`, `timezone`. The script sends
  `SG`, `Singapore`, `Asia/Singapore`.
- The docs name `gpt-6.2-astra` as the recommended model for new integrations; the owner may choose another.
- An optional full list of sources consulted is available with `include: ["web_search_call.action.sources"]`; the
  script does not use it (it counts cited sources only).

Price, from https://developers.openai.com/api/docs/pricing (read 5 Dec 2026): web search "$10.00 / 1k calls +
Search content tokens billed at model rates". Token prices depend on the model: the owner fills them in.

## Anthropic (Messages API, web search tool)

Source: https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool (read 5 Dec 2026).

- Request: `POST https://api.anthropic.com/v1/messages`, headers `x-api-key`, `anthropic-version` (the docs'
  example uses `2026-10-21`), with `tools: [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]`.
  Later tool versions (`web_search_20260209`, `web_search_20260318`) add dynamic filtering; the script uses the
  basic version so the response shape stays simple.
- `user_location`: `type: "approximate"` plus `city`, `region`, `country`, `timezone`.
- Citations: `text` blocks carry `citations` of `type: "web_search_result_location"` with `url`, `title`,
  `cited_text` (up to 150 characters).
- `usage.server_tool_use.web_search_requests` counts searches.
- A long turn can stop with `stop_reason: "pause_turn"`; the script does not continue paused turns (**not
  checked** how often this happens with short questions).
- An organisation administrator can switch web search off in the Claude Console; the request then fails with a 400
  error saying web search is not enabled.

Price, same page: web search costs US$10 per 1,000 searches, "plus standard token costs for search-generated content". A failed
search is not billed.

## Perplexity (Sonar)

Source: https://docs.perplexity.ai/api-reference/chat-completions-post and
https://docs.perplexity.ai/docs/sonar/models (read 5 Dec 2026).

- Endpoint `https://api.perplexity.ai/v1/sonar`, header `Authorization: Bearer $PERPLEXITY_API_KEY`, model `sonar`.
- The response has a top-level `citations` list of URLs and a `search_results` list (`title`, `url`, `date`,
  `last_updated`, `snippet`, `source`).
- **Not checked:** where the answer text sits. The script reads `choices[0].message.content`.
- **Not checked:** whether Sonar takes a user location. The script sends none.
- **Not checked:** prices. Neither page read gave Sonar prices. The config leaves them empty and the script refuses a
  live run until the owner fills them in from Perplexity's pricing page.

## Keys

| Variable | Maker |
|---|---|
| `OPENAI_API_KEY` | OpenAI |
| `ANTHROPIC_API_KEY` | Anthropic |
| `PERPLEXITY_API_KEY` | Perplexity |

The owner creates each key in the maker's console and sets it in the environment where the script runs. The skill
never asks for it in the chat, never writes it to a file and never prints it.

## Where results are stored

A local SQLite file (`citations.db` for live runs, `citations-sample.db` for fixtures), table `answers`, one row
per date, provider and question. `--csv` exports every row. The answer text is kept so the owner can reread it.
Nothing leaves the owner's machine except the questions sent to the makers.
