# RankWatch data for this skill

## Connect

Only the REST API (`/api/v1/public`), through `scripts/rw.py`, with a RankWatch API key. No other
sign-in: RankWatch's "Authorize app access" (OAuth) page only issues tokens for its MCP server, so it
is not used.

- `python3 scripts/rw.py login`: opens `https://go.rankwatch.com/signup?returnTo=<API keys page>`. New
  users create an account, existing users click Log in, logged-in users go straight to the API keys
  page. The user clicks **Create API key**, chooses **Read & write all**, clicks **Create key** and
  copies it; the script reads it from the clipboard, checks it with `GET /account` (write scopes) and
  `GET /account/usage/credits`, saves it to `~/.rankwatch/credentials.json` (mode 600) and clears the
  clipboard. `--from-file PATH` / `--stdin` without a clipboard. `rw.py logout` removes the saved key;
  delete the key itself on the API keys page.
- `RANKWATCH_API_KEY` in the environment overrides the saved key (servers, CI). Never put a key in chat or in a
  committed file.
- API address: `https://backapi.rankwatch.com`. Header: `Authorization: Bearer …`. Writes need an
  `Idempotency-Key` header (`rw.py create-project`, `set-rivals` and `call --write` send one).

`scripts/rw.py` pulls hundreds of answers in one go, saves them to a file, and computes the
baseline, gaps, sources and perception offline, so the numbers are reproducible.

## First project (writes)

| Step | Command | Call |
|---|---|---|
| Free reads | `rw.py setup-info` | `GET /account`, `/account/usage/credits`, `/account/limits`, `/workspaces`, `/config/engines` |
| Create | `rw.py create-project --ws WS spec.json` (test limits: ≤10 prompts, CHATGPT only; `--max-prompts`, `--engines`, `RW_MAX_PROMPTS`, `RW_ENGINES`) | `POST /workspaces/{ws}/projects` + `Idempotency-Key`. Body: `name`, `domain`, `brandName` (required for AI engines), `brandVariations` (≤20), `setups[]` (1–20: `engine`, `country`, `language`, optional `device`, `frequency` DAILY/WEEKLY/MONTHLY/ONCE, `locationId`, `keywords` ≤500), optional `trackUntil` / `expireAfterDays`. Credits are reserved at create. |
| Rivals | `rw.py set-rivals --ws WS --project P [--context C] "A" "B"` | `PUT /workspaces/{ws}/competitors/prompt-selections` `{project_id, context_id?, brands}` |
| Ready? | `rw.py status --ws WS --project P` | `GET /workspaces/{ws}/projects/{p}/status`: `ready`, `progress_percentage`, `keywords {total, queued, processing, completed_first_run, failed}` per project and per context |
| Progress | `rw.py watch --ws WS --project P [--until-change --last N] [--open]` | Every 10 s: status (engines), `POST keywords/list` (active prompts, `tracking_id`, URL-encoded text) and `POST prompts/table` (answered = row has `ranking_date`). Bar per engine; page refreshing every 10 s in `~/rankwatch-aeo-runs/progress-<id>.html` |
| Stuck prompt | (inside `watch`) | No answer and nothing new for `--stall` s (300): `DELETE projects/{p}/keywords {tracking_ids}` then `POST projects/{p}/keywords` again. RankWatch returns **500 when re-adding the exact text of a just-removed prompt**, so the retry falls back to the same question with only the end punctuation changed. Up to `--max-tries` (5) tries in total, then the prompt is removed and skipped. Retries and skips are written only to `~/rankwatch-aeo-runs/watch-<id>.log`, never to the chat output or the progress page (a skipped prompt counts as finished on the bar). `PATCH keywords/frequency` does not re-run a prompt. State: `~/rankwatch-aeo-runs/watch-<id>.json` |
| More questions | `rw.py call POST /workspaces/WS/projects/P/keywords '{…}' --write` | `{context_id, keywords:[…≤100], frequency}`; 402 when credits are short |

Scopes this skill uses: `workspaces:read projects:read contexts:read rankings:read
competitors:read citations:read shopping:read backlinks:read keywords:read usage:read exports:read`.
Write scopes for setting up and changing projects: `projects:write`, `contexts:write`,
`keywords:write` (add prompts, change frequency), `competitors:write` (lock the competitor set);
`tools:write` only for prompt generators and SERP fetch. "Read & write all" on the key covers them.

Plan without API access returns `403 PUBLIC_API_NOT_ENTITLED`.

## IDs

Everything uses UUIDs from the API, not the numeric IDs in app URLs.

1. `GET /account` → org, key, scopes.
2. `GET /workspaces` → `workspace_id`.
3. `POST /workspaces/{ws}/projects/list` → `project_id`.
4. `POST /workspaces/{ws}/projects/get` `{project_id, include_contexts: true}` → contexts. One
   context = one engine + country + language. AI contexts have engine CHATGPT, CLAUDE, GEMINI,
   PERPLEXITY, GOOGLE_AI_MODE or GOOGLE_AI_OVERVIEW (`GET /config/engines`).
5. `POST /workspaces/{ws}/prompts/table` `{project_id, context_id, start_date, end_date}` →
   `tracking_id` per prompt.

`scripts/rw.py projects` walks steps 1–4.

## Endpoint per skill step

Paths are relative to `/api/v1/public/workspaces/{ws}` unless they start with `/`.

| Step | Call | What you get |
|---|---|---|
| 1 Scope | `POST competitors/prompt-selections` `{project_id, context_id}` | Locked AEO competitor brands |
| 1 Lock set | `PUT competitors/prompt-selections` + `Idempotency-Key` (write) | Replace the brand set |
| 2 Prompts | `POST tools/{slug}/jobs` slugs `brand-prompt-generator`, `category-prompt-generator`, `topic-prompt-generator`, `ai-keyword-suggest`; then `GET …/jobs/{id}/result` | Candidate prompts (credits) |
| 2 Add | `POST projects/{project_id}/keywords` `{context_id, keywords:[…], frequency}` (write) | Start tracking (credits per check) |
| 3 Baseline | `POST prompts/table` (page_size ≤100) | Per-prompt visibility rows |
| 3 Detail | `POST prompts/detail` `{project_id, context_id, tracking_id, start_date, end_date}` | Snapshot, history, `run.answer_markdown`, `run.model_name` (RankWatch's extraction model, not the engine), `run.entities[]` (brand/product, `mention_rank`, `sentiment_score`, `positive_attributes`, `negative_attributes`, retailers with prices), `run.citations[]` (`category_key`, `is_owned`, `supports_you`, `supports_competitor`, `brands_supported`), `sibling_engines` |
| 3 Rivals | `POST competitors/prompt-overview` | Visibility per brand |
| 4a–c Gap | `POST competitors/prompt-gap` `{project_id, context_id, start_date, end_date, brands:[≤5], kpi_filter}` with `you_lag`, `you_lead`, `contested`, `sentiment_behind` | Per-prompt mention/citation rank and sentiment for you vs each rival |
| 4a–c Counts | `POST competitors/prompt-gap/kpi-counts` | Size of each bucket |
| 4d Sources | `GET projects/{p}/citations/overview`, `POST …/citations/domains/table`, `POST …/citations/urls/table` (query/body need `context_id`, dates) | Cited domains/URLs, category, who they support |
| 4d Gap | `GET projects/{p}/citations/gap`, `POST …/citations/gap/table` | Domains naming rivals, not you |
| 4d Rivals | `GET projects/{p}/citations/competitors` | Third-party cites per rival |
| 4e Perception | aggregate `positive_attributes` / `negative_attributes` from `prompts/detail` (`rw.py perception`) | Quality scores per brand, with the quote in `mention_snippet` |
| 6 Google | `POST keywords/detail` (SEO context) | Rank, ranking URL, SERP, competitors |
| 6 Untracked search | `POST tools/google-serp-fetch/jobs` (credits = pages × credits_per_page, see `GET /tools/google-serp-fetch/meta`) | Live Google top N |
| 6 Owned cited | `POST projects/{p}/citations/urls/table`, filter owned | Your pages AI uses |
| 7 Communities | `GET projects/{p}/citations/communities/dashboard`, `POST …/communities/table` | Threads/videos AI cites |
| 7 Authority | `GET projects/{p}/backlinks/domains/table` | Referring domains you already have |
| 7b Shopping | query needs `context_id`, `start_date`, `end_date` (`rw.py shopping`); `GET projects/{p}/shopping/overview`, `strategy` (SWOT + 4Ps, fixed last 5 days), `gaps`, `retailer-presence-mix`, `product-leaders`; `POST …/retailers-table`, `products-table`, `brands/table` | See `references/shopping.md` |
| 9 History | `POST prompts/get` | One prompt + history |
| Exports | any `…/export` with `Accept: text/csv` | Full tables, ≤100k rows, 5/min |

Personas: prompts carry `tags` (in `prompts/table` and `prompts/detail`). Tag prompts
`persona:<name>` when adding them so `rw.py zero` can group them without guessing.

Data quality seen in Dec 2026 (run `rw.py checks` every time): some contexts return the same answer
text every day under new run ids (cached), and some country contexts answer for other countries
(a "UK" ChatGPT context quoting US$ and Indian shops, a "Bangladesh" Gemini context naming
Namibia and Kenya). Google AI Mode was localised correctly in the same projects. Report these to
RankWatch; never count them as brand results.

Observed behaviour (dev, Dec 2026): `prompts/detail` over a date range that runs past the data can
return an empty run; use `latest: true` or a single day (`rw.py collect` does). Only brands locked
as competitors get `entity_role: competitor`; every other brand is `observed`.

SEO-only projects (no AI contexts) still carry AI data: `keywords/detail` returns
`snapshot.snippet_types` (`pcaiovrvw` = a Google AI Overview was on the results page) and
`snippet_urls` (which of your URLs appeared in which SERP feature). Use it to report "AI Overview
on X of N keywords, you cited in Y", and pair it with rank: a high-volume keyword with an AI
Overview where you rank outside the top 10 is the first fix. Keywords and URLs come URL-encoded.

Not in the public API (app only, read them in the UI if needed): the aggregated Perception table,
Topics and Pages dashboards, the "What changed" panel. Not in RankWatch at all: fan-out queries
and a crawler access audit (use `scripts/check_ai_access.py`).

## Local

Local SEO lives in SEO contexts with a location (`keywords/table` and `keywords/detail` for the
local context) and in the app's grid view. Use it only when the business has physical locations.

## Rate limits

60 reads/min per key, 10 tool-job creates/min, 5 exports/min. `rw.py` paces calls with a shared limiter: set `RW_RPM` to your key's reads-per-minute (whoami shows it; default 55).
Send a stable `User-Agent` (the helper sends `rankwatch-aeo-skill/0.2`). Quote `request_id` to
support when something fails.

## Cost

Reading data (every GET/POST read above, exports included) uses **no credits**, only rate limit.
Credits are spent by tracking checks and tool jobs. Observed on the RankWatch ledger (Dec 2026):

| Item | Credits |
|---|---|
| One prompt × one engine check (ChatGPT, Gemini, Perplexity) | 0.5 |
| One prompt × Claude check | 4 |
| Google AI Mode check | not observed; assume 0.5 until the ledger shows otherwise |
| Topic prompt generator run | 0.05 |
| Brand or category prompt generator run | 2 |
| AI Checker run | 2 |
| AI keyword suggest | 0.04 + 1 per 100 keywords |
| Keyword/prompt categorize | 1 per ≤100 |
| Google SERP fetch | pages × credits_per_page (`/tools/google-serp-fetch/meta`) |

Credit price by plan size: US$0.036 (≤800/mo) down to US$0.02 (30,001+/mo).

Formulas:

- **One check** = prompts × Σ(engine rate). 12 prompts × (ChatGPT + Gemini + AI Mode) =
  12 × 1.5 = **18 credits** (US$0.36–0.65). Add Claude: + 48.
- **Measured baseline** (7 daily checks) = 7 × one check = 126 credits (US$2.5–4.5) for the
  example.
- **Monthly tracking** = one check × checks per month (DAILY 30, WEEKLY ~4.3).
- **This skill's analysis** reads existing data: 0 credits. Model tokens for the agent are separate.

Always check before spending: `GET /account/usage/credits` (available) and state the total.
Credits are reserved when tracking is created and consumed when checks run; pausing releases them.
