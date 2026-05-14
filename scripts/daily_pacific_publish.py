#!/usr/bin/env python3
"""
Daily automation: Pacific ``America/Los_Angeles`` calendar day → topic signals (Claude pick)
→ upsert ``topics/queue.json`` → optional ``run_daily`` pipeline + YouTube upload.

Designed for cron / launchd. Use ``--signals-only`` and ``--publish-only`` on separate schedules
(e.g. 11:15 and 11:30) so the queue is set before render; or run once without flags for a single chain.

Examples:
  cd pipeline && source .venv/bin/activate
  python scripts/daily_pacific_publish.py --signals-only
  python scripts/daily_pacific_publish.py --publish-only --upload --privacy private
  python scripts/daily_pacific_publish.py --upload --privacy private
  python scripts/daily_pacific_publish.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
PACIFIC = ZoneInfo("America/Los_Angeles")
_SIGNAL_TOPIC = re.compile(r"^signal_\d{8}_\d{6}_\d{2}\.json$")


def pacific_today_iso() -> str:
    return datetime.now(PACIFIC).date().isoformat()


def newest_signal_topic_file(out_dir: Path, *, not_before: float) -> Path | None:
    """Newest ``signal_*_NN.json`` (not ``_selection``) whose mtime is at/after ``not_before``."""
    best: Path | None = None
    best_ts = 0.0
    for p in out_dir.glob("signal_*_*.json"):
        if p.name.endswith("_selection.json"):
            continue
        if not _SIGNAL_TOPIC.match(p.name):
            continue
        ts = p.stat().st_mtime
        if ts < not_before - 5.0:
            continue
        if ts > best_ts:
            best_ts = ts
            best = p
    return best


def load_queue(path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and isinstance(raw.get("schedule"), list):
        return raw, list(raw["schedule"])
    if isinstance(raw, list):
        return {"schedule": list(raw)}, list(raw)
    return {"schedule": []}, []


def upsert_queue_topic(
    queue_path: Path,
    *,
    root: Path,
    day_iso: str,
    topic_rel: str,
    label: str,
) -> None:
    """Replace any existing row for ``day_iso``; append one new row."""
    if queue_path.is_file():
        wrapper, rows = load_queue(queue_path)
    else:
        wrapper, rows = {"schedule": []}, []
    keys_date = ("date", "day")
    new_rows: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        raw_d = None
        for k in keys_date:
            if k in row and row[k] is not None:
                raw_d = row[k]
                break
        if isinstance(raw_d, str) and raw_d.strip()[:10] == day_iso:
            continue
        new_rows.append(row)
    new_rows.append({"date": day_iso, "topic": topic_rel, "label": label})
    wrapper["schedule"] = new_rows
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.write_text(json.dumps(wrapper, indent=2) + "\n", encoding="utf-8")


def run_cmd(cmd: list[str], *, dry_run: bool) -> int:
    print("+ " + " ".join(cmd), flush=True)
    if dry_run:
        return 0
    proc = subprocess.run(cmd, cwd=str(ROOT))
    return int(proc.returncode)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pacific-dated daily topic pick + queue upsert + optional pipeline upload",
    )
    parser.add_argument(
        "--signals-only",
        action="store_true",
        help="Run topic_signals_propose only; update queue for Pacific today",
    )
    parser.add_argument(
        "--publish-only",
        action="store_true",
        help="Run run_daily for Pacific today only (expects queue row to exist)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands only; do not run subprocesses or write queue",
    )
    parser.add_argument(
        "--queue",
        type=Path,
        default=ROOT / "topics" / "queue.json",
        help="Queue JSON path (default: topics/queue.json)",
    )
    parser.add_argument(
        "--topic-config",
        type=Path,
        default=ROOT / "topics" / "topic_signals.json",
        help="topic_signals config (default: topics/topic_signals.json)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "topics" / "episodes",
        help="Where signal_*.json files are written (default: topics/episodes)",
    )
    parser.add_argument(
        "--claude-pick",
        type=int,
        default=1,
        metavar="N",
        help="Claude batch size for daily pick (default: 1)",
    )
    parser.add_argument(
        "--allow-stale-fred",
        action="store_true",
        help="Pass through to topic_signals_propose (helps sparse FRED days)",
    )
    parser.add_argument(
        "--upload",
        action="store_true",
        help="With publish step: pass --upload to run_daily",
    )
    parser.add_argument(
        "--privacy",
        choices=("private", "unlisted", "public"),
        default="private",
        help="YouTube visibility when using --upload (default: private)",
    )
    parser.add_argument(
        "--skip-captions",
        action="store_true",
        help="Pass through to run_daily: skip Whisper + burn-in (debug only; production should set FFMPEG to ffmpeg-full)",
    )
    args = parser.parse_args()

    if args.signals_only and args.publish_only:
        print("Use only one of --signals-only or --publish-only, or neither for full chain.", file=sys.stderr)
        return 1

    day_iso = pacific_today_iso()
    queue_path = (args.queue if args.queue.is_absolute() else ROOT / args.queue).resolve()
    topic_cfg = (args.topic_config if args.topic_config.is_absolute() else ROOT / args.topic_config).resolve()
    out_dir = (args.out_dir if args.out_dir.is_absolute() else ROOT / args.out_dir).resolve()

    publish = args.publish_only or (not args.signals_only)
    signals = args.signals_only or (not args.publish_only)

    if signals:
        cmd = [
            sys.executable,
            str(SCRIPTS / "topic_signals_propose.py"),
            "--config",
            str(topic_cfg),
            "--claude-pick",
            str(max(1, min(args.claude_pick, 10))),
            "--out-dir",
            str(out_dir),
        ]
        if args.allow_stale_fred:
            cmd.append("--allow-stale-fred")
        t0 = time.time()
        rc = run_cmd(cmd, dry_run=args.dry_run)
        if rc != 0:
            return rc
        if not args.dry_run:
            topic_path = newest_signal_topic_file(out_dir, not_before=t0)
            if topic_path is None:
                print(
                    f"No new signal_*_NN.json found under {out_dir} after topic run.",
                    file=sys.stderr,
                )
                return 1
            rel = topic_path.resolve().relative_to(ROOT.resolve()).as_posix()
            label = f"auto {topic_path.stem}"
            print(f"Pacific day {day_iso}: queue topic → {rel}", flush=True)
            upsert_queue_topic(
                queue_path,
                root=ROOT,
                day_iso=day_iso,
                topic_rel=rel,
                label=label,
            )
            print(f"Updated {queue_path}", flush=True)

    if publish:
        cmd = [
            sys.executable,
            str(SCRIPTS / "run_daily.py"),
            "--queue",
            str(queue_path),
            "--date",
            day_iso,
        ]
        if args.upload:
            cmd.extend(["--upload", "--privacy", args.privacy])
        if args.skip_captions:
            cmd.append("--skip-captions")
        return run_cmd(cmd, dry_run=args.dry_run)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
