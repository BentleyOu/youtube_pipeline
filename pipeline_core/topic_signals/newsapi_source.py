"""Optional NewsAPI.org headlines as topic candidates (requires API key; check NewsAPI ToS for commercial use)."""

from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Any

import requests


def _sort_key_from_iso(published_at: str) -> tuple[int, int, int, int, int]:
    s = (published_at or "").strip()[:10]
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        try:
            y, m, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
            return (y, m, d, 12, 0)
        except ValueError:
            pass
    return (0, 0, 0, 0, 0)


def fetch_newsapi_candidates(cfg: dict[str, Any], *, api_key: str) -> list[dict[str, Any]]:
    """
    Return candidate dicts (``source``: ``newsapi``) from NewsAPI ``/v2/everything``.

    Respects ``cfg["newsapi"]``: ``enabled``, ``query``, ``language``, ``page_size``,
    ``from_days_back`` (default 2; developer tiers often require a recent ``from`` window).
    """
    block = cfg.get("newsapi")
    if not isinstance(block, dict) or not block.get("enabled"):
        return []
    key = (api_key or "").strip()
    if not key:
        return []

    q = str(block.get("query") or "finance OR economy OR markets").strip()
    lang = str(block.get("language") or "en").strip()[:5]
    page_size = min(100, max(1, int(block.get("page_size") or 25)))
    days_back = max(1, min(30, int(block.get("from_days_back") or 2)))
    from_day = (date.today() - timedelta(days=days_back)).isoformat()

    url = "https://newsapi.org/v2/everything"
    params = {
        "q": q,
        "from": from_day,
        "sortBy": "publishedAt",
        "pageSize": str(page_size),
        "language": lang,
        "apiKey": key,
    }
    try:
        r = requests.get(
            url,
            params=params,
            timeout=45,
            headers={"User-Agent": "Mozilla/5.0 (compatible; pipeline-topic-signals/1.1)"},
        )
        r.raise_for_status()
        data = r.json()
    except Exception:
        return []

    if data.get("status") != "ok":
        return []

    articles = data.get("articles")
    if not isinstance(articles, list):
        return []

    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for a in articles:
        if not isinstance(a, dict):
            continue
        title = str(a.get("title") or "").strip()
        link = str(a.get("url") or "").strip()
        if not title or not link or link in seen:
            continue
        seen.add(link)
        desc = str(a.get("description") or a.get("content") or "").strip()
        src = ""
        s = a.get("source")
        if isinstance(s, dict):
            src = str(s.get("name") or "")
        pub = str(a.get("publishedAt") or "")[:32]
        summary = f"NewsAPI headline: {title}\nSource: {src}\nURL: {link}\nPublished: {pub}"
        if desc:
            summary += f"\nTeaser: {desc[:800]}"
        out.append(
            {
                "source": "newsapi",
                "title": title[:500],
                "summary": summary,
                "news_url": link,
                "news_published_at": pub,
                "news_source_name": src[:200],
                "sort_key": _sort_key_from_iso(pub),
            }
        )
    return out


def newsapi_api_key(cfg: dict[str, Any]) -> str:
    block = cfg.get("newsapi")
    env_name = "NEWSAPI_KEY"
    if isinstance(block, dict) and block.get("api_key_env"):
        env_name = str(block["api_key_env"]).strip() or env_name
    return (os.environ.get(env_name) or "").strip()
