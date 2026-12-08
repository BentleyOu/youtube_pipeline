# Topic signals for FR-17 / FR-18 (trends and automation)

This document supports **FR-17** (ingest) and **FR-18** (score, dedupe, write `topics/*.json` + [`topics/queue.json`](../topics/queue.example.json)). The production pipeline itself still starts from **a topic JSON path**; signal code lives **upstream** until you wire a script or service.

**Prices and policies change.** Treat numbers as **planning hints**; confirm on each vendor's site before budgeting.

---

## Quick comparison

| Source | Good for | Rough cost (2026) | Setup snapshot |
|--------|-----------|-------------------|----------------|
| [FRED](https://fred.stlouisfed.org/docs/api/api_key.html) | US macro / rates / data drops (finance) | **Free** (API key) | Register → API key → REST JSON |
| [NewsAPI.org](https://newsapi.org/pricing) | Headlines by keyword / country | **Dev $0** (dev-only; delayed) / **Business ~$449/mo** (commercial live) | Register → key → `everything` / `top-headlines` |
| [Google Trends (official)](https://developers.google.com/search/blog/2025/07/trends-api) | Search interest, related queries | **Alpha** — GCP project + billing; quota TOS from Google | Cloud Console → enable Trends API (alpha) → OAuth or API key per current docs |
| [SerpApi Google Trends](https://serpapi.com/google-trends-api) | Trends UI as JSON without running your own scraper | **Free 250 searches/mo**; paid from **~$25–$150/mo** (see [pricing](https://serpapi.com/pricing)) | Dashboard API key → HTTPS |
| [DataForSEO](https://dataforseo.com/) | Trends, SERP, news endpoints (pay per task) | **Pay-as-you-go** (cents per task; volume-dependent) | Register → basic auth → REST |
| [Reddit API](https://www.reddit.com/dev/api/) | Subreddit posts / comments | **Free** for scripts/bots (OAuth; [use policy](https://github.com/reddit-archive/reddit/wiki/API)) / **Commercial** often **enterprise** (negotiated; no public list—expect **high** minimums for commercial products) | Create app in Reddit → client id/secret → OAuth (user agent required) |
| [X API](https://docs.x.com/x-api/getting-started/pricing) | Search, trends, engagement | **Free** very limited / **Basic ~$200/mo** (7-day search typical) / **Pro ~$5k/mo** (full archive) / **pay-per-use** credits for some endpoints | Developer portal → project → bearer token; watch read caps |
| **RSS / Atom** (feeds you control) | Fed blogs, SEC, central banks, niche publishers | **Free** (bandwidth + parsing only) | No key; respect `robots.txt` / site ToS; cache politely |
| **Your CMS / Sheet export** | Editorial calendar | Infra only | Export JSON rows → topic files + queue (see [PLAN.md §11.1](../PLAN.md)) |

---

## Recommended stacks by stage

### Stage A — Finance Shorts, minimal spend

1. **FRED** for scheduled "data drop" angles (CPI, payrolls, Fed balance sheet, etc.).
2. **NewsAPI Business** (or Advanced) *if* you need broad headlines commercially; otherwise stay on **RSS** from sources you trust + manual queue for launch.
3. **Dedup + idempotency** (FR-18): hash `(source_id + date)` before appending to `queue.json`.

### Stage B — "What's hot in search?"

1. **Official Google Trends API** if you get **alpha** access and quotas fit a **daily** batch job.
2. Else **SerpApi** (or DataForSEO) **Google Trends** endpoint for a **small fixed number of queries per day** (fits Starter/Developer tiers if you batch).

### Stage C — Social velocity

1. **Reddit**: strong for niche communities; start with **free dev** usage and strict rate limits; **do not** assume commercial scale without Reddit commercial approval.
2. **X**: budget **Basic** for experiments; assume **Pro** if you need full-archive or high-volume search. Track usage via X's usage endpoints.

---

## Per-source notes (compliance + pipeline fit)

- **NFR-5:** Each connector needs a one-line **ToS / attribution** note in your internal runbook (what you may store, how long, commercial vs dev).
- **NFR-10 (finance):** Signals suggest *topics*, not investment advice. Your existing topic `notes` + Claude system prompts still carry compliance; add a **review flag** for high-risk picks before `--upload`.
- **Output contract:** every automated path should end with a **valid topic JSON** (same keys as [`topics/topic.example.json`](../topics/topic.example.json)) and a **queue row** for the target `YYYY-MM-DD` so [`scripts/run_daily.py`](../scripts/run_daily.py) stays unchanged.

---

## Environment variables

- **`FRED_API_KEY`** — FRED fetches when `fred_series` is non-empty.
- **`ANTHROPIC_API_KEY`** — required for `--claude-pick` (same as the main pipeline).
- **`NEWSAPI_KEY`** — optional; when `newsapi.enabled` is true in `topic_signals.json`, headlines are merged into the candidate pool (check [NewsAPI pricing/TOS](https://newsapi.org/pricing) for commercial use).

See [`.env.example`](../.env.example) for placeholders.

---

## Implemented spike: FRED + RSS (`topic_signals_propose.py`)

### A) Legacy single-topic mode (no Claude)

Collects **one** topic: first **FRED** series (config order) with a newer observation **date** than state, else the single **newest RSS head** that differs from state.

- `--print-json` — print one topic; **does not** change state.
- `--out PATH` — write one topic file **and** advance state for that single source.

### B) Claude batch mode (`--claude-pick N`)

1. **Collect** — merge, in order: every qualifying **FRED** row (each series’ latest *new* observation, or latest print if you use `--allow-stale-fred`); **all RSS** items newer than state (per feed, up to `rss_max_items_per_feed`); optional **NewsAPI** articles when `newsapi.enabled` is true and `NEWSAPI_KEY` is set (`/v2/everything` with your `query`, `from_days_back`, `page_size`). If the live pool has **fewer than** `gap_fill.trigger_below` rows, **evergreen** angles from [`topics/evergreen_topics.json`](../topics/evergreen_topics.json) (or `gap_fill.evergreen_topics_file`) are appended up to `pad_to` / `max_evergreen` (deterministic mix per calendar day). Then truncate to `claude_ranking.max_candidates_total` (tail drops last).
2. **Rank** — send compact summaries + `claude_ranking.instructions` to **Claude** (`ANTHROPIC_API_KEY`); model returns a required **`selection_summary`** and up to **N** picks (`candidate_index`, refined `title`, `notes_lead`, `reason`). Candidate `source` can be `fred`, `rss`, `newsapi`, or `evergreen`.
3. **Write** — with `--out-dir DIR`, writes `signal_<UTC>_selection.json` and `signal_<UTC>_{00,01,…}.json`, then **advances state for FRED + RSS only** for rows that appeared in the **post-truncation** pool (NewsAPI and evergreen do not move RSS/FRED pointers). Use **`--print-json` without `--out-dir`** to preview without consuming state.

**Bootstrap:** after adding RSS URLs, run `--bootstrap` once so each new feed gets a `last_entry_id` pointer.

Config keys (see [`topics/topic_signals.example.json`](../topics/topic_signals.example.json)):

- `rss_max_items_per_feed` — backlog depth per feed.
- `newsapi` — optional headline ingest (`enabled`, `query`, `page_size`, `from_days_back`, `api_key_env`).
- `gap_fill` — optional quiet-day pad (`enabled`, `trigger_below`, `pad_to`, `max_evergreen`, `evergreen_topics_file`).
- `claude_ranking.max_candidates_total` — cap before Claude.
- `claude_ranking.instructions` — editorial priorities (news vs data, diversity, etc.).

### Commands

1. Copy [`topics/topic_signals.example.json`](../topics/topic_signals.example.json) to `topics/topic_signals.json` and edit.
2. Set `FRED_API_KEY` (and for Claude mode, `ANTHROPIC_API_KEY`) in `.env`.
3. **Bootstrap once:** `python scripts/topic_signals_propose.py --config topics/topic_signals.json --bootstrap`
4. **Claude batch:** `python scripts/topic_signals_propose.py --config topics/topic_signals.json --claude-pick 3 --out-dir topics/episodes/`
5. **Legacy single:** `python scripts/topic_signals_propose.py --config topics/topic_signals.json --out topics/episodes/one.json`

State: `data/topic_signals_state.json` (gitignored). Override with `--state`.

## Next steps (FR-18 / ops)

1. Optional: append rows to `topics/queue.json` after `--out-dir` or `--out`.
2. Dedup across days (hash title + day) before mutating queue.
3. Cron: **`topic_signals_propose.py --claude-pick … --out-dir …`** then **`run_daily.py`** / `make_short.py --upload` per file.

Track progress in [PLAN.md](../PLAN.md) FR-17 / FR-18 rows.

---

## Official doc links (bookmarks)

- [Google Trends API announcement (alpha)](https://developers.google.com/search/blog/2025/07/trends-api)
- [X API pricing](https://docs.x.com/x-api/getting-started/pricing)
- [NewsAPI pricing](https://newsapi.org/pricing)
- [SerpApi pricing](https://serpapi.com/pricing)
- [FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html)
- [Reddit apps / OAuth](https://www.reddit.com/prefs/apps)
