from __future__ import annotations

import os
from pathlib import Path

import requests


def synthesize_voice(text: str, out_mp3: Path, *, voice_id: str | None = None) -> Path:
    key = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()
    vid = (voice_id or "").strip() or (os.environ.get("ELEVENLABS_VOICE_ID") or "").strip()
    if not key or not vid:
        raise RuntimeError(
            "ELEVENLABS_API_KEY and a voice ID must be set "
            "(elevenlabs_voice_id on topic / ELEVENLABS_VOICE_ID in .env)"
        )

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}"
    headers = {"xi-api-key": key, "Content-Type": "application/json"}
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.65, "similarity_boost": 0.8},
    }
    r = requests.post(url, headers=headers, json=payload, timeout=120)
    if not r.ok:
        snippet = (r.text or "")[:800]
        hint = (
            " If status is 404, ELEVENLABS_VOICE_ID is wrong or this key cannot access that voice. "
            "Run: python scripts/list_elevenlabs_voices.py"
        )
        raise RuntimeError(f"ElevenLabs HTTP {r.status_code}: {snippet}{hint}")
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_mp3.write_bytes(r.content)
    return out_mp3


def synthesize_voice_with_timings(
    text: str, out_mp3: Path, *, voice_id: str | None = None
) -> list[dict]:
    """Like synthesize_voice, but also returns per-character timings.

    Returns ElevenLabs' alignment as a list of {"char", "start", "end"} (seconds),
    which scene_timing.words_from_chars turns into word timings.
    """
    import base64

    key = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()
    vid = (voice_id or "").strip() or (os.environ.get("ELEVENLABS_VOICE_ID") or "").strip()
    if not key or not vid:
        raise RuntimeError(
            "ELEVENLABS_API_KEY and a voice ID must be set "
            "(elevenlabs_voice_id on topic / ELEVENLABS_VOICE_ID in .env)"
        )
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps"
    headers = {"xi-api-key": key, "Content-Type": "application/json"}
    payload = {
        "text": text,
        "model_id": os.environ.get("ELEVENLABS_MODEL_ID") or "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.65, "similarity_boost": 0.8},
    }
    r = requests.post(url, headers=headers, json=payload, timeout=180)
    if not r.ok:
        raise RuntimeError(f"ElevenLabs HTTP {r.status_code}: {(r.text or '')[:800]}")
    data = r.json()
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_mp3.write_bytes(base64.b64decode(data["audio_base64"]))
    al = data.get("alignment") or data.get("normalized_alignment")
    if not al:
        raise RuntimeError("ElevenLabs returned no alignment")
    return [
        {"char": c, "start": s, "end": e}
        for c, s, e in zip(
            al["characters"],
            al["character_start_times_seconds"],
            al["character_end_times_seconds"],
        )
    ]
