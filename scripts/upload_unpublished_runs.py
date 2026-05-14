#!/usr/bin/env python3
"""
Upload rendered run folders that do not have publish.json yet.

Definition:
- include run dir if: output/runs/<run_id>/final.mp4 exists
- skip run dir if: output/runs/<run_id>/publish.json exists

Examples:
  cd pipeline && source .venv/bin/activate
  python scripts/upload_unpublished_runs.py
  python scripts/upload_unpublished_runs.py --privacy private
  python scripts/upload_unpublished_runs.py --dry-run
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _pending_run_dirs(root: Path) -> list[Path]:
    runs = root / "output" / "runs"
    if not runs.is_dir():
        return []
    out: list[Path] = []
    for d in sorted(runs.iterdir()):
        if not d.is_dir():
            continue
        if not (d / "final.mp4").is_file():
            continue
        if (d / "publish.json").is_file():
            continue
        out.append(d)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Upload all rendered runs missing publish.json",
    )
    parser.add_argument(
        "--privacy",
        choices=("private", "unlisted", "public"),
        default="private",
        help="YouTube visibility for uploads (default: private)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print pending runs only; do not upload",
    )
    args = parser.parse_args()

    pending = _pending_run_dirs(ROOT)
    if not pending:
        print("No unuploaded rendered runs found.", flush=True)
        return 0

    if args.dry_run:
        print("Would upload:", flush=True)
        for d in pending:
            print(f"  {d.relative_to(ROOT)}", flush=True)
        return 0

    for d in pending:
        print(f"\nUploading {d.relative_to(ROOT)} ...", flush=True)
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "upload_youtube_short.py"),
            str(d / "final.mp4"),
            "--from-run",
            str(d),
            "--privacy",
            args.privacy,
        ]
        rc = subprocess.run(cmd, cwd=str(ROOT)).returncode
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
