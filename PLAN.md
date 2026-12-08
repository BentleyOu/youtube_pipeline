> **December 2026:** the stock-footage pipeline described below (Pexels, Storyblocks, Whisper alignment, burned-in captions, `run_pipeline.py`) was replaced by the motion-graphics pipeline in `PIPELINE_DESIGN.md` and `docs/NEW_PIPELINE.md`. The requirements and topic-queue sections still apply.

# Product design record (PDR): YouTube Shorts pipeline

| Field | Value |
|--------|--------|
| **Document** | `pipeline/PLAN.md` |
| **Status** | Active — living document |
| **Version** | 1.6 |
| **Last updated** | 2026-04-02 |
| **Scope** | **Phased:** Phase A — **Finance pipeline** (single YouTube channel, self-contained topic JSON under `topics/`, e.g. [`topics/topic.example.json`](topics/topic.example.json)). Phases B–D unchanged (see §2). |

**How to use this file:** Treat it as the **single canonical PDR**. When requirements change or work finishes, update **Completed** and **To-do** in the same iteration (same commit when possible) and bump **Version** / **Last updated**. Add a line to **Change log**.

---

## 1. Purpose

**North star:** Automate production and distribution of **~60s vertical Shorts** at scale: signals → topic → AI script tuned for retention → voice → visuals → captions → **MP4** → publish, with genre-specific configuration and optional multi-platform reach.

**Current milestone (Phase A — baseline):** Topic JSON → Claude script → ElevenLabs → Pexels + ffmpeg → Whisper + burn → `final.mp4` → **YouTube** upload (`run_pipeline_upload.py`), with safe defaults and audit (`publish.json`).

Execution beyond Phase A is **prioritized in §2** and tracked in §6 (backlog) and §3 (FR-14+).

---

## 2. Roadmap phases and priorities

Phases build on each other; Phase B can start shallow (metadata/prompts) before full trend ingestion.

```mermaid
flowchart LR
  subgraph phaseA [PhaseA_Foundation]
    topicModel[Topic_presets_and_modules]
    voiceMap[Voice_per_genre]
    ops[Cron_and_queues]
  end
  subgraph phaseB [PhaseB_Intelligence]
    signals[Trend_scoring]
    scriptOpt[Script_retention_SEO_meta]
  end
  subgraph phaseC [PhaseC_Visual]
    runway[Premium_video_sources]
  end
  subgraph phaseD [PhaseD_Multiplatform]
    reels[Reels_and_TikTok]
  end
  phaseA --> phaseB
  phaseB --> phaseC
  phaseB --> phaseD
```

| Phase | Focus | Includes (from product goals) |
|-------|--------|-------------------------------|
| **A — Foundation** | Stable YouTube path + ops | Topic modules/presets **(2)**; voice ID by genre **(4)**; cron/scheduling **(5)**; NFR-4 disk policy |
| **B — Intelligence & packaging** | What to make + how it reads | Trend/relevance signals **(3)**; script virality/retention **(6)**; SEO titles/descriptions/tags **(1)**; thumbnails **(1)** (after `videoId` / API patterns) |
| **C — Visual quality** | Better than stock when justified | Pluggable backends (e.g. Runway) **(7)**; cost/preview workflow |
| **D — Multi-platform** | Same asset, more surfaces | Instagram Reels, TikTok **(8)**; hosting (R2/S3) if required; Meta/TikTok APIs |

**Recommended implementation order (engineering):**

1. **Topic presets + voice-by-genre (2 + 4)** — low coupling; immediate lift for finance/politics.
2. **Script + upload metadata (6 + part of 1)** — extend `script_generator.py` + `upload_youtube_short.py` snippet fields; hashtags / SEO copy.
3. **Thumbnails (rest of 1)** — asset generation + YouTube `thumbnails.set` / update flow.
4. **Cron + queue (5)** — read from queue/config once presets exist.
5. **Trend scoring (3)** — spike official APIs (Reddit, X, Trends) + ToS before heavy automation.
6. **Premium video source (7)** — abstract `video_pexels.py` after cost caps defined.
7. **Reels / TikTok (8)** — parallel if app approvals land early; otherwise after stable public URL + auth.

---

## 3. Functional requirements

| ID | Requirement | Status |
|----|-------------|--------|
| FR-1 | Accept a structured topic (title, category, notes) from JSON on disk. | **Done** — topic JSON under `topics/` (e.g. `topic.example.json`), copied to run dir as `topic.json`. |
| FR-2 | Generate a spoken script and metadata (hook, keywords, etc.) via Claude; persist as `script.json`. | **Done** — `pipeline_core/script_generator.py`. |
| FR-3 | Synthesize voiceover to audio file. | **Done** — `pipeline_core/voiceover.py` (ElevenLabs). |
| FR-4 | Fetch stock video and mux to voice duration in 9:16. | **Done** — `pipeline_core/video_pexels.py`. |
| FR-5 | Transcribe audio and burn subtitles into final video. | **Done** — `pipeline_core/captions.py` (Whisper + ffmpeg). |
| FR-6 | Run end-to-end locally with one driver command. | **Done** — `scripts/run_pipeline.py` → `output/runs/<id>/final.mp4`. |
| FR-7 | Optional skip captions for faster iteration. | **Done** — `--skip-captions`. |
| FR-8 | Upload MP4 to YouTube with OAuth; metadata from run dir when requested. | **Done** — `scripts/upload_youtube_short.py`, `--from-run`. |
| FR-9 | Default upload visibility safe for testing; clear path to public. | **Done** — default **private**; CLI `--privacy`; post-upload + pipeline reminders. |
| FR-10 | Actionable errors when YouTube channel is not API-ready. | **Done** — `youtubeSignupRequired` handling in uploader. |
| FR-11 | Single command: pipeline then upload without hand-copying run paths. | **Done** — `scripts/run_pipeline_upload.py` (subprocess to uploader; no upload on pipeline failure). |
| FR-12 | Change visibility of an **existing** video via API (no re-upload). | **Done** — `scripts/youtube_set_privacy.py` + OAuth scope `https://www.googleapis.com/auth/youtube` in `pipeline_core/youtube_auth.py`. |
| FR-13 | Persist upload result per run (`video_id`, URL, time) for audit. | **Done** — `publish.json` written when using `--from-run` (opt out: `--no-publish-json`). |
| FR-14 | **SEO-rich YouTube metadata:** titles, descriptions, tags/hashtags tuned for search and Shorts context. | **Done** — `script_generator.py` emits `youtube_title`, `youtube_description`, `youtube_tags`; `upload_youtube_short.py` prefers them with legacy fallbacks, `#Shorts` suffix, API clamps; optional `thumbnails.set` + `YOUTUBE_AUTO_THUMBNAIL`. |
| FR-15 | **Thumbnails:** create or select cover art and attach via Data API (`thumbnails.set` / update) after upload. | **Partial** — attach from run-dir image or ffmpeg auto-frame (`upload_youtube_short.py`); generative / designed cover art still optional. |
| FR-16 | **Topic modules / presets:** per-genre config (tone, disclaimers, optional **YouTube** token file, voice); merge into run `topic.json`. | **Done** — `topic_preset.py`: **default workflow** is a **single self-contained topic file** (`category`, `youtube_channel_label`, `notes`, optional `youtube_token_file`, `elevenlabs_voice_id`). Optional `"preset": "<name>"` still loads `topics/presets/<name>.json` if you add that later. Single-channel default: `scripts/token.json`. |
| FR-17 | **Signal ingest:** collect candidates from agreed sources (e.g. Google Trends, Reddit API, X API — not anonymous scraping as default). | **Partial** — FRED + RSS spike [`scripts/topic_signals_propose.py`](scripts/topic_signals_propose.py) + [`docs/TOPIC_SIGNALS.md`](docs/TOPIC_SIGNALS.md); more sources later. |
| FR-18 | **Scoring / ranking:** relevance + dedup + queue of “next topics” for automation. | **To-do** — depends on FR-17; idempotency (hash source + day). |
| FR-19 | **Voice resolution:** ElevenLabs `voice_id` from topic/preset merge, else `ELEVENLABS_VOICE_ID`. | **Done** — `resolve_elevenlabs_voice_id()` in `topic_preset.py`; `voiceover.synthesize_voice(..., voice_id=...)`. |
| FR-20 | **Schedulers:** cron/`launchd` (or VPS timer) to run pipeline per genre/topic from queue/config. | **To-do** — after FR-16 queue format exists. |
| FR-21 | **Prompt packs:** scripts optimized for hook, retention, pacing; optional second-pass “rewrite”; optional human-review flag. | **Partial** — per-topic script knobs + optional second Claude pass (`script_optimize` / `--optimize-script`); `SYSTEM` + user prompt in `script_generator.py`. Human-review flag still **To-do**. |
| FR-22 | **Pluggable `video_source`:** `stock` \| `runway` \| future — same mux contract as Pexels path. | **Partial** — **Pexels** (default), **Storyblocks** API ([`video_storyblocks.py`](pipeline_core/video_storyblocks.py)), or **local file** per topic `stock_library_file` (copy from [`stock_library/`](stock_library/) — gitignored). Runway / cost caps still **To-do**. |
| FR-23 | **Instagram Reels publish path** (Graph API or manual export stub). | **To-do** — Phase D; may need public video URL / hosting. |
| FR-24 | **TikTok publish path** (Content Posting API or export stub). | **To-do** — Phase D; app review + auth. |

---

## 4. Non-functional requirements

| ID | Requirement | Status |
|----|-------------|--------|
| NFR-1 | Secrets not committed; `.env` and `token.json` filesystem permissions documented. | **Done** — documented in this PDR + `.env.example`; operator enforces `chmod`. |
| NFR-2 | ffmpeg used for mux/subtitles must support libass / `subtitles` filter when burning captions. | **Done** — `resolve_ffmpeg()` + `FFMPEG` in `.env`; Homebrew `ffmpeg-full` path documented. |
| NFR-3 | OAuth scopes match API usage (upload + optional update). | **Done** — `https://www.googleapis.com/auth/youtube` for `videos.insert` + `videos.update` (privacy); re-run `youtube_oauth_setup.py` after scope changes (remove stale `token.json` if needed). |
| NFR-4 | Disk growth from `output/runs/*` is understood and governed. | **Partial** — policy **To-do** (operator + optional prune script). |
| NFR-5 | **Platform & data compliance:** use official APIs where required; respect Reddit/X/Google Terms; no “scrape-first” default without legal review. | **To-do** — document per connector in implementation. |
| NFR-6 | **Rate limits & quotas:** backoff and budgets for YouTube Data API, ElevenLabs, Anthropic, trend sources. | **To-do** — centralize in config as connectors land. |
| NFR-7 | **Secrets rotation:** process for rolling API keys and OAuth tokens without leaking in logs. | **Partial** — expand as more keys (Runway, Meta, TikTok) arrive. |
| NFR-8 | **Cost ceilings:** per-run or per-day caps for generative video and LLM calls. | **To-do** — especially FR-22. |
| NFR-9 | **Observability:** structured logs + alert on pipeline/upload failure (email/Telegram/webhook). | **To-do** — §6 Phase A ops. |
| NFR-10 | **Content safety (finance/politics):** educational framing; no personalized investment advice; election-sensitive and platform policy awareness; optional disclaimers in metadata. | **Partial** — topic `notes` (and optional preset merge) steer Claude; review gate still **To-do** (§13). |

---

## 5. Completed tasks (delivered in repo)

Check these when confirming releases; they reflect **codebase** delivery unless noted.

- [x] Core modules: `script_generator`, `voiceover`, `video_pexels`, `captions`, `util` (`resolve_ffmpeg`).
- [x] `scripts/run_pipeline.py` with run timestamp dirs under `output/runs/`.
- [x] `scripts/youtube_oauth_setup.py` → `scripts/token.json` (Desktop OAuth, `youtube` scope).
- [x] `pipeline_core/youtube_auth.py` — shared scopes + `load_credentials`.
- [x] `pipeline_core/pipeline_runner.py` — `run_local_pipeline()` for CLI + wrapper.
- [x] `scripts/upload_youtube_short.py` (resumable upload, `--from-run`, `--privacy`, `publish.json`, FR-14 metadata + optional thumbnail).
- [x] `scripts/run_pipeline_upload.py` — pipeline + upload in one command.
- [x] `scripts/youtube_set_privacy.py` — `videos.update` for existing IDs.
- [x] `scripts/list_elevenlabs_voices.py` for voice ID discovery.
- [x] Claude system prompt scoped to **YouTube Shorts** (not multi-platform).
- [x] Planning doc established as PDR (**this file**).
- [x] `pipeline_core/topic_preset.py` — merge presets + resolve ElevenLabs voice (FR-16/19).
- [x] Per-episode script tuning + optional optimize pass + `--continue-run` ([`pipeline_core/script_generator.py`](pipeline_core/script_generator.py), [`scripts/run_pipeline.py`](scripts/run_pipeline.py)).
- [x] Dated topic queue + [`scripts/run_daily.py`](scripts/run_daily.py); Pexels primary + fallback queries from script ([`pipeline_core/topic_queue.py`](pipeline_core/topic_queue.py), [`pipeline_core/video_pexels.py`](pipeline_core/video_pexels.py)).
- [x] FRED + RSS topic spike: [`scripts/topic_signals_propose.py`](scripts/topic_signals_propose.py), [`pipeline_core/topic_signals/`](pipeline_core/topic_signals/), [`topics/topic_signals.example.json`](topics/topic_signals.example.json), [`docs/TOPIC_SIGNALS.md`](docs/TOPIC_SIGNALS.md).
- [x] Storyblocks / VideoBlocks API path ([`pipeline_core/video_storyblocks.py`](pipeline_core/video_storyblocks.py)); `video_source` + `VIDEO_SOURCE`.
- [x] Local stock path on topic (`stock_library_file`); [`stock_library/`](stock_library/) + `.gitignore` for licensed files.
- [x] Auto stock from [`stock_library_pick.py`](pipeline_core/stock_library_pick.py) + manifest.
- [x] `topics/topic.example.json` — self-contained finance pipeline template (single topic-file pattern).
- [x] YouTube OAuth token resolution (topic `youtube_token_file` / env / `scripts/token.json`); `.gitignore` includes `token_*.json` for extra tokens if needed.

---

## 6. To-do tasks (backlog)

When shipping: mark items complete in §3–§4, check boxes in §5, remove or check off in this section; note in **Change log**.

### 6.1 Operator / environment (not code)

- [ ] Confirm **YouTube Data API v3**, OAuth client, and channel complete (no `youtubeSignupRequired`).
- [ ] `.env` filled; `chmod 600` on `.env` and `scripts/token.json`.
- [ ] `FFMPEG` points at **ffmpeg-full** (or equivalent) if default ffmpeg lacks subtitles.
- [ ] **Full verification** on current `main`: `run_pipeline.py` / `run_pipeline_upload.py` → playback in Studio.
- [ ] **Retention policy** for `output/runs/` (manual cadence or script — document decision in **Change log**).
- [ ] **Topic convention** (folder, naming, queue file — aligned with FR-16; which file runs for cron vs CLI — §11.1).
- [ ] **Production YouTube OAuth** (§6.1a below) — refresh tokens, consent screen, stable token path for schedulers.

### 6.1a Production: YouTube OAuth and daily automation

**Goal:** scheduled runs (e.g. [`scripts/run_daily.py`](scripts/run_daily.py) with `--upload`) must upload **without** a browser each day. That is normal: **one interactive OAuth** per token file, then **automatic refresh** on each API call via [`pipeline_core/youtube_auth.py`](pipeline_core/youtube_auth.py) (`load_credentials` refreshes expired access tokens and updates `token.json`).

| Step | Action |
|------|--------|
| 1 | **Google Cloud Console** (same project as `client_secret.json`): enable **YouTube Data API v3**. OAuth client type **Desktop** (matches Installed App flow). |
| 2 | **OAuth consent screen**: prefer **Published** for production so uploader accounts are not limited to “test users.” If you stay in **Testing**, add **every** Google account that owns a destination channel as a **Test user**; unpublished apps can hit stricter refresh limits. |
| 3 | **Channel ready:** the signed-in account has completed YouTube channel setup (no `youtubeSignupRequired` on first upload test). |
| 4 | **One-time auth:** `cd pipeline && source .venv/bin/activate && python scripts/youtube_oauth_setup.py` → writes `scripts/token.json` (or `--token-out` for extra channels). `chmod 600` on `token.json` and `.env`. |
| 5 | **Scheduler path:** cron/launchd must `cd` to the pipeline repo **or** set [`YOUTUBE_TOKEN`](.env.example) / topic `youtube_token_file` to an **absolute** path to the same token file the interactive run used. |
| 6 | **Same identity:** the token is tied to the Google account that completed OAuth; uploads go to **that** account’s channel unless you use a separate `token_*.json` + `youtube_token_file` per channel. |
| 7 | **Re-auth only when needed:** e.g. `invalid_grant`, revoked app access, password/security events, deleted `token.json`, or **scope** changes in `youtube_auth.py` (then delete stale token and run `youtube_oauth_setup.py` again). |

**Definition of done:** one successful `run_pipeline_upload.py` or `run_daily.py --upload` after a cold start (no prior access token in memory) proves refresh + file write on disk.

### 6.2 Phase A — Foundation

- [x] **FR-16 / FR-19:** Topic merge + voice resolution (shipped — fill voice IDs in `.env` or per-topic `elevenlabs_voice_id`).
- [ ] **FR-20:** Cron/`launchd` + queue entrypoint (wrapper script or documented crontab).
- [ ] **NFR-4:** Optional `prune_runs.py` or `--keep-final-only`.
- [ ] **NFR-9:** Failure alerts (minimal: log + exit non-zero; optional Telegram).

### 6.3 Phase B — Intelligence & packaging

- [ ] **FR-17 / FR-18:** Trend ingest + scoring + dedup queue (FRED/RSS spike shipped; queue append + dedup still open).
- [x] **FR-14:** SEO titles, descriptions, tags/hashtags in upload path (`script_generator.py` + `upload_youtube_short.py`).
- [ ] **FR-21:** Prompt packs (partial — per-topic knobs + `--optimize-script`); human-review flag still open.
- [ ] **FR-15:** Thumbnail generation (beyond disk/ffmpeg attach) + polish.
- [ ] **NFR-5 / NFR-6:** ToS + rate-limit notes per connector.

### 6.4 Phase C — Visual

- [ ] **FR-22:** Runway (or other AI video); Storyblocks + Pexels shipped for stock.
- [ ] **NFR-8:** Cost caps for generative video.

### 6.5 Phase D — Multi-platform

- [ ] **FR-23 / FR-24:** Reels + TikTok adapters; hosting (R2/S3) if required.
- [ ] Meta / TikTok developer apps, test users, approval timelines.

---

## 7. Out of scope by phase

| Item | Phase A | Phase B+ |
|------|---------|----------|
| Instagram Reels, TikTok publishing | Out of scope | **In scope** (Phase D) |
| Cloudflare R2 / CDN for cross-platform delivery | Out of scope | **In scope** when FR-23/24 require public URL |
| Heavy n8n orchestration | Out of scope | Optional later |
| Anonymous scraping of X/Reddit as **default** ingest | — | Out of scope until NFR-5 approved alternative |

---

## 8. Open questions

| # | Question | Owner / notes |
|---|----------|----------------|
| Q1 | ~~OAuth scope for privacy updates~~ | Resolved: `https://www.googleapis.com/auth/youtube`. |
| Q2 | ~~Wrapper implementation~~ | Resolved: `run_pipeline_upload.py`. |
| Q3 | **TikTok / Meta app approval** timeline and test-account strategy? | Affects Phase D scheduling. |
| Q4 | **Budget** for paid APIs (X, Reddit enterprise, Runway)? | Affects FR-17 and FR-22 order. |
| Q5 | Trend ingestion **batch (daily)** vs **near-real-time**? | Affects FR-18 architecture. |
| Q6 | **Thumbnail** automation level: template only, image model, or human pick? | Affects FR-15. |
| Q7 | **Human review** mandatory for politics/finance before upload? | Ties to NFR-10 and FR-21. |

---

## 9. Definition of done

### 9.1 Phase A (baseline) exit

1. FR-1–FR-13 are **Done** in codebase (§3).
2. §6.1 operator checklist is **checked** on the production machine (including §6.1a if you use scheduled YouTube uploads).
3. NFR-4 policy is **written** (one paragraph in **Change log** is enough).

### 9.2 Phase B exit (draft)

Presets live; at least one signal source ingested with documented ToS; FR-14 improves default metadata; FR-21 prompt pack used for one genre; queue produces topics without manual JSON authoring for every run.

### 9.3 Phase C exit (draft)

FR-22 implemented with one non-Pexels backend behind feature flag; NFR-8 caps enforced in config.

### 9.4 Phase D exit (draft)

FR-23 and/or FR-24: repeatable publish or documented export path; secrets for Meta/TikTok in `.env.example` pattern.

---

## 10. Change log

| Version | Date | Notes |
|---------|------|--------|
| 0.1 | (prior) | Initial planning checklist; YouTube-only scope. |
| 0.2 | 2026-03-30 | Restructured as full PDR: requirement IDs, completed vs to-do, change log. |
| 0.3 | 2026-03-30 | Restored after local revert. |
| 0.4 | 2026-03-30 | FR-11–FR-13 shipped; `youtube_auth` initially `force-ssl`. |
| 0.5 | 2026-03-30 | OAuth scope `https://www.googleapis.com/auth/youtube`; §11 troubleshooting. |
| 0.6 | 2026-03-30 | Phased roadmap (§2), FR-14–FR-24, NFR-5–NFR-10, §6 phased backlog, §7 scope-by-phase, §13 gaps; FR-12 text fixed to match `youtube_auth.py`. |
| 0.7 | 2026-03-30 | FR-16/FR-19: `topic_preset.py`, `topics/presets/{finance,politics}.json`, per-genre voice env keys, merged `topic.json` per run. |
| 0.8 | 2026-03-30 | Multi-channel YouTube: `youtube_token_file` / `youtube_channel_label` on presets, `resolve_youtube_token_path`, `publish.json` audit fields, `YOUTUBE_TOKEN_*` in `.env.example`. |
| 0.9 | 2026-03-30 | **Finance pipeline** single-channel layout: `topics/presets/default.json`, `topics/topic.example.json`, simplified `.env.example`; removed finance/politics duplicate examples. |
| 1.0 | 2026-03-30 | **One topic file:** preset fields inlined into `topics/topic.example.json`; removed `topics/presets/`, `topics/example.topic.json`, and redundant `scripts/token_finance.json`. Optional `preset` key in code unchanged for future use. |
| 1.1 | 2026-03-31 | **Per-video script optimization:** optional topic keys (`script_target_words`, `script_cta_style`, `script_hook_style`, `script_optimize`); second Claude pass; `--continue-run` to redo voice/video/captions after editing `script.json` in place. |
| 1.2 | 2026-03-31 | **Daily ops:** [`topics/queue.example.json`](topics/queue.example.json) + [`scripts/run_daily.py`](scripts/run_daily.py); Claude emits `pexels_alternate_queries` + improved stock search rules; Pexels fetch tries fallbacks. |
| 1.3 | 2026-03-31 | **Storyblocks:** [`pipeline_core/video_storyblocks.py`](pipeline_core/video_storyblocks.py); `video_source` on topic or `VIDEO_SOURCE` in `.env`; keys `STORYBLOCKS_PUBLIC_KEY` / `STORYBLOCKS_PRIVATE_KEY`. |
| 1.4 | 2026-03-31 | **Local stock library:** topic `stock_library_file` (or `local_stock_mp4`) copies an MP4 into the run; `stock_library/*` gitignored. |
| 1.5 | 2026-03-31 | **Auto stock pick:** `stock_library_auto` / `STOCK_LIBRARY_AUTO`; [`stock_library/manifest.json`](stock_library/manifest.example.json) keyword scores vs title + `search_keywords` + hook; env `STOCK_LIBRARY_PICK_MODE` / `STOCK_LIBRARY_FALLBACK`. |
| 1.6 | 2026-04-02 | **Smarter library match:** `smart` mode scores filename slugs vs full script + notes; optional **`STOCK_LIBRARY_PICKER=llm`** for Claude choice among candidates. |
| 1.7 | 2026-04-12 | **Production OAuth:** new §6.1a (refresh vs re-auth, consent screen, stable token path for cron); `.env.example` YouTube block; docstrings in `youtube_auth.py` + `youtube_oauth_setup.py`. |
| 1.8 | 2026-04-12 | **§11.1** — which topic file runs for manual CLI vs `run_daily.py` + queue; troubleshooting row for missing queue date. |
| 1.9 | 2026-04-12 | **FR-17 guide:** [`docs/TOPIC_SIGNALS.md`](docs/TOPIC_SIGNALS.md) (sources, cost/setup); `.env.example` placeholders for future ingest keys. |
| 1.10 | 2026-04-12 | **FRED + RSS topic spike:** `pipeline_core/topic_signals/`, `scripts/topic_signals_propose.py`, `topics/topic_signals.example.json`, `feedparser` dep, `data/` gitignored. |
| 1.11 | 2026-04-12 | **Claude ranking:** multi-candidate FRED+RSS collect, `--claude-pick N --out-dir`, `claude_rank.py`, RSS backlog fetch. |

---

## 11. Appendix — commands

Run **one line at a time**. Replace placeholders: `RUN_ID` = folder under `output/runs/`, `VIDEO_ID` = id from the video URL.

### 11.1 Which topic file runs (manual vs production)

**Manual runs** — [`scripts/run_pipeline.py`](scripts/run_pipeline.py) and [`scripts/run_pipeline_upload.py`](scripts/run_pipeline_upload.py) use **exactly the topic path you pass** as the first argument (e.g. `topics/topic.example.json`). That example file is a **template**; production does not switch to it unless you pass it.

**Scheduled / daily runs** — [`scripts/run_daily.py`](scripts/run_daily.py) does **not** default to `topic.example.json`. It loads [`topics/queue.json`](topics/queue.json) (or `--queue`), finds the row whose `date` or `day` equals **today’s local calendar date** (or `--date YYYY-MM-DD`), reads `topic` / `file` / `topic_file`, and runs the pipeline with **that resolved path**. Resolution is in [`pipeline_core/topic_queue.py`](pipeline_core/topic_queue.py) (`topic_path_for_date`). If the queue file is missing, copy [`topics/queue.example.json`](topics/queue.example.json) to `topics/queue.json` and edit dates plus paths—typically **one row per publish day** pointing at a **distinct** episode JSON (not the example file, unless you still use it for that day).

```mermaid
flowchart TD
  subgraph manual [Manual_CLI]
    A["run_pipeline_upload.py PATH"]
    A --> B["PATH is the topic"]
  end
  subgraph daily [run_daily_py]
    Q["topics/queue.json"]
    D["Today or --date"]
    Q --> R["topic_path_for_date"]
    D --> R
    R --> T["Resolved topic JSON"]
    T --> P["run_pipeline_upload.py T"]
  end
```

**Meta files (finance pipeline):** copy [`topics/topic.example.json`](topics/topic.example.json) for new episodes; edit `title`, `notes`, and optional `elevenlabs_voice_id` / `youtube_token_file`. **Stock video:** (1) **`stock_library_file`** — explicit path; wins over automation. (2) **`stock_library_auto`** / **`STOCK_LIBRARY_AUTO=1`** — **`STOCK_LIBRARY_PICK_MODE=smart`** (default): try **`manifest.json`** keyword rows; else **score each `.mp4` basename** (Storyblocks-style hyphen slug vs **title, notes, full script, hook, context, key_insight, cta** — not just `search_keywords`); else optional **`STOCK_LIBRARY_PICKER=llm`** (or topic **`stock_library_picker`:** `"llm"`) so **Claude** picks from the top filename-ranked candidates when slug overlap is weak. Modes: `smart` \| `manifest` \| `random` \| `first`. **`STOCK_LIBRARY_FALLBACK`:** `none` \| `random` \| `first`. (3) Else **`video_source`:** `pexels` \| `storyblocks`. **`*.mp4`** in `stock_library/` gitignored. **Optional script tuning (per episode):** `script_target_words` (int), `script_cta_style` (`minimal` \| `standard` \| `none`), `script_hook_style` (`question` \| `bold_claim` \| `story`), `script_optimize` (boolean, or use CLI `--optimize-script`). The optimize step is a **second Anthropic call** per run.

**Daily automation:** maintain `topics/queue.json` (copy from [`topics/queue.example.json`](topics/queue.example.json)). Each row maps a **calendar date** (`YYYY-MM-DD`) to a **topic JSON path**. Then cron or CI can run [`scripts/run_daily.py`](scripts/run_daily.py) (default queue path `topics/queue.json`). `--dry-run` prints the resolved topic file; `--upload` delegates to `run_pipeline_upload.py`. YouTube: **no daily browser login** — see §6.1a; use a stable `token.json` path (absolute `YOUTUBE_TOKEN` in `.env` if needed).

Operational loop for changing topics: **one topic file per episode** (or generate topic JSON from your CMS/sheet) + **queue row for the publish day**. Claude writes **`search_keywords`** tuned for tangible Pexels B-roll plus optional **`pexels_alternate_queries`** if the primary search is narrow.

After a run, you may edit `output/runs/RUN_ID/script.json`, then re-render audio and video **without** calling Claude again (see `--continue-run` in the block below).

```bash
cd /path/to/pipeline && source .venv/bin/activate

# OAuth → scripts/token.json (single channel)
python scripts/youtube_oauth_setup.py

# Produce video only
python scripts/run_pipeline.py topics/topic.example.json

# Same, with second Claude pass for pacing / CTA
python scripts/run_pipeline.py topics/topic.example.json --optimize-script

# Produce + upload (private by default)
python scripts/run_pipeline_upload.py topics/topic.example.json

# Re-run voice → Pexels → mux → captions after editing script.json in that folder
python scripts/run_pipeline.py --continue-run output/runs/RUN_ID

# Only re-burn captions (uses raw_video.mp4 + voiceover.srt; respects CAPTION_FONT_SIZE)
python scripts/reburn_captions.py output/runs/RUN_ID

# Today’s topic from queue (copy queue.example.json → topics/queue.json first)
python scripts/run_daily.py --queue topics/queue.json --dry-run
python scripts/run_daily.py --queue topics/queue.json --upload --privacy private

# FRED-first / RSS-fallback topic JSON (see docs/TOPIC_SIGNALS.md; bootstrap once per machine)
# cp topics/topic_signals.example.json topics/topic_signals.json
# python scripts/topic_signals_propose.py --config topics/topic_signals.json --bootstrap
# python scripts/topic_signals_propose.py --config topics/topic_signals.json --out topics/episodes/from_signals.json

# Upload an existing run
python scripts/upload_youtube_short.py \
  output/runs/RUN_ID/final.mp4 \
  --from-run output/runs/RUN_ID

# Existing video → public (no re-upload)
python scripts/youtube_set_privacy.py dQw4w9WgXcQ --privacy public
```

**Optional later:** multiple channels — separate `--token-out` files and set `youtube_token_file` on each topic (or `YOUTUBE_TOKEN` / `YOUTUBE_TOKEN_<CATEGORY>` in `.env`).

**Future env (document when implementing):** Runway, Meta Graph, TikTok posting — add to `.env.example` with `chmod` notes; never commit secrets.

---

## 12. Troubleshooting

| Symptom | What to try |
|---------|-------------|
| `invalid_scope: Bad Request` during OAuth or token refresh | Use current code (`youtube` scope in `youtube_auth.py`). Remove `scripts/token.json`, run `youtube_oauth_setup.py` again. In [Google Cloud Console](https://console.cloud.google.com/), ensure **YouTube Data API v3** is enabled and test users are listed if the app is in **Testing** mode. |
| `youtube_oauth_setup.py: error: unrecognized arguments: …` | Run only: `python scripts/youtube_oauth_setup.py` (no pasted comments on the same line). |
| `Topic file not found` | Use a real path, e.g. `topics/topic.example.json`. |
| `No queue entry for date YYYY-MM-DD` | Add or fix a row in `topics/queue.json` for that date (`date` or `day` + `topic` / `file` / `topic_file`). Check with `python scripts/run_daily.py --queue topics/queue.json --dry-run --date YYYY-MM-DD`. |
| `403` on `youtube_set_privacy.py` | Re-run OAuth; confirm the account owns the video. |
| `OAuth token not found` | Run `python scripts/youtube_oauth_setup.py` (writes `scripts/token.json`). Override with `--token`, `YOUTUBE_TOKEN` in `.env`, or `youtube_token_file` on the topic JSON. |

---

## 13. Related gaps (don’t skip in delivery)

- **Legal / platform policy:** automated finance/politics content; YouTube policies on synthetic/altered media where applicable; disclosures in description when needed.
- **Thumbnails:** whether generation is template, image model, or manual; upload timing after `videoId` exists (FR-15).
- **Analytics closed loop:** later ingestion of YouTube Analytics (or exports) to tune titles and trend scoring (future FR).
- **Duplicate / derivative risk** when many channels chase the same trending phrase — mitigate via FR-18 dedup and angle diversity.
- **Review gate:** optional human approval before `upload` for high-risk topics (NFR-10).
- **Idempotency:** avoid publishing the same signal twice same day (hash in FR-18).

---

*Maintainers: update §3–§6, §8–§10, §13 when scope or implementation changes.*
