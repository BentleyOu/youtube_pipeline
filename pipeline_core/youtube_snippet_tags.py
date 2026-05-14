"""YouTube Data API ``snippet.tags`` limits for ``videos.insert`` / ``videos.update``.

The API rejects ``invalidTags`` when the serialized tag list exceeds **500 characters**:
body length + commas between tags + **2 characters per tag that contains a space**
(implicit wrapping in quotes). See:
https://developers.google.com/youtube/v3/docs/videos#resource-representation
"""

from __future__ import annotations

TAG_MAX_LEN = 30
TAG_MIN_LEN = 2
DEFAULT_SNIPPET_TAGS_BUDGET = 500


def snippet_tags_char_budget(tags: list[str]) -> int:
    """Total character budget YouTube applies to ``snippet.tags``."""
    tags = [t for t in tags if t]
    if not tags:
        return 0
    commas = len(tags) - 1
    body = sum(len(t) for t in tags)
    quote_overhead = sum(2 for t in tags if " " in t)
    return body + commas + quote_overhead


def clip_tags_for_youtube_snippet(
    tags: list[str],
    *,
    max_budget: int = DEFAULT_SNIPPET_TAGS_BUDGET,
    max_count: int = 30,
) -> list[str]:
    """Sanitize tags (length, strip unsafe chars), dedupe case-insensitively, drop from the end until within ``max_budget``."""
    out: list[str] = []
    for raw in tags:
        t = raw.strip().replace("<", "").replace(">", "")[:TAG_MAX_LEN]
        if len(t) < TAG_MIN_LEN:
            continue
        out.append(t)
    seen: set[str] = set()
    deduped: list[str] = []
    for t in out:
        low = t.lower()
        if low not in seen:
            seen.add(low)
            deduped.append(t)
    deduped = deduped[:max_count]
    while deduped and snippet_tags_char_budget(deduped) > max_budget:
        deduped.pop()
    return deduped
