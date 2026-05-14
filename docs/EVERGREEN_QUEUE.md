# Evergreen topic backlog (Claude ideas + render when no MP4)

This path is for **education-first** Shorts that do not depend on daily news. You keep a **single queue** ([`topics/queue.json`](../topics/queue.json)): each row has a **`date`** (earliest Pacific calendar day that row may run) and a **`topic`** path to a topic JSON file. You can add rows manually or use the generator below.

The **news / signals** pipeline ([`scripts/topic_signals_propose.py`](../scripts/topic_signals_propose.py), [`scripts/daily_pacific_publish.py`](../scripts/daily_pacific_publish.py)) is unchanged and optional; see [`docs/TOPIC_SIGNALS.md`](TOPIC_SIGNALS.md).

## 1. Generate ideas with Claude

From the repo root (with `.venv` activated and `ANTHROPIC_API_KEY` set):

```bash
python scripts/generate_topic_ideas.py --count 10 --start-date 2026-04-15
```

- Writes one topic JSON per idea under **`topics/ideas/`** (merged with [`topics/topic.example.json`](../topics/topic.example.json) by default).
- **Appends** rows to `topics/queue.json`: row *i* gets `date = start-date + i days` (Pacific calendar dates in the file; spacing is up to you).
- **`--dry-run`**: no API call and no writes; prints how many files/rows would be created.
- **`--template`**, **`--out-dir`**, **`--queue`**, **`--extra-instructions`**: see `python scripts/generate_topic_ideas.py --help`.

Edit any generated JSON or queue labels before you render.

## 2. When a short is considered “done”

[`scripts/run_queue_pending.py`](../scripts/run_queue_pending.py) skips a topic file if the completion ledger ([`data/queue_run_state.json`](../data/queue_run_state.json)) already has a successful row for that topic **and** `output/runs/<run_id>/final.mp4` still exists. That is **global per topic path**, not tied to the queue row’s `date`.

New runs append a ledger entry with optional **`queue_row_date`** (the row’s scheduled `date`) for your records.

## 3. Render the next backlog item(s)

Uses **Pacific** `America/Los_Angeles` for **`date <= today`**: future-dated rows wait until that day.

```bash
python scripts/run_queue_pending.py --queue topics/queue.json --dry-run
python scripts/run_queue_pending.py --queue topics/queue.json --batch 1
python scripts/run_queue_pending.py --queue topics/queue.json --upload --privacy private
```

- **`--batch N`**: run up to *N* eligible topics in one invocation (stops on first pipeline failure).
- **`--date YYYY-MM-DD`**: override “today” for eligibility only (testing).
- **`--force-rerender`**: ignore “already has `final.mp4`” (use sparingly).

## 4. Cron (backlog only, no news step)

Thin wrapper (same flags as above, forwarded):

```bash
python scripts/daily_backlog_publish.py --upload --privacy private
```

See **Strategy C** in [`scripts/crontab.pacific.example`](../scripts/crontab.pacific.example). If you use both backlog cron and **signals** cron on the same queue, ensure you do not schedule conflicting writers; typical choice is **one** daily automation path.

## 5. Manual queue format

Same as [`topics/queue.example.json`](../topics/queue.example.json): `schedule` array of `{ "date", "topic", "label"? }`. Topic path is usually under `topics/ideas/` after generation.

## See also

- [`docs/DAILY_OPERATIONS_COMMANDS.md`](DAILY_OPERATIONS_COMMANDS.md) — copy/paste command cheatsheet for daily operation
- [`docs/VM_DAILY_SHORT.md`](VM_DAILY_SHORT.md) — always-on VM and cost notes
- [`scripts/upload_youtube_short.py`](../scripts/upload_youtube_short.py) — privacy reminders after upload
