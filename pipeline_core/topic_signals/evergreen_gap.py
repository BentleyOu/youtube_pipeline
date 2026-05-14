"""Pre-banked topic angles when live signals are thin (gap-fill for topic_signals)."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any


def load_evergreen_topics(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and isinstance(raw.get("topics"), list):
        rows = raw["topics"]
    elif isinstance(raw, list):
        rows = raw
    else:
        return []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        eid = str(row.get("id") or row.get("evergreen_id") or "").strip()
        title = str(row.get("title") or "").strip()
        summary = str(row.get("summary") or row.get("angle") or "").strip()
        if not eid or not title or not summary:
            continue
        out.append({"id": eid, "title": title, "summary": summary})
    return out


def pick_evergreen_candidates(
    cfg: dict[str, Any],
    root: Path,
    *,
    need: int,
    day_iso: str,
) -> list[dict[str, Any]]:
    """
    Return up to ``need`` synthetic candidates (``source``: ``evergreen``) from the JSON pool.

    Selection is deterministic per ``day_iso`` (stable for the same calendar day) but varies
    across days so the channel rotates angles when news is quiet.
    """
    if need < 1:
        return []
    gf = cfg.get("gap_fill")
    if not isinstance(gf, dict) or not gf.get("enabled"):
        return []
    rel = str(gf.get("evergreen_topics_file") or "topics/evergreen_topics.json").strip()
    path = (root / rel).resolve() if not Path(rel).is_absolute() else Path(rel).resolve()
    pool = load_evergreen_topics(path)
    if not pool:
        return []

    rng = random.Random(day_iso + "|" + str(len(pool)))
    order = list(range(len(pool)))
    rng.shuffle(order)

    cands: list[dict[str, Any]] = []
    for i in order:
        if len(cands) >= need:
            break
        row = pool[i]
        summary = (
            f"Evergreen angle (pre-banked; low live-signal day): {row['title']}\n"
            f"Producer notes: {row['summary']}\n"
            f"Evergreen id: {row['id']}"
        )
        cands.append(
            {
                "source": "evergreen",
                "title": row["title"][:500],
                "summary": summary,
                "evergreen_id": row["id"],
                "sort_key": (0, 0, 0, 0, 0),
            }
        )
    return cands
