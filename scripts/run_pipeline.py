#!/usr/bin/env python3
"""
Step 1 pipeline (YouTube Shorts): topic.json → Claude script → ElevenLabs → Pexels + ffmpeg → Whisper captions → final.mp4

Usage:
  cd /path/to/pipeline && source .venv/bin/activate
  cp .env.example .env   # fill keys
  python scripts/run_pipeline.py topics/topic.example.json
  python scripts/run_pipeline.py topics/topic.example.json --skip-captions
  python scripts/run_pipeline.py --continue-run output/runs/RUN_ID
  python scripts/run_pipeline.py topics/topic.example.json --optimize-script

Requires: ffmpeg with libass for captions (brew install ffmpeg-full + set FFMPEG=… in .env), API keys in .env
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
_env_path = ROOT / ".env"
load_dotenv(_env_path, override=True)
sys.path.insert(0, str(ROOT))

from pipeline_core.pipeline_runner import run_local_pipeline  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run local YouTube Shorts pipeline")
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
        help="Existing run directory with topic.json + script.json; regenerate voice/video/captions in place",
    )
    parser.add_argument(
        "--optimize-script",
        action="store_true",
        help="Second Claude pass to tighten pacing/CTA (adds an API call; or set script_optimize on the topic JSON)",
    )
    parser.add_argument(
        "--skip-captions",
        action="store_true",
        help="Skip Whisper + burn; write final.mp4 as raw mux only",
    )
    args = parser.parse_args()

    if args.continue_run is None and args.topic is None:
        parser.error("Provide a topic JSON path, or --continue-run RUN_DIR")
    if args.continue_run is not None and args.topic is not None:
        parser.error("Use either a topic path or --continue-run, not both")

    run_dir: Path | None = None
    try:
        if args.continue_run is not None:
            run_dir = run_local_pipeline(
                continue_run=args.continue_run,
                skip_captions=args.skip_captions,
                optimize_script=False,
            )
        else:
            topic_path = args.topic
            assert topic_path is not None
            topic_path = topic_path if topic_path.is_absolute() else ROOT / topic_path
            run_dir = run_local_pipeline(
                topic_path=topic_path,
                skip_captions=args.skip_captions,
                optimize_script=args.optimize_script,
            )
    except SystemExit as e:
        code = e.code
        return int(code) if isinstance(code, int) else 1
    if run_dir is not None:
        print(f"PIPELINE_RUN_DIR={run_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
