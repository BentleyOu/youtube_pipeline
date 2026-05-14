from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import requests

from pipeline_core.util import ffprobe_duration_seconds, resolve_ffmpeg


def stock_queries_from_script(
    script: dict[str, Any],
    *,
    fallback: str | None = None,
) -> list[str]:
    """Primary ``search_keywords`` plus optional ``pexels_alternate_queries`` (deduped)."""
    primary = str(script.get("search_keywords") or "").strip()
    alts: list[str] = []
    raw = script.get("pexels_alternate_queries")
    if isinstance(raw, list):
        for x in raw[:6]:
            if isinstance(x, str) and x.strip():
                alts.append(x.strip()[:120])
    seen: set[str] = set()
    out: list[str] = []
    for q in [primary, *alts]:
        if not q or q.lower() in seen:
            continue
        seen.add(q.lower())
        out.append(q)
    if out:
        return out
    fb = (fallback or "").strip()[:120]
    return [fb] if fb else ["business finance office"]


def _pick_portrait_file(video: dict) -> str | None:
    """Return best mp4 link from a Pexels video object (prefer portrait-ish)."""
    files = video.get("video_files") or []
    if not files:
        return None

    def score(f: dict) -> tuple[int, int]:
        w = f.get("width") or 0
        h = f.get("height") or 0
        portrait = 1 if h > w else 0
        qual = {"hd": 3, "sd": 2, "hls": 0}.get(f.get("quality", ""), 1)
        return (portrait, qual)

    mp4s = [f for f in files if (f.get("file_type") or "").lower() == "video/mp4"]
    if not mp4s:
        return None
    mp4s.sort(key=score, reverse=True)
    return mp4s[0].get("link")


def _fetch_one_query(q: str, dest: Path, api_key: str) -> None:
    q = q.strip()[:120]
    r = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": api_key},
        params={"query": q, "per_page": 15, "orientation": "portrait"},
        timeout=30,
    )
    r.raise_for_status()
    videos = (r.json() or {}).get("videos") or []
    link = None
    for v in videos:
        link = _pick_portrait_file(v)
        if link:
            break
    if not link:
        raise RuntimeError("No suitable portrait MP4 found on Pexels for query: " + q)

    dest.parent.mkdir(parents=True, exist_ok=True)
    vr = requests.get(link, timeout=120)
    vr.raise_for_status()
    dest.write_bytes(vr.content)


def fetch_stock_mp4(keywords: str | list[str], dest: Path) -> Path:
    """
    Download first matching portrait MP4 from Pexels.

    ``keywords`` may be a single string or an ordered list (primary + fallbacks).
    """
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        raise RuntimeError("PEXELS_API_KEY is not set")

    if isinstance(keywords, str):
        qs = [keywords] if keywords.strip() else []
    else:
        qs = [str(q).strip() for q in keywords if str(q).strip()]
    if not qs:
        qs = ["business office"]

    errs: list[str] = []
    for i, q in enumerate(qs):
        try:
            _fetch_one_query(q, dest, api_key)
            if i > 0:
                print(f"  (Pexels: used fallback query {i + 1}/{len(qs)}: {q!r})")
            return dest
        except RuntimeError as e:
            errs.append(str(e))
            continue
    raise RuntimeError(
        "No suitable portrait MP4 for any query: "
        + repr(qs)
        + "\n"
        + "\n".join(errs)
    )


def concat_stock_videos_for_mux(inputs: list[Path], dest: Path) -> Path:
    """
    Join multiple stock clips (video only) for one continuous B-roll stream.

    Normalizes each input to 1080x1920 @ 30 fps (same as ``mux_loop_to_audio`` vf) so
    codec/size mismatches across clips do not break the concat. Audio is dropped here;
    voice is muxed in a later step. If the result is shorter than the voiceover,
    ``mux_loop_to_audio`` still loops the full concatenation.
    """
    if not inputs:
        raise ValueError("concat_stock_videos_for_mux: need at least one input")
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if len(inputs) == 1:
        shutil.copyfile(inputs[0], dest)
        return dest

    ffmpeg = resolve_ffmpeg()
    w, h, fps = 1080, 1920, 30
    scale = (
        f"scale={w}:{h}:force_original_aspect_ratio=increase,"
        f"crop={w}:{h},setsar=1,fps={fps}"
    )
    parts: list[str] = []
    concat_tags: list[str] = []
    for i in range(len(inputs)):
        parts.append(f"[{i}:v]{scale}[v{i}]")
        concat_tags.append(f"[v{i}]")
    n = len(inputs)
    fc = ";".join(parts) + ";" + "".join(concat_tags) + f"concat=n={n}:v=1:a=0[outv]"
    cmd: list[str] = [ffmpeg, "-y"]
    for p in inputs:
        cmd.extend(["-i", str(p)])
    cmd.extend(
        [
            "-filter_complex",
            fc,
            "-map",
            "[outv]",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "23",
            "-an",
            str(dest),
        ]
    )
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg concat failed:\n{r.stderr or r.stdout}")
    return dest


def normalize_stock_clip_duration(
    src: Path, dest: Path, target_seconds: float, *, width: int = 1080, height: int = 1920, fps: int = 30
) -> Path:
    """
    Scale/crop to Shorts frame, drop audio, and make clip exactly ``target_seconds`` long
    (trim if longer, loop if shorter) for script-aligned segments.
    """
    target_seconds = max(0.1, float(target_seconds))
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = resolve_ffmpeg()
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1,fps={fps}"
    )
    try:
        src_dur = float(ffprobe_duration_seconds(src))
    except Exception:
        src_dur = 0.0
    cmd: list[str] = [ffmpeg, "-y"]
    if src_dur + 0.05 < target_seconds:
        cmd.extend(["-stream_loop", "-1", "-i", str(src)])
    else:
        cmd.extend(["-i", str(src)])
    cmd.extend(
        [
            "-t",
            str(target_seconds),
            "-vf",
            vf,
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "23",
            str(dest),
        ]
    )
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg normalize clip failed:\n{r.stderr or r.stdout}")
    return dest


def build_script_aligned_stock_video(
    plan: list[tuple[Path, float]],
    dest: Path,
    *,
    work_dir: Path,
) -> Path:
    """
    For each ``(clip, seconds)`` in ``plan``, normalize duration then concat in order.
    Sum of ``seconds`` should match the voiceover length for a tight ``-shortest`` mux.
    """
    if not plan:
        raise ValueError("build_script_aligned_stock_video: empty plan")
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    segments: list[Path] = []
    for i, (clip, sec) in enumerate(plan):
        seg = work_dir / f"align_{i:03d}.mp4"
        normalize_stock_clip_duration(clip, seg, sec)
        segments.append(seg)
    if len(segments) == 1:
        shutil.copyfile(segments[0], dest)
        return dest
    return concat_stock_videos_for_mux(segments, dest)


def mux_loop_to_audio(stock_mp4: Path, audio_mp3: Path, out_mp4: Path) -> Path:
    """Loop stock video; stop when audio ends. Output 1080x1920 H.264 + AAC."""
    ffmpeg = resolve_ffmpeg()
    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1,fps=30"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-stream_loop",
        "-1",
        "-i",
        str(stock_mp4),
        "-i",
        str(audio_mp3),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "23",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        str(out_mp4),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg mux failed:\n{r.stderr or r.stdout}")
    return out_mp4
