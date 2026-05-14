"""Pick a local stock MP4: manifest, filename slugs (Storyblocks-style), optional LLM."""

from __future__ import annotations

import json
import os
import random
import re
from pathlib import Path
from typing import Any

from pipeline_core.util import ffprobe_duration_seconds

# Noise tokens in stock filenames (resolution, id markers)
_SKIP_TOKENS = frozenset(
    {
        "4k",
        "hd",
        "uhd",
        "sbv",
        "the",
        "and",
        "with",
        "from",
        "for",
        "are",
        "was",
        "his",
        "her",
        "she",
        "has",
        "have",
        "this",
        "that",
        "into",
        "over",
        "after",
        "before",
        "while",
        "during",
        "vertical",
        "horizontal",
        "loop",
        "loops",
    }
)


def _rich_haystack(topic: dict[str, Any], script: dict[str, Any]) -> str:
    """Topic + full script body — stronger than title/search_keywords alone."""
    parts = [
        str(topic.get("title") or ""),
        str(topic.get("category") or ""),
        str(topic.get("notes") or "")[:1200],
        str(script.get("search_keywords") or ""),
        str(script.get("hook") or ""),
        str(script.get("context") or ""),
        str(script.get("key_insight") or ""),
        str(script.get("cta") or ""),
        str(script.get("full_script") or "")[:2500],
    ]
    return " ".join(parts).lower()


def _slug_from_filename(stem: str) -> str:
    """Strip Storyblocks-style ``-SBV-12345-4K`` tail; keep descriptive slug."""
    s = stem.lower()
    s = re.sub(r"-sbv-\d+.*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"[-_]+(4k|hd|uhd|fhd)\s*$", "", s, flags=re.IGNORECASE)
    return s.strip("-")


def _slug_tokens(slug: str) -> list[str]:
    raw = re.split(r"[-_\s]+", slug)
    out: list[str] = []
    for t in raw:
        t = t.strip().lower()
        if len(t) < 3 or t in _SKIP_TOKENS or t.isdigit():
            continue
        out.append(t)
    return out


def score_slug_against_haystack(slug: str, haystack: str) -> int:
    """How well a filename slug (hyphenated words) overlaps the episode text."""
    tokens = _slug_tokens(slug)
    if not tokens:
        return 0
    hay_words = set(re.findall(r"[a-z]{3,}", haystack))
    score = 0
    for tok in tokens:
        if tok in haystack:
            score += 2
            continue
        if tok in hay_words:
            score += 2
            continue
        for w in hay_words:
            if len(tok) >= 4 and len(w) >= 4 and (w.startswith(tok) or tok.startswith(w)):
                score += 1
                break
    # Bonus: adjacent slug bigrams in haystack (e.g. "credit card")
    for a, b in zip(tokens, tokens[1:]):
        if f"{a} {b}" in haystack or f"{a}{b}" in haystack.replace(" ", ""):
            score += 3
    return score


def _score_entry(haystack: str, entry: dict[str, Any]) -> int:
    kws = entry.get("keywords") or entry.get("tags") or []
    if not isinstance(kws, list):
        return 0
    score = 0
    for kw in kws:
        if not isinstance(kw, str):
            continue
        k = kw.strip().lower()
        if k and k in haystack:
            score += 1
    w = entry.get("weight")
    try:
        mult = float(w) if w is not None else 1.0
    except (TypeError, ValueError):
        mult = 1.0
    return int(score * mult)


def _manifest_path(root: Path, topic: dict[str, Any]) -> Path:
    rel = str(topic.get("stock_library_manifest") or "").strip()
    if rel:
        p = Path(rel)
        return p if p.is_absolute() else (root / p)
    return root / "stock_library" / "manifest.json"


def load_manifest(root: Path, topic: dict[str, Any]) -> list[dict[str, Any]]:
    path = _manifest_path(root, topic)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "clips" in data:
        data = data["clips"]
    if not isinstance(data, list):
        return []
    return [e for e in data if isinstance(e, dict)]


def pick_from_manifest(root: Path, topic: dict[str, Any], script: dict[str, Any]) -> Path | None:
    entries = load_manifest(root, topic)
    if not entries:
        return None
    hay = _rich_haystack(topic, script)
    best_score = -1
    best_file: str | None = None
    for e in entries:
        fn = str(e.get("file") or e.get("path") or "").strip()
        if not fn.lower().endswith(".mp4"):
            continue
        sc = _score_entry(hay, e)
        if sc > best_score:
            best_score = sc
            best_file = fn
    if best_score <= 0 or not best_file:
        return None
    p = Path(best_file)
    if not p.is_absolute():
        p = (root / "stock_library" / best_file).resolve()
    else:
        p = p.resolve()
    return p if p.is_file() else None


def _resolve_library_mp4(root: Path, fn: str) -> Path | None:
    fn = str(fn or "").strip()
    if not fn.lower().endswith(".mp4"):
        return None
    p = Path(fn)
    if p.is_absolute():
        p = p.resolve()
    else:
        p = (root / "stock_library" / fn).resolve()
    return p if p.is_file() else None


def _clip_duration_seconds(path: Path) -> float:
    try:
        return max(0.05, float(ffprobe_duration_seconds(path)))
    except Exception:
        return 15.0


def ranked_stock_library_paths(
    root: Path,
    topic: dict[str, Any],
    script: dict[str, Any],
    *,
    haystack_override: str | None = None,
) -> list[Path]:
    """
    Order all ``stock_library/*.mp4`` for multi-clip selection.

    Priorities mirror ``pick_stock_library_file``: by ``STOCK_LIBRARY_PICK_MODE``,
    manifest scores (``smart`` only), then slug scores, with remaining files
    appended alphabetically. ``slug`` skips manifest and uses filename slugs only.

    If ``haystack_override`` is set (e.g. one script beat), scores use it instead of
    the full topic+script haystack — for script-aligned B-roll per segment.
    """
    mode = (os.environ.get("STOCK_LIBRARY_PICK_MODE") or "smart").strip().lower()
    lib = root / "stock_library"
    hay = (
        haystack_override.lower()
        if haystack_override is not None
        else _rich_haystack(topic, script)
    )
    seen: set[Path] = set()
    out: list[Path] = []

    def add_unique(p: Path) -> None:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            out.append(rp)

    if mode == "random":
        mp4s = list(lib.glob("*.mp4"))
        random.shuffle(mp4s)
        for p in mp4s:
            add_unique(p)
        return out

    if mode == "first":
        for p in sorted(lib.glob("*.mp4")):
            add_unique(p)
        return out

    if mode == "manifest":
        scored: list[tuple[int, int, Path]] = []
        for idx, e in enumerate(load_manifest(root, topic)):
            fn = str(e.get("file") or e.get("path") or "").strip()
            p = _resolve_library_mp4(root, fn)
            if p is None:
                continue
            sc = _score_entry(hay, e)
            if sc <= 0:
                continue
            scored.append((sc, idx, p))
        scored.sort(key=lambda x: (-x[0], x[1]))
        for *_, p in scored:
            add_unique(p)
        for p in sorted(lib.glob("*.mp4")):
            add_unique(p)
        return out

    # --- smart: manifest keyword matches first; slug skips this block ---
    if mode == "smart":
        scored_m: list[tuple[int, int, Path]] = []
        for idx, e in enumerate(load_manifest(root, topic)):
            fn = str(e.get("file") or e.get("path") or "").strip()
            p = _resolve_library_mp4(root, fn)
            if p is None:
                continue
            sc = _score_entry(hay, e)
            if sc <= 0:
                continue
            scored_m.append((sc, idx, p))
        scored_m.sort(key=lambda x: (-x[0], x[1]))
        for *_, p in scored_m:
            add_unique(p)

    slugged: list[tuple[int, Path]] = []
    for p in sorted(lib.glob("*.mp4")):
        rp = p.resolve()
        if rp in seen:
            continue
        slug = _slug_from_filename(p.stem)
        sc = score_slug_against_haystack(slug, hay)
        if sc > 0:
            slugged.append((sc, rp))
    slugged.sort(key=lambda x: (-x[0], x[1].name))
    for _, p in slugged:
        add_unique(p)

    for p in sorted(lib.glob("*.mp4")):
        add_unique(p)

    return out


def pick_stock_paths_filling_duration(
    root: Path,
    topic: dict[str, Any],
    script: dict[str, Any],
    *,
    min_total_seconds: float,
    max_clips: int = 12,
) -> list[Path]:
    """
    Take clips from ``ranked_stock_library_paths`` until summed duration
    is at least ``min_total_seconds`` or ``max_clips`` is reached.

    If the library cannot reach that total, returns as many clips as were
    taken (mux still loops the concatenated result to the voice track).
    """
    ranked = ranked_stock_library_paths(root, topic, script)
    if not ranked:
        return []
    cap = max(1, int(max_clips))
    target = max(0.5, float(min_total_seconds))
    picked: list[Path] = []
    total = 0.0
    for p in ranked:
        if len(picked) >= cap:
            break
        picked.append(p.resolve())
        total += _clip_duration_seconds(p)
        if total >= target:
            break
    return picked


def _haystack_for_beat(
    topic: dict[str, Any], script: dict[str, Any], beat_text: str
) -> str:
    """Narrow text for scoring one narration beat (hook / context / …)."""
    parts = [
        str(topic.get("title") or ""),
        str(topic.get("category") or ""),
        str(topic.get("notes") or "")[:500],
        str(script.get("search_keywords") or ""),
        beat_text.strip(),
    ]
    return " ".join(parts).lower()


def script_alignment_beat_texts(script: dict[str, Any]) -> list[str]:
    """
    Beats follow the script generator schema: hook → context → key_insight → cta.
    Empty fields are skipped (still contiguous in ``full_script`` order).

    Legacy ``script.json`` may still have ``mid_hook``; when present, its text is
    prepended to the key_insight beat for alignment (one B-roll segment, matches audio).
    """
    keys = ("hook", "context", "key_insight", "cta")
    out: list[str] = []
    legacy_mid = str(script.get("mid_hook") or "").strip()
    for k in keys:
        t = str(script.get(k) or "").strip()
        if k == "key_insight" and legacy_mid:
            t = f"{legacy_mid} {t}".strip() if t else legacy_mid
        if t:
            out.append(t)
    if not out:
        fs = str(script.get("full_script") or "").strip()
        if fs:
            out.append(fs)
    return out


def proportional_beat_durations(
    beat_texts: list[str], total_seconds: float
) -> list[float]:
    """Split voice duration by word count per beat; last beat absorbs rounding."""
    total_seconds = max(0.5, float(total_seconds))
    n = len(beat_texts)
    if n == 0:
        return []
    if n == 1:
        return [total_seconds]
    ws = [max(1, len(t.split())) for t in beat_texts]
    tw = sum(ws)
    raw = [total_seconds * (w / tw) for w in ws]
    acc = sum(raw[:-1])
    last = max(0.2, total_seconds - acc)
    out = [*raw[:-1], last]
    return [float(x) for x in out]


def _pick_first_prefer_unused(ranked: list[Path], used: set[Path]) -> Path | None:
    if not ranked:
        return None
    for p in ranked:
        rp = p.resolve()
        if rp not in used:
            return rp
    return ranked[0].resolve()


def pick_stock_script_aligned_plan(
    root: Path,
    topic: dict[str, Any],
    script: dict[str, Any],
    voice_seconds: float,
    *,
    beat_time_ranges: list[tuple[float, float]] | None = None,
) -> list[tuple[Path, float]] | None:
    """
    One stock clip per script beat.

    With ``beat_time_ranges`` (from Whisper word timestamps), each clip length matches
    wall-clock speech for that beat. Otherwise durations follow word-count shares
    of ``hook`` / ``context`` / ``key_insight`` / ``cta``.
    """
    beats = script_alignment_beat_texts(script)
    if not beats:
        return None
    if (
        beat_time_ranges is not None
        and len(beat_time_ranges) == len(beats)
    ):
        durations = [max(0.1, e - s) for s, e in beat_time_ranges]
    else:
        durations = proportional_beat_durations(beats, voice_seconds)
    if len(durations) != len(beats):
        return None
    if voice_seconds > 0 and durations:
        drift = float(voice_seconds) - sum(durations)
        if abs(drift) > 0.04:
            durations[-1] = max(0.1, durations[-1] + drift)
    used: set[Path] = set()
    plan: list[tuple[Path, float]] = []
    for text, dur in zip(beats, durations):
        hay = _haystack_for_beat(topic, script, text)
        ranked = ranked_stock_library_paths(
            root, topic, script, haystack_override=hay
        )
        if not ranked:
            return None
        clip = _pick_first_prefer_unused(ranked, used)
        if clip is None:
            return None
        used.add(clip.resolve())
        plan.append((clip.resolve(), float(dur)))
    return plan if plan else None


def pick_by_filename_slugs(library_dir: Path, haystack: str) -> Path | None:
    """Use descriptive hyphenated filenames (e.g. Storyblocks) as token bags vs episode text."""
    best: tuple[int, str] = (-1, "")
    for p in sorted(library_dir.glob("*.mp4")):
        slug = _slug_from_filename(p.stem)
        sc = score_slug_against_haystack(slug, haystack)
        key = p.name
        if sc > best[0] or (sc == best[0] and key < best[1]):
            best = (sc, key)
    if best[0] <= 0:
        return None
    return (library_dir / best[1]).resolve()


def _llm_picker_enabled(topic: dict[str, Any]) -> bool:
    if str(topic.get("stock_library_picker") or "").strip().lower() == "llm":
        return True
    return (os.environ.get("STOCK_LIBRARY_PICKER") or "").strip().lower() == "llm"


def pick_by_llm(
    root: Path,
    topic: dict[str, Any],
    script: dict[str, Any],
    library_dir: Path,
    *,
    max_candidates: int = 35,
) -> Path | None:
    """Claude chooses best clip from shortlist (filename-ranked) when semantic match matters."""
    api_key = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if not api_key:
        return None

    import anthropic

    hay = _rich_haystack(topic, script)
    ranked: list[tuple[int, Path]] = []
    for p in library_dir.glob("*.mp4"):
        slug = _slug_from_filename(p.stem)
        ranked.append((score_slug_against_haystack(slug, hay), p))
    ranked.sort(key=lambda x: (-x[0], x[1].name))
    candidates = [p for _, p in ranked[:max_candidates]]
    if not candidates:
        return None

    lines = [f"{i+1}. {p.name}" for i, p in enumerate(candidates)]
    user = (
        "Pick the ONE stock video filename that best matches the B-roll needs for this "
        "finance education YouTube Short. Filenames are hyphenated descriptions (not tags).\n\n"
        f"Topic title: {topic.get('title', '')}\n"
        f"Category: {topic.get('category', '')}\n\n"
        "Script (voiceover):\n"
        f"{(script.get('full_script') or '')[:2200]}\n\n"
        "Candidate filenames (choose by exact name):\n"
        + "\n".join(lines)
        + '\n\nReturn JSON only: {"filename":"<exact filename from list>"}'
    )

    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model,
        max_tokens=200,
        system="Return JSON only. No markdown. The filename must match one candidate exactly.",
        messages=[{"role": "user", "content": user}],
    )
    block = msg.content[0]
    if block.type != "text":
        return None
    text = block.text.strip()
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        text = m.group(0)
    data = json.loads(text)
    fn = str(data.get("filename") or "").strip()
    if not fn:
        return None
    path = (library_dir / fn).resolve()
    return path if path.is_file() else None


def pick_random_mp4(library_dir: Path) -> Path | None:
    mp4s = sorted(library_dir.glob("*.mp4"))
    if not mp4s:
        return None
    return random.choice(mp4s)


def pick_first_mp4(library_dir: Path) -> Path | None:
    mp4s = sorted(library_dir.glob("*.mp4"))
    return mp4s[0] if mp4s else None


def pick_stock_library_file(
    root: Path,
    topic: dict[str, Any],
    script: dict[str, Any],
) -> Path | None:
    """
    Resolve a stock MP4 when ``stock_library_auto`` is enabled.

    ``STOCK_LIBRARY_PICK_MODE``: ``smart`` (default), ``slug``, ``manifest``, ``random``, ``first``.

    **smart:** manifest if any keyword row scores > 0; else filename slug match on ``.mp4`` names;
    **slug:** skip manifest; go straight to slug scoring (then optional LLM / fallback), same as smart
    after the manifest step. If still no match and ``STOCK_LIBRARY_PICKER=llm`` (or topic ``stock_library_picker``),
    Claude picks from top filename-ranked candidates; else ``STOCK_LIBRARY_FALLBACK``.
    """
    mode = (os.environ.get("STOCK_LIBRARY_PICK_MODE") or "smart").strip().lower()
    lib = root / "stock_library"
    lib.mkdir(parents=True, exist_ok=True)

    if mode == "random":
        return pick_random_mp4(lib)
    if mode == "first":
        return pick_first_mp4(lib)

    hay = _rich_haystack(topic, script)

    if mode == "manifest":
        picked = pick_from_manifest(root, topic, script)
        if picked is not None:
            return picked
        fb = (os.environ.get("STOCK_LIBRARY_FALLBACK") or "none").strip().lower()
        if fb == "random":
            return pick_random_mp4(lib)
        if fb == "first":
            return pick_first_mp4(lib)
        return None

    if mode != "slug":
        picked = pick_from_manifest(root, topic, script)
        if picked is not None:
            return picked

    picked = pick_by_filename_slugs(lib, hay)
    if picked is not None:
        return picked

    if _llm_picker_enabled(topic):
        picked = pick_by_llm(root, topic, script, lib)
        if picked is not None:
            return picked

    fb = (os.environ.get("STOCK_LIBRARY_FALLBACK") or "none").strip().lower()
    if fb == "random":
        return pick_random_mp4(lib)
    if fb == "first":
        return pick_first_mp4(lib)
    return None


def stock_library_auto_enabled(topic: dict[str, Any]) -> bool:
    if topic.get("stock_library_auto") is True:
        return True
    env = (os.environ.get("STOCK_LIBRARY_AUTO") or "").strip().lower()
    return env in ("1", "true", "yes", "on")


def stock_library_multi_enabled(topic: dict[str, Any]) -> bool:
    if topic.get("stock_library_multi") is False:
        return False
    if topic.get("stock_library_multi") is True:
        return True
    env = (os.environ.get("STOCK_LIBRARY_MULTI") or "").strip().lower()
    return env in ("1", "true", "yes", "on")


def stock_library_multi_max_clips() -> int:
    raw = (os.environ.get("STOCK_LIBRARY_MULTI_MAX") or "12").strip()
    try:
        n = int(raw)
    except ValueError:
        n = 12
    return max(1, min(n, 48))


def stock_library_script_align_enabled(topic: dict[str, Any]) -> bool:
    if topic.get("stock_library_script_align") is False:
        return False
    if topic.get("stock_library_script_align") is True:
        return True
    env = (os.environ.get("STOCK_LIBRARY_SCRIPT_ALIGN") or "").strip().lower()
    return env in ("1", "true", "yes", "on")


def stock_library_script_align_use_whisper(topic: dict[str, Any]) -> bool:
    """When False, script-aligned B-roll skips Whisper and uses proportional timing only."""
    if topic.get("stock_library_script_align_whisper") is False:
        return False
    env = (os.environ.get("STOCK_LIBRARY_SCRIPT_ALIGN_WHISPER") or "1").strip().lower()
    return env not in ("0", "false", "no", "off")
