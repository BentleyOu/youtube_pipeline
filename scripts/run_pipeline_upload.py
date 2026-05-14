#!/usr/bin/env python3
"""
Run the local pipeline then upload ``final.mp4`` to YouTube (FR-11).

Does not upload if the pipeline fails. Picks OAuth token from the merged topic (``youtube_token_file`` / ``YOUTUBE_TOKEN_*``) unless ``--token`` is set.

Usage:
  cd pipeline && source .venv/bin/activate
  python scripts/run_pipeline_upload.py topics/topic.example.json
  python scripts/run_pipeline_upload.py topics/my_episode.topic.json --skip-captions --privacy unlisted
  python scripts/run_pipeline_upload.py --continue-run output/runs/RUN_ID
  python scripts/run_pipeline_upload.py topics/topic.example.json --optimize-script
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=True)
sys.path.insert(0, str(ROOT))

from pipeline_core.pipeline_runner import run_local_pipeline  # noqa: E402
from pipeline_core.topic_preset import resolve_youtube_token_path  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run YouTube Shorts pipeline then upload to YouTube",
    )
    parser.add_argument(
        "topic",
        type=Path,
        nargs="?",
        default=None,
        help="Path to topic JSON (see topics/topic.example.json). Omit when using --continue-run.",
    )
    parser.add_argument(
        "--continue-run",
        type=Path,
        default=None,
        metavar="RUN_DIR",
        help="Existing run directory with topic.json + script.json; regenerate assets then upload",
    )
    parser.add_argument(
        "--optimize-script",
        action="store_true",
        help="Second Claude pass to tighten pacing/CTA (new runs from topic only)",
    )
    parser.add_argument(
        "--skip-captions",
        action="store_true",
        help="Skip Whisper + burn; upload raw mux as final.mp4",
    )
    parser.add_argument(
        "--privacy",
        choices=("private", "unlisted", "public"),
        default="private",
        help="YouTube visibility (default: private)",
    )
    parser.add_argument(
        "--category-id",
        default="22",
        help="YouTube category ID (22=People & Blogs)",
    )
    parser.add_argument(
        "--token",
        type=Path,
        default=None,
        help="OAuth token path (overrides topic youtube_token_file / YOUTUBE_TOKEN_* env)",
    )
    parser.add_argument("--chunk-mb", type=int, default=8, help="Resumable upload chunk size (MB)")
    parser.add_argument(
        "--no-publish-json",
        action="store_true",
        help="Do not write publish.json in the run directory after upload",
    )
    args = parser.parse_args()

    if args.continue_run is None and args.topic is None:
        parser.error("Provide a topic JSON path, or --continue-run RUN_DIR")
    if args.continue_run is not None and args.topic is not None:
        parser.error("Use either a topic path or --continue-run, not both")

    try:
        if args.continue_run is not None:
            run_dir = run_local_pipeline(
                continue_run=args.continue_run,
                skip_captions=args.skip_captions,
                print_upload_hint=False,
                optimize_script=False,
            )
        else:
            topic_path = args.topic
            assert topic_path is not None
            topic_path = topic_path if topic_path.is_absolute() else ROOT / topic_path
            run_dir = run_local_pipeline(
                topic_path=topic_path,
                skip_captions=args.skip_captions,
                print_upload_hint=False,
                optimize_script=args.optimize_script,
            )
    except SystemExit as e:
        code = e.code
        return int(code) if isinstance(code, int) else 1

    final_mp4 = run_dir / "final.mp4"
    if not final_mp4.is_file():
        print(f"Pipeline did not produce {final_mp4}", file=sys.stderr)
        return 1

    topic_data = json.loads((run_dir / "topic.json").read_text(encoding="utf-8"))
    if args.token is not None:
        tok = args.token if args.token.is_absolute() else (ROOT / args.token)
        token_path = tok.resolve()
        if not token_path.is_file():
            token_path = Path(args.token).expanduser().resolve()
    else:
        token_path = resolve_youtube_token_path(topic_data, ROOT, SCRIPTS)
    if not token_path.is_file():
        print(
            f"OAuth token not found: {token_path}\n"
            "  Run: python scripts/youtube_oauth_setup.py\n"
            "  (Writes scripts/token.json by default.)",
            file=sys.stderr,
        )
        return 1

    upload_script = SCRIPTS / "upload_youtube_short.py"
    cmd: list[str] = [
        sys.executable,
        str(upload_script),
        str(final_mp4),
        "--from-run",
        str(run_dir),
        "--privacy",
        args.privacy,
        "--category-id",
        args.category_id,
        "--chunk-mb",
        str(args.chunk_mb),
        "--token",
        str(token_path),
    ]
    if args.no_publish_json:
        cmd.append("--no-publish-json")

    print("\n→ Uploading to YouTube…", flush=True)
    proc = subprocess.run(cmd, cwd=str(ROOT))
    if proc.returncode == 0:
        print(f"PIPELINE_RUN_DIR={run_dir}", flush=True)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
