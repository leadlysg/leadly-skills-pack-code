# Data sources

Every fact below comes from the maker's own pages, read on 5 Dec 2026. "Opened": the full page was read;
"excerpt": the maker's page text was read through a search result. Nothing here was
run on a live Weave, Meta or Google account: every action is **not checked** on a real account.

## What Figma Weave is

- Figma Weave is Figma's node-based AI creative platform: image, video, audio and 3D models plus editing tools on one
  canvas. Figma acquired Weavy and renamed it Figma Weave. Sources (excerpts):
  https://www.figma.com/solutions/ai-image-to-video-generator-weave/ and https://www.figma.com/blog/welcome-weavy-to-figma/
- Weave runs at weave.figma.com; its help centre is "Figma Weave's Knowledge Center" at https://help.weavy.ai/en/
  (opened), which Figma's own MCP help links to.
- **Iterators** batch work: the Text Iterator sends several prompts to one model as separate runs, and can take a
  CSV file as its source; Image and Video Iterators do the same for media. Source (opened):
  https://help.weavy.ai/en/articles/12343281-iterators

## Driving Weave from a coding agent (the MCP route)

From Figma's MCP server FAQ (opened): https://help.figma.com/hc/en-us/articles/39252411778583-Figma-MCP-server-FAQs

- "Can I use Figma Weave from my agent? Yes." It needs a **paid standalone Figma Weave account**.
- Two ways: run a published Weave tool (a published Weave workflow), or run a model directly by name.
- Weave runs use **Weave credits**, not Figma AI credits. "Before a paid run, your agent shows you the cost and asks
  you to confirm."

From Figma's tools page (opened): https://help.figma.com/hc/en-us/articles/42495147242903-Tools-and-example-prompts

| Tool | What it does (Figma's words, shortened) |
|---|---|
| `weave_list_tools` | Lists Weave tools in the active workspace (read) |
| `weave_get_tool_inputs` | Inputs a Weave tool needs: `nodeId`, `name`, `type`, `required`, `default`... (read) |
| `weave_upload_asset` | Uploads a file (PNG, JPG, WebP, HEIC, MP4, MOV, WebM, audio, 3D) for use as an input (write) |
| `weave_run_tool` | Runs a Weave tool; `numberOfRuns` 1 to 10; returns `cost_confirmation_required` with the credits, then runs once `acknowledgedCost` is set (write) |
| `weave_get_tool_run_output` | Status (`RUNNING`, `COMPLETED`, `FAILED`, `CANCELED`) and output (read) |
| `weave_cancel_tool_run` | Cancels runs; cannot be undone (write) |
| `weave_find_model` | Finds a model by name; returns its **approximate cost** and inputs (read) |
| `weave_run_model` | Runs a model directly; the agent shows the cost and asks approval for every run, including reruns (write) |
| `weave_get_model_run_output` | Status and output, with links to download the results (read) |

Other `weave_*` tools some clients list are not on this page, so this skill does not use them.

Setup (excerpts of Figma's help): the remote server is `https://mcp.figma.com/mcp`. Claude Code:
`claude plugin install figma@claude-plugins-official`
(https://help.figma.com/hc/en-us/articles/39888612464151-Claude-Code-and-Figma-Set-up-the-MCP-server). Codex:
`codex mcp add figma --url https://mcp.figma.com/mcp`
(https://help.figma.com/hc/en-us/articles/39888629089175-Codex-and-Figma-Set-up-the-MCP-server). Check the
connection with the `whoami` tool. Sign-in happens in the browser; no key is pasted into the chat.

**Not checked:** any Weave run on a live account; the exact shape of a cost reply; what a Weave credit costs in S$;
download formats from a model run; whether a free Weave plan can use the MCP route (Figma says paid).

## Models named on the landing line

From Weave's comparison tables (opened; each page says "models and prices change regularly... to see what's
available now, open Weave"; the tables are dated 16 Oct 2026):

- **ChatGPT Images 2.0**: text-to-image, 1 to 37 credits per run, fixed sizes such as 1024x1024, 1024x1536,
  2048x1152, 2160x3840. https://help.weavy.ai/en/articles/12284752-image-models-comparison
- **Gemini 3.1 Flash (Nano Banana 2)**: image editing with optional reference images, 4 to 18 credits per run,
  ratios including 4:5, 9:16, 16:9, 1:1. https://help.weavy.ai/en/articles/12343904-edit-image-models-comparison
- **Video models**: most offer only 16:9, 9:16 and 1:1; for example Kling 3 Standard 3 s = 60 credits, 15 s = 300;
  Veo 3.1 Fast = 120 credits for 8 s. https://help.weavy.ai/en/articles/12344226-video-models-comparison

These are a rough guide only: the cost shown to the owner comes from `weave_find_model` on the day.

## Meta placement specs

- Instagram Stories image (opened): 9:16, 1440 x 2560 recommended, JPG or PNG, 30 MB maximum, 500 px minimum width,
  1% ratio tolerance; leave roughly 14% top, 35% bottom and 6% each side free of text and logos.
  https://www.facebook.com/business/ads-guide/update/image/instagram-story
- Safe zones (opened): for 9:16 ads in Stories, Reels and Feed keep top, bottom and sides free; for Instagram Feed in
  1:1 or 4:5 keep bottom and sides free; on taller screens Meta may zoom and crop outside the safe zone; Reels ads with
  disclaimers should leave the bottom 40% free. https://www.facebook.com/business/help/980593475366490
- Facebook Feed (excerpts): 4:5 recommended at 1440 x 1800, minimum height 750 px for 4:5
  (https://www.facebook.com/business/ads-guide/update/image); 1:1 at 1080 x 1080
  (https://www.facebook.com/business/help/469767027114079); 9:16 recommended for Reels images and videos
  (https://www.facebook.com/business/help/682655495435254).
- **Not checked:** video pixel sizes, lengths and file limits for Reels and Stories.

## Google placement specs

Performance Max image assets (opened): https://support.google.com/google-ads/answer/14530211

- Horizontal 1.91:1: 1200 x 628 recommended, 600 x 314 minimum. Square 1:1: 1200 x 1200, 300 x 300 minimum.
  Vertical 4:5: 960 x 1200, 480 x 600 minimum. Square logo 1200 x 1200 (128 minimum); 4:1 logo 1200 x 300.
- JPG or PNG, 5 MB (5120 KB) maximum; keep content in the centre 80%.
- Google's page notes that some places require labels on AI-made ad assets (it lists the EU, India, New York,
  California, South Korea and Vietnam). If ads run there, the owner should check.
- Demand Gen uses the same image ratios (excerpt): https://support.google.com/google-ads/answer/17091672
- **Not checked:** Google's ratio tolerance (the checker uses Meta's 1%), video asset specs.
