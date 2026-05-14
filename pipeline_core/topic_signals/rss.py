from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import feedparser
import requests


@dataclass
class RssItem:
    feed_url: str
    entry_id: str
    title: str
    link: str
    summary: str
    sort_key: tuple[int, int, int, int, int]


def _entry_id(entry: Any) -> str:
    eid = getattr(entry, "id", None) or getattr(entry, "link", None) or ""
    return str(eid).strip() or str(getattr(entry, "link", "")).strip()


def _entry_title(entry: Any) -> str:
    t = getattr(entry, "title", None) or ""
    return str(t).strip() or "(no title)"


def _entry_link(entry: Any) -> str:
    return str(getattr(entry, "link", "") or "").strip()


def _entry_summary(entry: Any) -> str:
    s = getattr(entry, "summary", None) or getattr(entry, "description", None) or ""
    if not isinstance(s, str):
        return ""
    t = s.replace("\n", " ").strip()
    return t[:2000]


def _sort_key(entry: Any) -> tuple[int, int, int, int, int]:
    t = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if t:
        return (t.tm_year, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min)
    return (0, 0, 0, 0, 0)


def fetch_feed_head(feed_url: str) -> RssItem | None:
    """Return the single newest entry, or None. Uses ``requests`` for TLS (certifi)."""
    r = requests.get(
        feed_url,
        timeout=60,
        headers={"User-Agent": "Mozilla/5.0 (compatible; pipeline-topic-signals/1.0)"},
    )
    r.raise_for_status()
    parsed = feedparser.parse(r.content)
    if getattr(parsed, "bozo", False) and not parsed.entries:
        raise ValueError(
            f"RSS parse failed for {feed_url}: {getattr(parsed, 'bozo_exception', 'unknown')}"
        )
    entries = list(parsed.entries or [])
    if not entries:
        return None
    entries.sort(key=_sort_key, reverse=True)
    e = entries[0]
    eid = _entry_id(e)
    if not eid:
        return None
    return RssItem(
        feed_url=feed_url,
        entry_id=eid,
        title=_entry_title(e),
        link=_entry_link(e),
        summary=_entry_summary(e),
        sort_key=_sort_key(e),
    )


def head_is_newer_than_stored(head: RssItem, *, last_entry_id: str | None) -> bool:
    """True when the feed has a new lead item vs stored id (after bootstrap)."""
    if last_entry_id is None:
        return False
    return head.entry_id != last_entry_id


def fetch_new_entries_since(
    feed_url: str,
    last_entry_id: str,
    *,
    max_items: int = 30,
) -> list[RssItem]:
    """
    Return entries **newer** than ``last_entry_id``, newest first, up to ``max_items``.

    Walks the feed from the head until ``last_entry_id`` is found. If ``last_entry_id``
    never appears within the first ``max_items * 3`` raw entries, returns an empty list
    (re-bootstrap that feed).
    """
    r = requests.get(
        feed_url,
        timeout=60,
        headers={"User-Agent": "Mozilla/5.0 (compatible; pipeline-topic-signals/1.0)"},
    )
    r.raise_for_status()
    parsed = feedparser.parse(r.content)
    if getattr(parsed, "bozo", False) and not parsed.entries:
        raise ValueError(
            f"RSS parse failed for {feed_url}: {getattr(parsed, 'bozo_exception', 'unknown')}"
        )
    entries = list(parsed.entries or [])
    entries.sort(key=_sort_key, reverse=True)
    out: list[RssItem] = []
    scan_limit = max(max_items * 4, 40)
    scanned = 0
    for e in entries:
        scanned += 1
        if scanned > scan_limit:
            break
        eid = _entry_id(e)
        if not eid:
            continue
        if eid == last_entry_id:
            break
        out.append(
            RssItem(
                feed_url=feed_url,
                entry_id=eid,
                title=_entry_title(e),
                link=_entry_link(e),
                summary=_entry_summary(e),
                sort_key=_sort_key(e),
            )
        )
        if len(out) >= max_items:
            break
    return out
