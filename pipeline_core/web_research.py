"""Topic -> research notes with sources, using Claude's built-in web search.

The notes are passed to scene_script.generate_scene_script, which is told to
use only facts from them. Saved per run as research.md so every figure in a
video can be traced to a source.
"""

from __future__ import annotations

import os
from typing import Any

import anthropic

DEFAULT_MODEL = "claude-opus-5-5"

SYSTEM = """You research one topic for a 60 second educational YouTube Short (evergreen finance, politics and AI explainers).

Search the web and write research notes in Markdown:
- ## Core facts: 6-12 bullets. Each is one checkable fact or figure, with its source URL in brackets at the end. Prefer primary sources (government agencies, central banks, regulators, company filings, peer-reviewed papers) and well-known publications. Give the date of every figure.
- ## Common misconceptions: 1-3 bullets, with sources.
- ## Open question: one question a curious viewer would ask, which the facts answer.
- ## Caveats: anything that varies by country, year or assumption.

Rules: only include facts you found in a source during this research. If sources disagree, say so and give both. Never invent a figure or a quote. No personal investment advice. Keep it under 500 words."""


def research_topic(
    topic: dict[str, Any],
    *,
    client: anthropic.Anthropic | None = None,
    model: str | None = None,
    max_searches: int = 6,
) -> str:
    """Return Markdown research notes for *topic* (title, optional teaches/notes)."""
    client = client or anthropic.Anthropic()
    model = model or os.environ.get("RESEARCH_MODEL") or os.environ.get("SCENE_SCRIPT_MODEL") or DEFAULT_MODEL
    lines = [f"Topic: {topic.get('title', '').strip()}"]
    if topic.get("teaches"):
        lines.append(f"The video should teach: {topic['teaches']}")
    if topic.get("notes"):
        lines.append(f"Creator notes: {topic['notes']}")
    messages: list[dict[str, Any]] = [{"role": "user", "content": "\n".join(lines)}]
    tools = [{"type": "web_search_20260318", "name": "web_search", "max_uses": max_searches}]

    for _ in range(4):  # a long search turn can pause; send it back to continue
        response = client.messages.create(
            model=model,
            max_tokens=8000,
            thinking={"type": "adaptive"},
            system=SYSTEM,
            tools=tools,
            messages=messages,
        )
        if response.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": response.content})
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined to research this topic")
    # Keep only the text after the last search, which is the finished notes.
    blocks = list(response.content)
    last_tool = max((i for i, b in enumerate(blocks) if b.type != "text"), default=-1)
    text = "".join(b.text for b in blocks[last_tool + 1:] if b.type == "text").strip()
    if not text:
        raise RuntimeError(f"Research returned no notes (stop_reason={response.stop_reason})")
    return text
