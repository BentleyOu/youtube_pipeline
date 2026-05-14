from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from pipeline_core.util import require_ffmpeg_subtitles_filter, resolve_ffmpeg


def _whisper_ssl_hint() -> str:
    return (
        "\n\nSSL tips:\n"
        "  • Try again (this script uses certifi for model downloads).\n"
        "  • Mac python.org: run /Applications/Python 3.13/Install Certificates.command\n"
        "  • Corporate VPN/proxy: try off-VPN or install your org root CA.\n"
    )


def transcribe_to_srt(audio_mp3: Path, *, model: str | None = None) -> Path:
    """Run Whisper; writes <audio_stem>.srt next to the mp3. Returns path to SRT."""
    from pipeline_core.whisper_align import words_json_path, write_srt_from_words_json

    model = model or os.environ.get("WHISPER_MODEL", "small")
    out_dir = audio_mp3.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    cache = words_json_path(audio_mp3)
    srt_path_early = out_dir / (audio_mp3.stem + ".srt")
    if cache.is_file():
        import json

        raw = json.loads(cache.read_text(encoding="utf-8"))
        if isinstance(raw, list) and raw:
            write_srt_from_words_json(raw, srt_path_early)
            return srt_path_early

    def run_whisper(argv: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(argv, capture_output=True, text=True)

    base = [
        str(audio_mp3),
        "--model",
        model,
        "--output_format",
        "srt",
        "--output_dir",
        str(out_dir),
        "--language",
        "en",
    ]
    wrapper = Path(__file__).resolve().parents[1] / "scripts" / "whisper_certifi.py"
    # Prefer certifi wrapper first (fixes many macOS SSL errors on model download).
    attempts: list[list[str]] = []
    if wrapper.is_file():
        attempts.append([sys.executable, str(wrapper), *base])
    attempts.append([sys.executable, "-m", "whisper", *base])
    if shutil.which("whisper"):
        attempts.append(["whisper", *base])

    r: subprocess.CompletedProcess[str] | None = None
    for argv in attempts:
        r = run_whisper(argv)
        if r.returncode == 0:
            break
    assert r is not None
    if r.returncode != 0:
        msg = (r.stderr or r.stdout or "").strip()
        raise RuntimeError(
            "Whisper failed.\n"
            + msg
            + "\n\nInstall with: pip install -r requirements-pipeline.txt\n"
            "First run downloads a model (~hundreds of MB)."
            + _whisper_ssl_hint()
        )

    srt_path = out_dir / (audio_mp3.stem + ".srt")
    if not srt_path.is_file():
        raise RuntimeError(f"Expected Whisper output at {srt_path}")
    return srt_path


def _caption_font_size() -> int:
    raw = (os.environ.get("CAPTION_FONT_SIZE") or "14").strip()
    try:
        n = int(raw)
    except ValueError:
        n = 14
    return max(8, min(n, 48))


def _caption_margin_lr() -> int:
    """Left/right inset in pixels (ASS margins) so lines do not hug the Shorts UI chrome."""
    raw = (os.environ.get("CAPTION_MARGIN_LR") or "80").strip()
    try:
        n = int(raw)
    except ValueError:
        n = 80
    return max(0, min(n, 240))


def _vf_subtitles_burn(srt_name: str) -> str:
    """
    Subtitle path is relative to ffmpeg cwd (run folder).

    Always use ``filename=`` — shorthand ``subtitles=foo.srt`` breaks on ffmpeg 8.x
    (``.srt`` / dots confuse the option parser → "No option name near 'foo.srt'").
    """
    fs = _caption_font_size()
    m = _caption_margin_lr()
    style = (
        f"FontName=Arial,FontSize={fs},Bold=1,PrimaryColour=&HFFFFFF,"
        "OutlineColour=&H000000,Outline=1,Alignment=2,"
        f"MarginL={m},MarginR={m},MarginV=60"
    )
    return f"subtitles=filename={srt_name}:force_style='{style}'"


def burn_subtitles(raw_video: Path, srt_path: Path, final_mp4: Path) -> Path:
    ffmpeg = resolve_ffmpeg()
    require_ffmpeg_subtitles_filter()
    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    workdir = srt_path.parent.resolve()
    if raw_video.parent.resolve() != workdir or final_mp4.parent.resolve() != workdir:
        raise RuntimeError("burn_subtitles expects raw_video, srt, and final in the same folder")
    vf = _vf_subtitles_burn(srt_path.name)
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        raw_video.name,
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "23",
        "-c:a",
        "copy",
        final_mp4.name,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(workdir))
    if r.returncode != 0:
        simple_vf = f"subtitles=filename={srt_path.name}"
        cmd_simple = [
            ffmpeg,
            "-y",
            "-i",
            raw_video.name,
            "-vf",
            simple_vf,
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "23",
            "-c:a",
            "copy",
            final_mp4.name,
        ]
        r2 = subprocess.run(cmd_simple, capture_output=True, text=True, cwd=str(workdir))
        if r2.returncode != 0:
            raise RuntimeError(
                "ffmpeg subtitles failed (styled and plain):\n"
                f"--- styled ---\n{r.stderr or r.stdout}\n--- plain ---\n{r2.stderr or r2.stdout}"
            )
    return final_mp4
