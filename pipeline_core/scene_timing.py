"""Word timings -> scene start/end times and Remotion render props."""

from __future__ import annotations

import re
from typing import Any

TAIL = 0.6  # seconds the last scene holds after the final word


def words_from_chars(chars: list[dict]) -> list[dict]:
    """Group ElevenLabs character timings into words split on whitespace."""
    words: list[dict] = []
    cur: list[dict] = []
    for c in chars + [{"char": " ", "start": 0, "end": 0}]:
        if c["char"].isspace():
            if cur:
                words.append({
                    "text": "".join(x["char"] for x in cur),
                    "start": round(cur[0]["start"], 3),
                    "end": round(cur[-1]["end"], 3),
                })
            cur = []
        else:
            cur.append(c)
    return words


def estimate_words(text: str, start: float = 0.3) -> list[dict]:
    """Rough timings (about 2.6 words a second) for previews without audio."""
    t, out = start, []
    for tok in text.split():
        dur = 0.14 + 0.045 * len(re.sub(r"\W", "", tok))
        out.append({"text": tok, "start": round(t, 3), "end": round(t + dur, 3)})
        t += dur + 0.05
        if re.search(r"[.!?]$", tok):
            t += 0.25
    return out


def assign_scene_times(beats: list[dict], words: list[dict]) -> list[dict]:
    """Each scene runs from its beat's first word to the next beat's first word.

    Beats are matched to the word stream by word count, so the narration sent
    to TTS must be the beats joined with spaces (scene_script.full_narration).
    """
    counts = [len(b["narration"].split()) for b in beats]
    if sum(counts) != len(words):
        raise ValueError(
            f"narration has {sum(counts)} words but timings have {len(words)}; "
            "TTS text must equal the joined beats"
        )
    scenes, i = [], 0
    starts = []
    for n in counts:
        starts.append(words[i]["start"])
        i += n
    end_all = words[-1]["end"] + TAIL
    for k, b in enumerate(beats):
        start = 0.0 if k == 0 else max(0.0, starts[k] - 0.15)
        end = (starts[k + 1] - 0.15) if k + 1 < len(beats) else end_all
        scenes.append({**b["scene"], "start": round(start, 3), "end": round(end, 3)})
    return scenes


def build_render_props(
    script: dict[str, Any],
    words: list[dict],
    *,
    audio_src: str | None,
    accent: str | None = None,
    style: str | None = None,
    host: dict | None = None,
    series: str | None = None,
) -> dict[str, Any]:
    props: dict[str, Any] = {
        "title": script.get("youtube_title", ""),
        "words": words,
        "scenes": assign_scene_times(script["beats"], words),
    }
    if audio_src:
        props["audioSrc"] = audio_src
    if accent:
        props["accent"] = accent
    if style:
        props["style"] = style
    if host:
        props["host"] = host
    if series:
        props["series"] = series
    return props
