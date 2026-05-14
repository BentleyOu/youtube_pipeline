"""Storyblocks / VideoBlocks API v2 — search + download stock video (partner API keys)."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

AUTH_EXPIRY_SECONDS = 12 * 60 * 60
DEFAULT_BASE = "https://api.videoblocks.com/api/v2/videos"


def _api_base() -> str:
    return (os.environ.get("STORYBLOCKS_API_BASE") or DEFAULT_BASE).rstrip("/")


def _url_and_pathname(rel: str) -> tuple[str, str]:
    rel = rel.lstrip("/")
    url = f"{_api_base()}/{rel}"
    pathname = urlparse(url).path
    return url, pathname


def _credentials() -> tuple[str, str, str, str]:
    public_key = (os.environ.get("STORYBLOCKS_PUBLIC_KEY") or "").strip()
    private_key = (os.environ.get("STORYBLOCKS_PRIVATE_KEY") or "").strip()
    project_id = (os.environ.get("STORYBLOCKS_PROJECT_ID") or "pipeline").strip()
    user_id = (os.environ.get("STORYBLOCKS_USER_ID") or "pipeline-user").strip()
    if not public_key or not private_key:
        raise RuntimeError(
            "Storyblocks API keys missing. Set STORYBLOCKS_PUBLIC_KEY and STORYBLOCKS_PRIVATE_KEY "
            "in .env (see https://developer.storyblocks.com/)."
        )
    return public_key, private_key, project_id, user_id


def _auth_params(pathname: str, public_key: str, private_key: str) -> dict[str, str | int]:
    """VideoBlocks client: HMAC-SHA256(key=private_key+expires, msg=pathname)."""
    expires = int(time.time()) + AUTH_EXPIRY_SECONDS
    key_material = (private_key + str(expires)).encode("utf-8")
    digest = hmac.new(key_material, pathname.encode("utf-8"), hashlib.sha256).hexdigest()
    return {"EXPIRES": expires, "HMAC": digest, "APIKEY": public_key}


def _get(rel: str, params: dict[str, Any]) -> dict[str, Any]:
    public_key, private_key, _, _ = _credentials()
    url, pathname = _url_and_pathname(rel)
    auth = _auth_params(pathname, public_key, private_key)
    merged: dict[str, Any] = {**params, **auth}
    r = requests.get(url, params=merged, timeout=120)
    try:
        data = r.json()
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Storyblocks API invalid JSON ({r.status_code}): {r.text[:500]}") from e
    if r.status_code >= 400:
        err = data if isinstance(data, dict) else {}
        raise RuntimeError(f"Storyblocks API error {r.status_code}: {err!r}")
    if isinstance(data, dict) and data.get("errors"):
        raise RuntimeError(f"Storyblocks API errors: {data.get('errors')!r}")
    if not isinstance(data, dict):
        raise RuntimeError(f"Storyblocks unexpected response type: {type(data)}")
    return data


def _pick_mp4_url(download_payload: dict[str, Any]) -> str | None:
    block = download_payload.get("MP4") or download_payload.get("mp4")
    if not isinstance(block, dict):
        return None
    for key in ("_1080p", "1080p", "_720p", "720p", "_2160p", "2160p", "_540p", "540p"):
        u = block.get(key)
        if isinstance(u, str) and u.startswith("https://"):
            return u
    for u in block.values():
        if isinstance(u, str) and u.startswith("https://"):
            return u
    return None


def _search_one(keywords: str, *, project_id: str, user_id: str, num_results: int = 15) -> int | None:
    data = _get(
        "search",
        {
            "keywords": keywords[:120],
            "results_per_page": num_results,
            "project_id": project_id,
            "user_id": user_id,
        },
    )
    rows = data.get("results") or []
    if not rows or not isinstance(rows, list):
        return None
    first = rows[0]
    if not isinstance(first, dict):
        return None
    sid = first.get("id")
    if sid is None:
        return None
    return int(sid)


def _download_to(stock_item_id: int, dest: Path, *, project_id: str, user_id: str) -> None:
    data = _get(
        f"stock-item/download/{stock_item_id}",
        {
            "project_id": project_id,
            "user_id": user_id,
        },
    )
    url = _pick_mp4_url(data)
    if not url:
        raise RuntimeError(f"Storyblocks download had no MP4 URL: keys={list(data.keys())!r}")

    dest.parent.mkdir(parents=True, exist_ok=True)
    dr = requests.get(url, timeout=180)
    dr.raise_for_status()
    dest.write_bytes(dr.content)


def fetch_storyblocks_mp4(keywords: str | list[str], dest: Path) -> Path:
    """
    Search VideoBlocks with the first successful query, download best MP4, write ``dest``.

    Same outer contract as ``video_pexels.fetch_stock_mp4`` (string or ordered fallback list).
    """
    _, _, project_id, user_id = _credentials()

    if isinstance(keywords, str):
        qs = [keywords] if keywords.strip() else []
    else:
        qs = [str(q).strip() for q in keywords if str(q).strip()]
    if not qs:
        qs = ["business office finance"]

    last_err: BaseException | None = None
    for i, q in enumerate(qs):
        try:
            sid = _search_one(q, project_id=project_id, user_id=user_id)
            if sid is None:
                raise RuntimeError("No video results")
            if i > 0:
                print(f"  (Storyblocks: used fallback query {i + 1}/{len(qs)}: {q!r})")
            _download_to(sid, dest, project_id=project_id, user_id=user_id)
            return dest
        except (RuntimeError, requests.RequestException, ValueError, KeyError, TypeError) as e:
            last_err = e
            continue

    raise RuntimeError(
        f"Storyblocks: no downloadable video for queries {qs!r}. Last error: {last_err}"
    )
