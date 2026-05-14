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
