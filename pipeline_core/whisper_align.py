"""Whisper word-level timestamps for script beat alignment (B-roll timing)."""

from __future__ import annotations

import json
import os
import re
import ssl
from pathlib import Path
from typing import Any


def apply_whisper_ssl() -> None:
    """Use certifi CA bundle so ``whisper.load_model`` can download weights on macOS."""
    import certifi

    ssl._create_default_https_context = lambda: ssl.create_default_context(
        cafile=certifi.where()
    )


def words_json_path(audio_path: Path) -> Path:
    return audio_path.with_name(audio_path.stem + ".words.json")


def normalize_match_text(s: str) -> str:
    """Lowercase, drop punctuation, collapse whitespace — comparable script vs Whisper."""
    s = s.lower()
    s = re.sub(r"[^\w\s]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _flatten_whisper_result(result: dict[str, Any]) -> list[dict[str, Any]]:
    words: list[dict[str, Any]] = []
    for seg in result.get("segments") or []:
        for w in seg.get("words") or []:
            words.append(
                {
                    "word": str(w.get("word", "")),
                    "start": float(w["start"]),
                    "end": float(w["end"]),
                }
            )
    return words


def transcribe_words(
    audio_path: Path,
    *,
    model: str | None = None,
    json_out: Path | None = None,
) -> list[dict[str, Any]]:
    """
    Run Whisper with word timestamps (Python API). Optionally cache to ``json_out``.

    If ``json_out`` exists, loads from disk without re-running the model.
    """
    audio_path = Path(audio_path)
    json_out = Path(json_out) if json_out is not None else words_json_path(audio_path)
    if json_out.is_file():
        raw = json.loads(json_out.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return raw

    apply_whisper_ssl()
    import whisper

    model_name = model or os.environ.get("WHISPER_MODEL", "small")
    m = whisper.load_model(model_name)
    result = m.transcribe(
        str(audio_path),
        word_timestamps=True,
        language="en",
        verbose=False,
    )
    words = _flatten_whisper_result(result)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(words, indent=2), encoding="utf-8")
    return words


def build_compact_transcript_map(words: list[dict[str, Any]]) -> tuple[str, list[int]]:
    """
    Whitespace-free transcript so separate Whisper tokens ``0`` + ``.05`` + ``%``
    line up with script ``0.05%`` (both become ``005``).

    ``cmap[i]`` is the Whisper word index for compact character ``i``.
    """
    parts: list[str] = []
    cmap: list[int] = []
    for wi, w in enumerate(words):
        tok = normalize_match_text(w["word"])
        if not tok:
            continue
        for _ch in tok:
            parts.append(_ch)
            cmap.append(wi)
    return "".join(parts), cmap


def beat_text_to_compact(beat_text: str) -> str:
    return re.sub(r"\s+", "", normalize_match_text(beat_text))


def _beat_anchor_compact(beat_text: str, *, min_chars: int = 18) -> str:
    """Distinctive prefix so we can find the beat start despite wording drift (5% vs five)."""
    tokens = [normalize_match_text(w) for w in beat_text.split() if normalize_match_text(w)]
    out: list[str] = []
    for t in tokens:
        if len(t) >= 4 or (not out and len(t) >= 3):
            out.append(t)
        if len("".join(out)) >= min_chars and len(out) >= 3:
            break
    s = "".join(out)
    if len(s) < 10:
        s = "".join(tokens[:8])
    return s


def _beat_match_needles(beat_text: str) -> list[str]:
    """Longest-first search strings for locating a beat in compact ``T``."""
    _min_needle = 6
    full = beat_text_to_compact(beat_text)
    anchor = _beat_anchor_compact(beat_text)
    seen: set[str] = set()
    out: list[str] = []
    for cand in (full, anchor):
        if len(cand) >= _min_needle and cand not in seen:
            seen.add(cand)
            out.append(cand)
    if len(full) > _min_needle:
        for L in (min(len(full), 55), min(len(full), 40), min(len(full), 28)):
            sub = full[:L]
            if len(sub) >= _min_needle and sub not in seen:
                seen.add(sub)
                out.append(sub)
    if len(anchor) > _min_needle:
        sub = anchor[: max(_min_needle, len(anchor) * 2 // 3)]
        if sub not in seen:
            out.append(sub)
    return out


def _find_beat_start_char(T: str, beat_text: str, cursor: int) -> int | None:
    for needle in _beat_match_needles(beat_text):
        idx = T.find(needle, cursor)
        if idx != -1:
            return idx
        for L in range(len(needle), 4, -2):
            sub = needle[:L]
            if len(sub) < 4:
                break
            idx = T.find(sub, cursor)
            if idx != -1:
                return idx
    return None


def _chars_to_time_range(
    cmap: list[int], words: list[dict[str, Any]], c_lo: int, c_hi: int
) -> tuple[float, float]:
    """``c_hi`` is exclusive char index in compact ``T``."""
    if not cmap or c_lo >= len(cmap) or c_hi <= 0:
        return 0.0, 0.0
    c_lo = max(0, c_lo)
    c_hi = min(len(cmap), c_hi)
    if c_hi <= c_lo:
        c_hi = min(len(cmap), c_lo + 1)
    wi_lo = cmap[c_lo]
    wi_hi = cmap[c_hi - 1]
    n = len(words)
    if wi_lo < 0 or wi_lo >= n or wi_hi < 0 or wi_hi >= n:
        return 0.0, 0.0
    return float(words[wi_lo]["start"]), float(words[wi_hi]["end"])


def beat_time_ranges_from_whisper(
    words: list[dict[str, Any]],
    beats: list[str],
    *,
    voice_end_seconds: float | None = None,
) -> list[tuple[float, float]] | None:
    """
    Map each script beat to wall-clock [start, end] using Whisper words.

    Boundaries come from **anchor** matches in a **compact** transcript (fixes split
    decimals and most ``five`` vs ``5`` style drift). Ends are the start of the next beat
    through ``len(T)`` for the last segment.
    """
    if not words or not beats:
        return None
    T, cmap = build_compact_transcript_map(words)
    if not T:
        return None
    n = len(beats)
    start_chars: list[int] = []
    cursor = 0
    for bi, beat in enumerate(beats):
        pos = _find_beat_start_char(T, beat, cursor)
        if pos is None:
            rem_beats = n - bi
            slack = len(T) - cursor
            if slack < 1 or rem_beats < 1:
                return None
            pos = cursor + max(1, slack // rem_beats)
        if start_chars and pos <= start_chars[-1]:
            pos = start_chars[-1] + 1
        if pos >= len(T):
            pos = max(0, len(T) - 1)
        start_chars.append(pos)
        anc = _beat_anchor_compact(beat)
        step = max(1, max(len(anc) // 3, 8))
        cursor = pos + min(step, max(12, len(T) // (n * 3)))

    end_chars = start_chars[1:] + [len(T)]
    ranges: list[tuple[float, float]] = []
    for c0, c1 in zip(start_chars, end_chars):
        t0, t1 = _chars_to_time_range(cmap, words, c0, c1)
        if t1 <= t0:
            t1 = t0 + 0.2
        ranges.append((t0, t1))

    fixed: list[tuple[float, float]] = []
    for i, (t0, t1) in enumerate(ranges):
        if fixed:
            prev_lo, prev_hi = fixed[-1]
            if t0 < prev_hi:
                t0 = prev_hi
            if t1 <= t0:
                t1 = t0 + 0.25
        fixed.append((t0, t1))

    if voice_end_seconds is not None and voice_end_seconds > 0:
        lo_last, hi_last = fixed[-1]
        if hi_last < voice_end_seconds - 0.05:
            fixed[-1] = (lo_last, float(voice_end_seconds))
        if fixed[0][0] > 0.5:
            fixed[0] = (0.0, max(fixed[0][1], 0.3))
    return fixed


def words_to_srt_content(words: list[dict[str, Any]], *, max_line_chars: int = 44) -> str:
    """Build SRT text from word-level timestamps (for caption reuse, no second Whisper pass)."""
    if not words:
        return ""
    lines: list[str] = []
    cur_start: float | None = None
    cur_words: list[str] = []
    cur_end = 0.0
    max_dur = 5.5

    def flush() -> None:
        nonlocal cur_start, cur_words, cur_end
        if cur_start is None or not cur_words:
            cur_words = []
            cur_start = None
            return
        text = " ".join(cur_words).strip()
        idx = len(lines) // 4 + 1
        lines.append(str(idx))
        lines.append(f"{_srt_ts(cur_start)} --> {_srt_ts(cur_end)}")
        lines.append(text)
        lines.append("")
        cur_words = []
        cur_start = None

    for w in words:
        raw = str(w.get("word", "")).strip()
        if not raw:
            continue
        ws = float(w["start"])
        we = float(w["end"])
        if cur_start is None:
            cur_start = ws
        cur_words.append(raw)
        cur_end = we
        chunk = " ".join(cur_words)
        if (we - cur_start) >= max_dur or len(chunk) >= max_line_chars:
            flush()
    flush()
    return "\n".join(lines).rstrip() + ("\n" if lines else "")


def _srt_ts(t: float) -> str:
    if t < 0:
        t = 0.0
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    sec_i = int(s)
    ms = int(round((s - sec_i) * 1000))
    if ms >= 1000:
        ms = 999
    return f"{h:02d}:{m:02d}:{sec_i:02d},{ms:03d}"


def write_srt_from_words_json(
    words: list[dict[str, Any]],
    srt_path: Path,
) -> Path:
    srt_path = Path(srt_path)
    srt_path.write_text(words_to_srt_content(words), encoding="utf-8")
    return srt_path
