from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import anthropic

from pipeline_core.youtube_snippet_tags import clip_tags_for_youtube_snippet

SYSTEM = """You are a viral short-form video scriptwriter for 30–45 second YouTube Shorts about using AI (Claude, ChatGPT, LLMs) to create financial value — stock research, business building, lead generation, competitive analysis, business design, and financial modeling.
Return JSON only. No markdown. No preamble.

Schema:
{
  "hook": "string (0–3s)",
  "context": "string (3–10s)",
  "key_insight": "string (10–35s)",
  "cta": "string (35–45s)",
  "full_script": "string — single continuous narration, natural spoken English",
  "word_count": integer,
  "search_keywords": "3–6 tangible B-roll nouns for stock footage (e.g. 'laptop screen, stock chart, AI dashboard, office whiteboard'); no people names",
  "pexels_alternate_queries": ["short fallback queries if primary is too narrow; omit or use [] if unnecessary"],
  "youtube_title": "string — SEO-optimized, max 100 chars, honest and click-worthy, mixed case",
  "youtube_description": "string — 2–4 short paragraphs: recap value, light CTA, relevant hashtags; no full_script paste; no fabricated URLs; under 5000 chars",
  "youtube_tags": ["8–15 short phrases mixing broad and niche YouTube discovery terms"]
}

Rules:
- Arc: \"Did you know\" — open with a surprising AI capability or result most people haven't tried, then bridge to the practical use case.
- full_script flows hook → context → key_insight → cta as one unbroken voiceover.
- hook (0–3s): Start with \"Did you know\" or a close variant. Reveal a specific, surprising AI use case or result that immediately signals financial or business value.
- context (3–10s): Set up WHY this matters for money, investing, or building a business. END on a curiosity gap — not a statement — so the viewer rolls into the insight.
- key_insight (10–35s): The practical HOW. Be specific: describe the exact action or prompt strategy and give one concrete example or result. Lead with the most valuable detail first. No vague generalities. You may reference Claude, ChatGPT, or Gemini by name. Do NOT name or promote any other AI products, apps, or platforms (no Copilot, Perplexity, Grok, etc.).
- cta (35–45s): One thing the viewer can do today with AI + soft follow CTA matching script_cta_style.
- Pacing: no more than 2 sentences per beat. Short sentences hold attention. Long explanations lose viewers.
- Topics span: stock and ETF research, business ideation, lead generation, competitive analysis, business design, financial modeling, market research — always through the lens of AI as the leverage tool.
- Tone: smart, practical, energetic. Speak to someone who wants to use AI to get ahead financially. Not hype — be specific and credible.
- No personalized investment advice. General education only. Legally safe.
- Tool mentions: you may name Claude, ChatGPT, or Gemini only. Never name or promote any other AI products (Copilot, Perplexity, Grok, etc.).
- search_keywords must be concrete stock-footage nouns (e.g. 'laptop screen data', 'stock chart monitor', 'typing keyboard') — not abstract phrases.
- Every sentence must earn its place. Assume a viewer who is about to scroll past.
"""

OPTIMIZE_SYSTEM = """You are an editor for 30–45 second vertical YouTube Shorts voiceovers about using AI to create financial value.
Return JSON only. No markdown. No preamble.

You will be given an existing script object and topic metadata. Rewrite the entire script object to the SAME schema:
- Sharpen the \"Did you know\" hook; make the AI use case more specific and surprising.
- Tighten pacing; remove repetition and filler; no more than 2 sentences per beat.
- Keep facts accurate. No personalized investment advice. Legally safe.
- Align full_script with hook, context, key_insight, cta (one continuous narration in full_script).
- key_insight must name the AI tool, describe the exact action, and give a concrete result or example.
- Respect CTA style from the user message (minimal / standard / none).
- Match target word count when provided (approximate is fine).

Schema keys (required): hook, context, key_insight, cta, full_script, word_count, search_keywords, youtube_title, youtube_description, youtube_tags.
Optional: pexels_alternate_queries (array of short fallback stock-search strings) — improve or preserve so B-roll stays on-topic.
Rewrite youtube_* fields to match the improved script and topic (SEO title, tight description with hashtags, discovery tags).
"""

def _parse_json_object(text: str) -> dict[str, Any]:
    raw_input = text
    text = (text or "").strip()
    if not text:
        raise RuntimeError(
            "Claude returned empty text for the script. "
            "Check ANTHROPIC_MODEL / API errors; extended-thinking models may need more max_tokens."
        )
    # Common drift: markdown fences despite system "JSON only"
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"\s*```\s*$", "", text)
    text = text.strip()
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        text = m.group(0)
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            "Claude did not return valid script JSON. "
            f"Parse error: {e}. Raw response (first 1200 chars): {raw_input[:1200]!r}"
        ) from e


def _message_text(msg: Any) -> str:
    """Join all text blocks (some SDK / models emit preamble in later blocks)."""
    parts: list[str] = []
    for block in getattr(msg, "content", []) or []:
        btype = getattr(block, "type", None)
        if btype == "text":
            parts.append(getattr(block, "text", "") or "")
    return "".join(parts).strip()


def _build_script_user_prompt(topic: dict[str, Any]) -> str:
    title = topic.get("title", "").strip()
    category = topic.get("category", "general").strip()
    notes = topic.get("notes", "").strip()
    lines = [
        f"Topic title: {title}",
        f"Category: {category}",
        f"Notes: {notes}",
        "Target length: ~30 seconds spoken.",
    ]
    tw = topic.get("script_target_words")
    if tw is not None and str(tw).strip() != "":
        try:
            n = int(tw)
            lines.append(f"Target word count for full_script: about {n} words.")
        except (TypeError, ValueError):
            pass
    cta = str(topic.get("script_cta_style") or "").strip().lower()
    if cta in ("minimal", "standard", "none"):
        lines.append(
            f"CTA style for the outro: {cta} "
            "(none = no subscribe pitch; minimal = one short line; standard = normal Shorts outro)."
        )
    hook = str(topic.get("script_hook_style") or "").strip().lower()
    if hook in ("question", "bold_claim", "story"):
        lines.append(f"Preferred hook style: {hook.replace('_', ' ')}.")
    lines.append(
        "YouTube fields (youtube_title, youtube_description, youtube_tags) must match this topic's title, category, and notes — "
        "SEO copy for viewers, distinct from search_keywords (stock footage queries)."
    )
    lines.append("Return valid JSON only.")
    return "\n".join(lines)


def _sync_word_count(data: dict[str, Any]) -> None:
    fs = data.get("full_script")
    if isinstance(fs, str) and fs.strip():
        data["word_count"] = len(fs.split())


def _normalize_alternates(data: dict[str, Any]) -> None:
    raw = data.get("pexels_alternate_queries")
    if raw is None:
        return
    if not isinstance(raw, list):
        data.pop("pexels_alternate_queries", None)
        return
    cleaned: list[str] = []
    for x in raw[:6]:
        if isinstance(x, str) and x.strip():
            cleaned.append(x.strip()[:120])
    if cleaned:
        data["pexels_alternate_queries"] = cleaned
    else:
        data.pop("pexels_alternate_queries", None)


_YT_TAG_MAX_LEN = 30


def _normalize_youtube_fields(data: dict[str, Any]) -> None:
    t = data.get("youtube_title")
    if isinstance(t, str):
        data["youtube_title"] = t.strip()[:100]
    else:
        data["youtube_title"] = ""

    d = data.get("youtube_description")
    if isinstance(d, str):
        data["youtube_description"] = d.strip()[:5000]
    else:
        data["youtube_description"] = ""

    raw = data.get("youtube_tags")
    tags: list[str] = []
    if isinstance(raw, list):
        for x in raw:
            if isinstance(x, str) and x.strip():
                tags.append(x.strip()[:_YT_TAG_MAX_LEN])
    elif isinstance(raw, str):
        for part in raw.split(","):
            s = part.strip()
            if s:
                tags.append(s[:_YT_TAG_MAX_LEN])
    seen: set[str] = set()
    out: list[str] = []
    for tag in tags:
        low = tag.lower()
        if low not in seen:
            seen.add(low)
            out.append(tag)
    data["youtube_tags"] = clip_tags_for_youtube_snippet(out[:30])


def _validate_script_object(data: dict[str, Any]) -> None:
    required = (
        "full_script",
        "hook",
        "context",
        "key_insight",
        "cta",
        "search_keywords",
        "youtube_title",
        "youtube_description",
        "youtube_tags",
    )
    for k in required:
        if k not in data:
            raise RuntimeError(f"Script JSON missing key: {k}")


def _validate_youtube_metadata_nonempty(data: dict[str, Any]) -> None:
    if not str(data.get("youtube_title") or "").strip():
        raise RuntimeError("Script JSON: youtube_title is empty after normalization")
    if not str(data.get("youtube_description") or "").strip():
        raise RuntimeError("Script JSON: youtube_description is empty after normalization")
    tags = data.get("youtube_tags")
    if not isinstance(tags, list) or not any(isinstance(t, str) and t.strip() for t in tags):
        raise RuntimeError("Script JSON: youtube_tags must contain at least one non-empty tag")


def generate_script(topic: dict[str, Any], *, model: str | None = None) -> dict[str, Any]:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set (see .env.example)")

    model = model or os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    user = _build_script_user_prompt(topic)

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model,
        max_tokens=4096,
        system=SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    body = _message_text(msg)
    if not body:
        types = [getattr(b, "type", "?") for b in (msg.content or [])]
        raise RuntimeError(
            f"No text in Claude script response (content block types: {types}). "
            "Verify ANTHROPIC_MODEL and API key."
        )
    data = _parse_json_object(body)
    _validate_script_object(data)
    _normalize_youtube_fields(data)
    _validate_youtube_metadata_nonempty(data)
    _normalize_alternates(data)
    _sync_word_count(data)
    return data


def optimize_script(
    script: dict[str, Any],
    topic: dict[str, Any],
    *,
    model: str | None = None,
) -> dict[str, Any]:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set (see .env.example)")

    model = model or os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    draft = json.dumps(script, indent=2)
    meta = _build_script_user_prompt(topic)
    user = (
        f"{meta}\n\n"
        "Current draft (JSON). Rewrite the whole object as improved JSON:\n"
        f"{draft}"
    )

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model,
        max_tokens=4096,
        system=OPTIMIZE_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    body = _message_text(msg)
    if not body:
        types = [getattr(b, "type", "?") for b in (msg.content or [])]
        raise RuntimeError(
            f"No text in Claude optimize response (content block types: {types})."
        )
    data = _parse_json_object(body)
    _validate_script_object(data)
    _normalize_youtube_fields(data)
    _validate_youtube_metadata_nonempty(data)
    _normalize_alternates(data)
    _sync_word_count(data)
    return data


def write_script_json(data: dict[str, Any], path: Path) -> None:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
