"""The illustrated style's Lottie prop library (renderer/public/lottie/manifest.json)."""

from __future__ import annotations

import json
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "renderer" / "public" / "lottie" / "manifest.json"


def lottie_animations() -> list[dict]:
    try:
        return json.loads(MANIFEST.read_text()).get("animations", [])
    except (OSError, ValueError):
        return []


def lottie_names() -> set[str]:
    return {a["name"] for a in lottie_animations()}
