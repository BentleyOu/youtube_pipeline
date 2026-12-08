#!/usr/bin/env python3
"""
Run the pipeline for the next backlog row(s) in ``topics/queue.json`` that have no ``final.mp4`` yet.

Uses **Pacific** ``America/Los_Angeles`` for ``date <= today`` gating. Queue order is file order.
Skips topics already rendered (ledger + existing ``output/runs/.../final.mp4``).

Examples:
  cd pipeline && source .venv/bin/activate
  python scripts/run_queue_pending.py --queue topics/queue.json --dry-run
  python scripts/run_queue_pending.py --queue topics/queue.json --batch 2 --upload --privacy private
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

from dotenv import load_dotenv
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
PACIFIC = ZoneInfo("America/Los_Angeles")

load_dotenv(ROOT / ".env", override=True)
sys.path.insert(0, str(ROOT))

from pipeline_core.queue_run_state import (  # noqa: E402
    default_ledger_path,
    has_final_mp4,
    parse_run_dir_from_output,
    record_successful_run,
)
from pipeline_core.topic_queue import (  # noqa: E402
    eligible_pending_rows,
    iter_schedule_in_order,
    row_scheduled_date,
)


def _pacific_today() -> date:
    return datetime.now(PACIFIC).date()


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


def _dry_run_report(
    queue_path: Path,
    *,
    root: Path,
    pacific_day: date,
    ledger_path: Path,
    batch: int,
    force_rerender: bool,
) -> None:
    print(f"Pacific day: {pacific_day.isoformat()}", flush=True)
    eligible = eligible_pending_rows(
        queue_path,
        root=root,
        pacific_day=pacific_day,
        ledger_path=ledger_path,
        force_rerender=force_rerender,
    )
    for row, p in iter_schedule_in_order(queue_path, root=root):
        d = row_scheduled_date(row)
        assert d is not None
        label = str(row.get("label") or "").strip()
        suf = f"  ({label})" if label else ""
        if d > pacific_day:
            print(f"skip (future date {d.isoformat()}): {p}{suf}", flush=True)
            continue
        if not p.is_file():
            print(f"skip (missing file): {p}{suf}", flush=True)
            continue
        if not force_rerender and has_final_mp4(ledger_path, root, p):
            print(f"skip (already has final.mp4): {p}{suf}", flush=True)
            continue
        print(f"eligible: {d.isoformat()}  {p}{suf}", flush=True)
    print("", flush=True)
    if not eligible:
        print("Next to run: (none)", flush=True)
        return
    print("Next to run (up to --batch):", flush=True)
    for row, p in eligible[: max(1, batch)]:
        d = row_scheduled_date(row)
        print(f"  {d.isoformat() if d else '?'}  {p}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run pipeline for next queue topic(s) without final.mp4 (Pacific date gate)",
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
        "--date",
        type=str,
        default=None,
        metavar="YYYY-MM-DD",
        help="Override Pacific calendar day for eligibility (default: Pacific today)",
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=1,
        metavar="N",
        help="Max topics to run this invocation (default: 1)",
    )
    parser.add_argument(
        "--force-rerender",
        action="store_true",
        help="Ignore ledger/final.mp4 and treat all date-eligible rows as pending",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print eligibility only")
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Upload after rendering (make_short.py --upload)",
    )
    parser.add_argument("--optimize-script", action="store_true")
    parser.add_argument("--skip-captions", action="store_true")
    parser.add_argument(
        "--privacy",
        choices=("private", "unlisted", "public"),
        default="private",
    )
    parser.add_argument("--category-id", default="22")
    parser.add_argument("--token", type=Path, default=None)
    parser.add_argument("--chunk-mb", type=int, default=8)
    parser.add_argument("--no-publish-json", action="store_true")
    args = parser.parse_args()

    queue_path = args.queue if args.queue.is_absolute() else ROOT / args.queue
    queue_path = queue_path.resolve()
    if not queue_path.is_file():
        print(f"Queue file not found: {queue_path}", file=sys.stderr)
        return 1

    ledger_path = args.ledger if args.ledger is not None else default_ledger_path(ROOT)
    if not ledger_path.is_absolute():
        ledger_path = (ROOT / ledger_path).resolve()

    if args.date:
        from pipeline_core.topic_queue import parse_cli_date

        pacific_day = parse_cli_date(args.date)
    else:
        pacific_day = _pacific_today()
    day_iso = pacific_day.isoformat()

    if args.dry_run:
        _dry_run_report(
            queue_path,
            root=ROOT,
            pacific_day=pacific_day,
            ledger_path=ledger_path,
            batch=args.batch,
            force_rerender=args.force_rerender,
        )
        return 0

    eligible = eligible_pending_rows(
        queue_path,
        root=ROOT,
        pacific_day=pacific_day,
        ledger_path=ledger_path,
        force_rerender=args.force_rerender,
    )
    if not eligible:
        print("No pending queue rows for this Pacific day.", flush=True)
        return 0

    script_name = "run_pipeline_upload.py" if args.upload else "run_pipeline.py"
    n = max(1, int(args.batch))

    for idx, (row, topic_path) in enumerate(eligible[:n]):
        row_date = row_scheduled_date(row)
        queue_row_date = row_date.isoformat() if row_date else None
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
        print(f"\n=== Backlog {idx + 1}/{min(n, len(eligible))}: {topic_path} ===\n", flush=True)
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
        sys.stdout.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        if proc.returncode != 0:
            return proc.returncode
        run_dir = parse_run_dir_from_output(proc.stdout)
        if run_dir is None:
            print(
                "Warning: PIPELINE_RUN_DIR not found; completion not recorded.",
                file=sys.stderr,
            )
        else:
            record_successful_run(
                ledger_path,
                ROOT,
                day_iso=day_iso,
                topic_path=topic_path,
                run_dir=run_dir.resolve(),
                queue_row_date=queue_row_date,
            )
            print(f"Recorded completion: {topic_path} → {run_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
