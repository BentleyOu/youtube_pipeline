# Daily Operations Commands

Quick command reference for running this pipeline day-to-day.

All commands assume:

```bash
cd /Users/bentleyou/Documents/pipeline
source .venv/bin/activate
```

## 1) Check what would run next (safe dry-run)

```bash
python scripts/run_queue_pending.py --queue topics/queue.json --dry-run
```

Use this first to see:

- `eligible` rows
- `skip (future date ...)`
- `skip (already has final.mp4)`

## 2) Generate new evergreen ideas with Claude

Generate 10 ideas starting today (Pacific):

```bash
python scripts/generate_topic_ideas.py --count 10
```

Generate 10 ideas starting a specific date:

```bash
python scripts/generate_topic_ideas.py --count 10 --start-date 2026-04-20
```

Preview only (no API call, no file writes):

```bash
python scripts/generate_topic_ideas.py --count 10 --dry-run
```

Add constraints for the batch:

```bash
python scripts/generate_topic_ideas.py --count 6 --extra-instructions "Focus 2026 investing tips, money psychology hacks, legal and advanced tax advices."
```

Avoid repeating similar concepts (not just duplicate titles):

```bash
python scripts/generate_topic_ideas.py --count 10 --concept-similarity-threshold 0.55
```

Notes:
- Default threshold is `0.62`.
- Lower threshold = stricter dedupe (fewer repeated concepts, may skip more ideas).
- Higher threshold = looser dedupe (more ideas pass, but concept overlap can increase).

## 3) Render backlog ideas now

Run one eligible topic:

```bash
python scripts/run_queue_pending.py --queue topics/queue.json --batch 1
```

Run multiple eligible topics in one shot:

```bash
python scripts/run_queue_pending.py --queue topics/queue.json --batch 5
```

Run all current queue rows immediately (ignore future-day gating by setting a later date):

```bash
python scripts/run_queue_pending.py --queue topics/queue.json --date 2026-04-14 --batch 50
```

## 4) Render + upload in one step

Run and upload next eligible topic as private:

```bash
python scripts/run_queue_pending.py --queue topics/queue.json --batch 1 --upload --privacy private
```

Run and upload several at once:

```bash
python scripts/run_queue_pending.py --queue topics/queue.json --batch 5 --upload --privacy private
```

Run and upload while effectively ignoring future-date gating (set a far-future `--date`):

```bash
python scripts/run_queue_pending.py --queue topics/queue.json --date 2099-12-31 --batch 50 --upload --privacy private
```

## 5) Upload already-rendered videos

Upload one rendered run folder:

```bash
python scripts/upload_youtube_short.py output/runs/RUN_ID/final.mp4 --from-run output/runs/RUN_ID --privacy private
```

Example:

```bash
python scripts/upload_youtube_short.py output/runs/20260413_062014/final.mp4 --from-run output/runs/20260413_062014 --privacy private
```

Upload several specific runs (repeat command per run):

```bash
python scripts/upload_youtube_short.py output/runs/20260413_061147/final.mp4 --from-run output/runs/20260413_061147 --privacy private
python scripts/upload_youtube_short.py output/runs/20260413_061442/final.mp4 --from-run output/runs/20260413_061442 --privacy private
python scripts/upload_youtube_short.py output/runs/20260413_061641/final.mp4 --from-run output/runs/20260413_061641 --privacy private
python scripts/upload_youtube_short.py output/runs/20260413_062014/final.mp4 --from-run output/runs/20260413_062014 --privacy private
```

Upload all rendered runs that have **not** been uploaded yet (`final.mp4` exists and `publish.json` is missing):

```bash
python scripts/upload_unpublished_runs.py
```

Preview what would upload (no uploads):

```bash
python scripts/upload_unpublished_runs.py --dry-run
```

## 6) Make uploaded videos public (after review)

```bash
python scripts/youtube_set_privacy.py VIDEO_ID --privacy public
```

Example:

```bash
python scripts/youtube_set_privacy.py GFoSActRTdg --privacy public
```

## 7) Daily cron-style wrappers

Backlog-only daily run (no news ingest):

```bash
python scripts/daily_backlog_publish.py --upload --privacy private
```

Dry-run wrapper:

```bash
python scripts/daily_backlog_publish.py --dry-run
```

News/signal path (still supported):

```bash
python scripts/daily_pacific_publish.py --signals-only --allow-stale-fred
python scripts/daily_pacific_publish.py --publish-only --upload --privacy private
```

## 8) Useful files

- Queue: `topics/queue.json`
- Queue example: `topics/queue.example.json`
- Generated ideas: `topics/ideas/`
- Run outputs: `output/runs/`
- Completion ledger: `data/queue_run_state.json`
- Evergreen workflow doc: `docs/EVERGREEN_QUEUE.md`
- VM setup + cron: `docs/VM_DAILY_SHORT.md`

