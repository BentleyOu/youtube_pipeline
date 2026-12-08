#!/usr/bin/env python3
"""
Pick today's topic(s) from a dated queue JSON and run the pipeline (optionally upload).

Uses local calendar date (``datetime.date.today()``). Override with ``--date YYYY-MM-DD``.
Queue format: see ``topics/queue.example.json`` (array or ``{ "schedule": [ ... ] }``).

Multiple rows may share the same ``date``; use ``--all-for-date`` to run each topic once,
skipping any topic already recorded in ``data/queue_run_state.json`` (unless ``--force``).

Examples:
  cd pipeline && source .venv/bin/activate
  python scripts/run_daily.py --queue topics/queue.json --dry-run
  python scripts/run_daily.py --queue topics/queue.json --dry-run --all-for-date
  python scripts/run_daily.py --queue topics/queue.json --all-for-date
  python scripts/run_daily.py --queue topics/queue.json
  python scripts/run_daily.py --queue topics/queue.json --upload --privacy private
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
load_dotenv(ROOT / ".env", override=True)
sys.path.insert(0, str(ROOT))

from pipeline_core.queue_run_state import (  # noqa: E402
    default_ledger_path,
    is_topic_completed,
    parse_run_dir_from_output,
    record_successful_run,
)
from pipeline_core.topic_queue import (  # noqa: E402
    parse_cli_date,
    topic_path_for_date,
    topic_paths_for_date,
)


def _build_pipeline_cmd(
    *,
    script_name: str,
    topic_path: Path,
    optimize_script: bool,
    skip_captions: bool,
    upload: bool,
    privacy: str,
    category_id: str,
    chunk_mb: int,
    token: Path | None,
    no_publish_json: bool,
) -> list[str]:
    # script_name, optimize_script and skip_captions are kept for CLI compatibility;
    # the motion-graphics pipeline (make_short.py) has no equivalents.
    cmd: list[str] = [sys.executable, str(SCRIPTS / "make_short.py"), str(topic_path)]
    if upload:
        cmd.extend(
            [
                "--upload",
                "--privacy",
                privacy,
                "--category-id",
                category_id,
                "--chunk-mb",
                str(chunk_mb),
            ]
        )
        if token is not None:
            cmd.extend(["--token", str(token)])
        if no_publish_json:
            cmd.append("--no-publish-json")
    return cmd


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run pipeline for the topic(s) scheduled on a given day (queue JSON)",
    )
    parser.add_argument(
        "--queue",
        type=Path,
        default=ROOT / "topics" / "queue.json",
        help="Path to queue JSON (default: topics/queue.json)",
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        metavar="YYYY-MM-DD",
        help="Calendar day for lookup (default: today)",
    )
    parser.add_argument(
        "--all-for-date",
        action="store_true",
        help=(
            "Run every queue row for that date (deduped by topic path). "
            "Skips topics already in the completion ledger unless --force."
        ),
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="With --all-for-date: run even if that topic is already marked completed",
    )
    parser.add_argument(
        "--ledger",
        type=Path,
        default=None,
        help="Completion ledger JSON (default: data/queue_run_state.json)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved topic path(s) and exit (no pipeline)",
    )
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Upload after rendering (make_short.py --upload)",
    )
    parser.add_argument(
        "--optimize-script",
        action="store_true",
        help="Second Claude pass (passed through to pipeline CLI)",
    )
    parser.add_argument(
        "--skip-captions",
        action="store_true",
        help="Passed through to pipeline CLI",
    )
    parser.add_argument(
        "--privacy",
        choices=("private", "unlisted", "public"),
        default="private",
        help="Only with --upload",
    )
    parser.add_argument(
        "--category-id",
        default="22",
        help="Only with --upload",
    )
    parser.add_argument(
        "--token",
        type=Path,
        default=None,
        help="Only with --upload",
    )
    parser.add_argument("--chunk-mb", type=int, default=8, help="Only with --upload")
    parser.add_argument(
        "--no-publish-json",
        action="store_true",
        help="Only with --upload",
    )
    args = parser.parse_args()

    queue_path = args.queue if args.queue.is_absolute() else ROOT / args.queue
    queue_path = queue_path.resolve()
    if not queue_path.is_file():
        print(f"Queue file not found: {queue_path}", file=sys.stderr)
        print("  cp topics/queue.example.json topics/queue.json  # then edit dates + topic paths", file=sys.stderr)
        return 1

    on_day = parse_cli_date(args.date) if args.date else None
    day_iso = (on_day or date.today()).isoformat()
    ledger_path = args.ledger if args.ledger is not None else default_ledger_path(ROOT)
    if not ledger_path.is_absolute():
        ledger_path = (ROOT / ledger_path).resolve()

    script_name = "run_pipeline_upload.py" if args.upload else "run_pipeline.py"

    if args.all_for_date:
        try:
            paths = topic_paths_for_date(queue_path, root=ROOT, on_day=on_day)
        except (LookupError, FileNotFoundError, ValueError) as e:
            print(e, file=sys.stderr)
            return 1
        if args.dry_run:
            for p in paths:
                done = is_topic_completed(ledger_path, ROOT, day_iso=day_iso, topic_path=p)
                suffix = "  # skip: already completed" if done and not args.force else ""
                print(f"{p}{suffix}")
            return 0

        last_rc = 0
        for topic_path in paths:
            if not args.force and is_topic_completed(ledger_path, ROOT, day_iso=day_iso, topic_path=topic_path):
                print(f"Skipping (already completed): {topic_path}", flush=True)
                continue
            cmd = _build_pipeline_cmd(
                script_name=script_name,
                topic_path=topic_path,
                optimize_script=args.optimize_script,
                skip_captions=args.skip_captions,
                upload=args.upload,
                privacy=args.privacy,
                category_id=args.category_id,
                chunk_mb=args.chunk_mb,
                token=args.token,
                no_publish_json=args.no_publish_json,
            )
            print(f"\n=== Queue batch: {topic_path} ===\n", flush=True)
            proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
            sys.stdout.write(proc.stdout)
            sys.stderr.write(proc.stderr)
            last_rc = proc.returncode
            if proc.returncode != 0:
                return proc.returncode
            run_dir = parse_run_dir_from_output(proc.stdout)
            if run_dir is None:
                print(
                    "Warning: PIPELINE_RUN_DIR not found in pipeline output; "
                    "completion not recorded (check make_short.py prints PIPELINE_RUN_DIR).",
                    file=sys.stderr,
                )
            else:
                record_successful_run(
                    ledger_path,
                    ROOT,
                    day_iso=day_iso,
                    topic_path=topic_path,
                    run_dir=run_dir.resolve(),
                )
                print(f"Recorded completion: {topic_path} → {run_dir}", flush=True)
        return last_rc

    try:
        topic_path = topic_path_for_date(queue_path, root=ROOT, on_day=on_day)
    except (LookupError, FileNotFoundError, ValueError) as e:
        print(e, file=sys.stderr)
        return 1

    if args.dry_run:
        print(topic_path)
        return 0

    cmd = _build_pipeline_cmd(
        script_name=script_name,
        topic_path=topic_path,
        optimize_script=args.optimize_script,
        skip_captions=args.skip_captions,
        upload=args.upload,
        privacy=args.privacy,
        category_id=args.category_id,
        chunk_mb=args.chunk_mb,
        token=args.token,
        no_publish_json=args.no_publish_json,
    )
    return subprocess.run(cmd, cwd=str(ROOT)).returncode


if __name__ == "__main__":
    raise SystemExit(main())
