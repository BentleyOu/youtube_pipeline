"""Merge topic JSON with optional genre preset (FR-16); resolve ElevenLabs voice (FR-19)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def merge_topic_with_preset(topic: dict[str, Any], root: Path) -> dict[str, Any]:
    """
    If ``topic`` contains ``"preset": "<name>"``, load ``topics/presets/<name>.json`` and
    shallow-merge with ``topic`` winning on key clashes.

    If the preset defines ``notes_addon``, it is appended to ``notes`` and removed from the merged dict.
    """
    preset_name = str(topic.get("preset") or "").strip()
    if not preset_name:
        return dict(topic)

    path = root / "topics" / "presets" / f"{preset_name}.json"
    if not path.is_file():
        raise FileNotFoundError(
            f"Preset not found: {path} (preset={preset_name!r}). "
            f"Add {path.name} under topics/presets/."
        )

    base = json.loads(path.read_text(encoding="utf-8"))
    merged: dict[str, Any] = {**base, **topic}
    addon = merged.pop("notes_addon", None)
    if addon:
        n = (merged.get("notes") or "").strip()
        a = str(addon).strip()
        merged["notes"] = f"{n}\n{a}".strip() if n else a
    return merged


def resolve_elevenlabs_voice_id(topic_merged: dict[str, Any]) -> str:
    """
    Resolution order (channel-agnostic; no category/preset env suffixes):

    1. ``elevenlabs_voice_id`` on the merged topic (topic file wins over preset file on merge).
    2. ``ELEVENLABS_VOICE_ID`` in the environment.
    """
    direct = str(topic_merged.get("elevenlabs_voice_id") or "").strip()
    if direct:
        return direct

    fallback = (os.environ.get("ELEVENLABS_VOICE_ID") or "").strip()
    if not fallback:
        raise RuntimeError(
            "No voice ID: set elevenlabs_voice_id on the topic (or preset), or ELEVENLABS_VOICE_ID in .env"
        )
    return fallback


def _resolve_token_path_string(path_str: str, root: Path, scripts_dir: Path) -> Path:
    """Resolve a token path from env or config; relative paths search ``scripts_dir`` then ``root``."""
    raw = path_str.strip()
    if not raw:
        raise ValueError("empty token path")
    p = Path(raw)
    if p.is_absolute():
        out = p.resolve()
        if not out.is_file():
            raise FileNotFoundError(f"YouTube OAuth token not found: {out}")
        return out
    for base in (scripts_dir, root):
        cand = (base / p).resolve()
        if cand.is_file():
            return cand
    raise FileNotFoundError(
        f"YouTube OAuth token not found: {raw!r} (tried under {scripts_dir} and {root})"
    )


def resolve_youtube_token_path(topic_merged: dict[str, Any], root: Path, scripts_dir: Path) -> Path:
    """
    Which OAuth token to use for uploads (one file per Google account / channel setup).

    Order:

    1. ``youtube_token_file`` on the merged topic (relative to ``scripts/`` or project root, or absolute).
    2. ``YOUTUBE_TOKEN_<PRESET>`` (e.g. ``YOUTUBE_TOKEN_DEFAULT`` if preset is ``default``) — path string.
    3. ``YOUTUBE_TOKEN_<CATEGORY>`` (category slug, uppercased alnum).
    4. ``YOUTUBE_TOKEN`` env.
    5. ``scripts/token.json`` (legacy default).

    **Single channel (default):** use ``scripts/token.json`` from ``youtube_oauth_setup.py``.
    **Multiple channels (optional):** separate ``--token-out`` files and set ``youtube_token_file`` or env above.
    """
    direct = str(topic_merged.get("youtube_token_file") or "").strip()
    if direct:
        return _resolve_token_path_string(direct, root, scripts_dir)

    def env_path(suffix: str) -> str:
        return (os.environ.get(f"YOUTUBE_TOKEN_{suffix}") or "").strip()

    preset = str(topic_merged.get("preset") or "").strip()
    if preset:
        ev = env_path(preset.upper())
        if ev:
            return _resolve_token_path_string(ev, root, scripts_dir)

    category = str(topic_merged.get("category") or "").strip()
    if category:
        slug = "".join(c if c.isalnum() else "_" for c in category.upper()).strip("_")
        if slug:
            ev = env_path(slug)
            if ev:
                return _resolve_token_path_string(ev, root, scripts_dir)

    generic = (os.environ.get("YOUTUBE_TOKEN") or "").strip()
    if generic:
        return _resolve_token_path_string(generic, root, scripts_dir)

    return (scripts_dir / "token.json").resolve()
