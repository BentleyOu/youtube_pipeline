from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def ffmpeg_bin_raw() -> str:
    """FFMPEG env overrides binary (use full path to Homebrew `ffmpeg-full`)."""
    v = (os.environ.get("FFMPEG") or "ffmpeg").strip()
    return v if v else "ffmpeg"


def resolve_ffmpeg() -> str:
    """Resolvable path to ffmpeg for subprocess (honours FFMPEG in .env)."""
    cmd = ffmpeg_bin_raw()
    looks_like_path = "/" in cmd or cmd.startswith("~") or cmd.startswith(".")
    if looks_like_path:
        candidate = Path(cmd).expanduser().resolve()
        if not candidate.is_file():
            raise RuntimeError(
                f"FFMPEG path is not a file: {cmd!r} → {candidate}\n"
                "Install: brew install ffmpeg-full\n"
                "Then: brew --prefix ffmpeg-full"
            )
        return str(candidate)
    found = shutil.which(cmd)
    if not found:
        raise RuntimeError(
            f"ffmpeg not found ({cmd!r}).\n"
            "Homebrew’s default `ffmpeg` formula often has no `subtitles` filter (no libass).\n"
            "Install: brew install ffmpeg-full\n"
            "Then set in pipeline/.env, e.g.\n"
            "  FFMPEG=/usr/local/opt/ffmpeg-full/bin/ffmpeg   # Intel Homebrew\n"
            "  FFMPEG=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg # Apple Silicon\n"
            "Paths: brew --prefix ffmpeg-full"
        )
    return found


def require_cmd(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(
            f"Missing `{name}` on PATH. On Mac: brew install {name}" if name == "ffmpeg" else f"Install `{name}` and ensure it is on PATH."
        )
    return path


def ffmpeg_has_subtitles_filter() -> bool:
    """True if ffmpeg can run vf subtitles (requires libass at build time)."""
    r = subprocess.run(
        [resolve_ffmpeg(), "-hide_banner", "-filters"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    out = r.stdout + r.stderr
    for line in out.splitlines():
        if "subtitles" in line and "V->V" in line and "libass" in line.lower():
            return True
    # Some builds omit "libass" in the one-line blurb; look for the filter id.
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "subtitles":
            return True
    return False


def require_ffmpeg_subtitles_filter() -> None:
    if ffmpeg_has_subtitles_filter():
        return
    ff = ffmpeg_bin_raw()
    raise RuntimeError(
        "This ffmpeg build has no `subtitles` video filter (compiled without libass).\n"
        "Homebrew’s default `brew install ffmpeg` omits libass; use `ffmpeg-full` instead.\n\n"
        "  brew install ffmpeg-full\n"
        "  brew --prefix ffmpeg-full   # note the bin path\n\n"
        "Add to pipeline/.env (example Intel /usr/local):\n"
        "  FFMPEG=/usr/local/opt/ffmpeg-full/bin/ffmpeg\n"
        "Apple Silicon often:\n"
        "  FFMPEG=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg\n\n"
        "Check:\n"
        f'  "{ff}" -hide_banner -filters 2>&1 | grep -i subtitle\n\n'
        "Debug only (no burned-in captions):\n"
        "  python scripts/run_pipeline.py topics/your.topic.json --skip-captions"
    )


def ffprobe_duration_seconds(path: Path) -> float:
    require_cmd("ffprobe")
    r = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(r.stdout.strip())
