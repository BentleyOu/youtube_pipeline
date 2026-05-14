"""Claude: generate multiple evergreen topic JSON shapes (titles + notes) in one call."""

from __future__ import annotations

import json
import os
import re
from typing import Any

import anthropic

IDEA_BATCH_SYSTEM = """You are planning 30–45 second YouTube Shorts about using AI (Claude, ChatGPT, Gemini) to create financial value — stock research, business building, lead generation, competitive analysis, business design, and financial modeling.
Return JSON only. No markdown. No preamble.

Schema:
{
  "topics": [
    {
      "title": "string — punchy Short title starting with 'Did You Know' or a close variant; honest, not clickbait",
      "notes": "string — 3–6 sentences: angle for the scriptwriter using the 'Did you know' arc; name the specific AI use case; describe the practical workflow or result; educational tone; no personalized investment advice; no fabricated statistics"
    }
  ]
}

Rules:
- Titles must use the "Did You Know" arc — open with a surprising AI capability or result most people haven't tried.
- Each notes block must: (1) name the AI tool (Claude, ChatGPT, or Gemini only — no other tools), (2) describe the specific action or prompt strategy, (3) give a concrete example or result.
- Topics span: stock and ETF research, business ideation, lead generation, competitive analysis, business design, financial modeling, market research — always through the lens of AI as the leverage tool.
- Vary the use case each idea — do not repeat the same AI workflow across entries.
- Titles must stand alone without relying on today's headlines.
- No personalized investment advice. General education only. Legally safe.
"""


def _message_text(msg: Any) -> str:
    parts: list[str] = []
    for block in getattr(msg, "content", []) or []:
        if getattr(block, "type", None) == "text":
            parts.append(getattr(block, "text", "") or "")
    return "".join(parts).strip()


def _parse_json_topics_array(text: str) -> list[dict[str, Any]]:
    text = (text or "").strip()
    if not text:
        raise RuntimeError("Claude returned empty text for topic ideas.")
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"\s*```\s*$", "", text)
    text = text.strip()
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        text = m.group(0)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Claude did not return valid JSON for topic ideas: {e}") from e
    if not isinstance(data, dict):
        raise RuntimeError("Expected a JSON object with key 'topics'.")
    arr = data.get("topics")
    if not isinstance(arr, list):
        raise RuntimeError("JSON must contain a 'topics' array.")
    out: list[dict[str, Any]] = []
    for item in arr:
        if isinstance(item, dict) and str(item.get("title") or "").strip():
            out.append(item)
    return out


def generate_topic_idea_specs(
    *,
    count: int,
    extra_instructions: str = "",
    avoid_examples: list[str] | None = None,
    model: str | None = None,
) -> list[dict[str, Any]]:
    """
    Ask Claude for ``count`` topic specs (title + notes). Returns list of dicts.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set (see .env.example)")

    model = model or os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    n = max(1, min(int(count), 30))
    user_lines = [
        f"Generate exactly {n} distinct entries in the topics array.",
        "Each object must include both title and notes (non-empty strings).",
    ]
    if extra_instructions.strip():
        user_lines.append("Additional constraints from the operator:")
        user_lines.append(extra_instructions.strip())
    avoid = [str(x).strip() for x in (avoid_examples or []) if str(x).strip()]
    if avoid:
        user_lines.append(
            "Avoid generating ideas that are conceptually similar to these recent topics:"
        )
        for row in avoid[:30]:
            user_lines.append(f"- {row}")
        user_lines.append(
            "If an idea feels close, pick a different mechanism, audience pain-point, and payoff."
        )
    user = "\n".join(user_lines)

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model,
        max_tokens=8192,
        system=IDEA_BATCH_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    body = _message_text(msg)
    if not body:
        raise RuntimeError("No text in Claude topic-ideas response.")
    specs = _parse_json_topics_array(body)
    if len(specs) < n:
        raise RuntimeError(
            f"Claude returned {len(specs)} topics; need at least {n}. "
            "Retry or lower --count."
        )
    return specs[:n]
