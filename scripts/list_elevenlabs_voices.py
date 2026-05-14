#!/usr/bin/env python3
"""List ElevenLabs voices available to your API key (prints voice_id for .env)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=True)


def main() -> int:
    key = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()
    if not key:
        print("Set ELEVENLABS_API_KEY in pipeline/.env", file=sys.stderr)
        return 1
    r = requests.get(
        "https://api.elevenlabs.io/v1/voices",
        headers={"xi-api-key": key},
        timeout=60,
    )
    if not r.ok:
        print(f"HTTP {r.status_code}: {r.text[:500]}", file=sys.stderr)
        return 1
    data = r.json()
    voices = data.get("voices") or []
    if not voices:
        print("No voices returned. Check API key permissions (voices_read) or account access.")
        return 0
    for v in voices:
        print(json.dumps({"name": v.get("name"), "voice_id": v.get("voice_id")}))
    print(f"\n# Copy a voice_id into .env: ELEVENLABS_VOICE_ID=...", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
