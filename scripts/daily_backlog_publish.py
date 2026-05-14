#!/usr/bin/env python3
"""
Cron-friendly one-shot: Pacific ``today`` → run the next backlog topic(s) with optional upload.

Does **not** run topic signals / news ingest. Use ``daily_pacific_publish.py`` for that path.

Examples:
  cd pipeline && source .venv/bin/activate
  python scripts/daily_backlog_publish.py --dry-run
  python scripts/daily_backlog_publish.py --upload --privacy private
  python scripts/daily_backlog_publish.py --batch 3 --upload --privacy private
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def run_cmd(cmd: list[str]) -> int:
    print("+ " + " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, cwd=str(ROOT))
    return int(proc.returncode)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pacific day: run next queue backlog topic (no news/signals step)",
    )
    parser.add_argument(
        "--queue",
        type=Path,
        default=ROOT / "topics" / "queue.json",
        help="Queue JSON (default: topics/queue.json)",
    )
    parser.add_argument(
        "--ledger",
        type=Path,
        default=None,
        help="Completion ledger (default: data/queue_run_state.json)",
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=1,
        metavar="N",
        help="Max topics per invocation (default: 1)",
    )
    parser.add_argument("--upload", action="store_true", help="Upload after render")
    parser.add_argument(
        "--privacy",
        choices=("private", "unlisted", "public"),
        default="private",
    )
    parser.add_argument("--optimize-script", action="store_true")
    parser.add_argument("--skip-captions", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Print run_queue_pending command only")
    args = parser.parse_args()

    cmd = [
        sys.executable,
        str(SCRIPTS / "run_queue_pending.py"),
        "--queue",
        str(args.queue),
        "--batch",
        str(max(1, args.batch)),
    ]
    if args.ledger is not None:
        cmd.extend(["--ledger", str(args.ledger)])
    if args.upload:
        cmd.append("--upload")
        cmd.extend(["--privacy", args.privacy])
    if args.optimize_script:
        cmd.append("--optimize-script")
    if args.skip_captions:
        cmd.append("--skip-captions")
    if args.dry_run:
        cmd.append("--dry-run")

    return run_cmd(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
