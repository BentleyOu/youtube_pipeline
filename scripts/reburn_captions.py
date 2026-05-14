#!/usr/bin/env python3
"""
Re-burn captions onto final.mp4 without Whisper, ElevenLabs, or Pexels.

Uses files already in the run directory:
  • raw_video.mp4 — muxed 9:16 video + audio (no subtitles)
  • voiceover.srt — timing/text (Whisper output, or edit/replace this file first)

Respects CAPTION_FONT_SIZE, CAPTION_MARGIN_LR, and FFMPEG from .env (same as the main pipeline).

Usage:
  cd pipeline && source .venv/bin/activate
  python scripts/reburn_captions.py output/runs/RUN_ID

Optional: put a custom SRT in the run folder and:
  python scripts/reburn_captions.py output/runs/RUN_ID --srt my_edit.srt
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=True)
sys.path.insert(0, str(ROOT))

from pipeline_core.captions import burn_subtitles  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Re-burn SRT onto raw_video.mp4 → final.mp4 (no API calls)",
    )
    parser.add_argument(
        "run_dir",
        type=Path,
        help="Run folder under output/runs/ (must contain raw_video.mp4)",
    )
    parser.add_argument(
        "--srt",
        type=str,
        default="voiceover.srt",
        metavar="NAME",
        help="SRT filename inside the run dir (default: voiceover.srt)",
    )
    args = parser.parse_args()

    run = args.run_dir if args.run_dir.is_absolute() else ROOT / args.run_dir
    run = run.resolve()
    if not run.is_dir():
        print(f"Not a directory: {run}", file=sys.stderr)
        return 1

    raw = run / "raw_video.mp4"
    srt = run / args.srt
    final = run / "final.mp4"

    if not raw.is_file():
        print(
            f"Missing {raw.name}. Run the full pipeline or --continue-run for this run first.",
            file=sys.stderr,
        )
        return 1
    if not srt.is_file():
        print(
            f"Missing {srt.name}. Transcribe once with the main pipeline, or copy an SRT into the run folder.",
            file=sys.stderr,
        )
        return 1

    print(f"Burning {srt.name} → {final.name} (from {raw.name})…")
    burn_subtitles(raw, srt, final)
    print(f"Wrote {final}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
