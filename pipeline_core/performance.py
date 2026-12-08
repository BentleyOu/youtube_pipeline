"""Summarise output/performance.json (from scripts/fetch_performance.py) for topic picking."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

PERFORMANCE_PATH = Path(__file__).resolve().parents[1] / "output" / "performance.json"


def performance_notes(path: Path = PERFORMANCE_PATH, *, min_age_hours: int = 48, n: int = 5) -> str:
    """Return a short prompt block naming the best and worst public videos, or "" if too little data."""
    try:
        videos = json.loads(path.read_text())["videos"]
    except (OSError, ValueError, KeyError):
        return ""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=min_age_hours)

    def old_enough(v: dict) -> bool:
        try:
            return datetime.fromisoformat(v["uploaded_at"]) <= cutoff
        except (KeyError, TypeError, ValueError):
            return True

    pool = [v for v in videos if v.get("privacy") == "public" and old_enough(v)]
    if len(pool) < 4:
        return ""
    pool.sort(key=lambda v: v["views"], reverse=True)
    k = min(n, len(pool) // 2)

    def fmt(v: dict) -> str:
        tag = f" [{v['series']}]" if v.get("series") else ""
        return f"- {v['title']}{tag}: {v['views']} views, {v['likes']} likes"

    return "\n".join([
        "How our published Shorts performed (views after at least 2 days). Lean towards the angles, "
        "series and kinds of question behind the top ones; avoid what the bottom ones have in common. "
        "Don't copy titles.",
        "Top:", *map(fmt, pool[:k]),
        "Bottom:", *map(fmt, pool[-k:]),
    ])
