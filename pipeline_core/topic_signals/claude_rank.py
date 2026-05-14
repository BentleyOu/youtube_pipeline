from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any

import anthropic

RANK_SYSTEM = """You are a senior editor for a **finance-focused YouTube Shorts** channel (~30s, educational, no personalized investment advice).

You receive a JSON array of **candidate topics**. Each item has:
- index: integer (0-based)
- source: "fred" (macro data), "rss" (feed headlines), "newsapi" (headline search), or "evergreen" (pre-banked educational angles for quiet news days)
- summary: short text for judging relevance

Your job: pick up to {max_picks} candidates for **today's** production run, optimizing for:

1. **Current interests** — what a broad, smart audience is likely paying attention to *right now* (infer from timing, headlines, and macro data releases; do not invent trends or fake statistics).

2. **Virality / Shorts fit** — scroll-stopping, timely angles with **broad curiosity** and clear "why watch in ~30s" (still **truthful**: no clickbait lies, no pump-and-dump, no "guaranteed returns").

3. **News + data** — favor stories mainstream financial news would plausibly cover; fresh **FRED** prints when they explain a live debate; **RSS** / **newsapi** when the headline signals high salience (Fed, policy, labor, inflation, markets, trade, geopolitical *economic* channels). Use **evergreen** only when it genuinely fits the run or live headlines are thin—tighten titles to feel timely without fabricating events.

4. **Diversity** — distinct angles; avoid three near-duplicates.

Return **JSON only** (no markdown). Schema:
{{
  "selection_summary": "string, REQUIRED: 2–6 short paragraphs for the producer. Explain (a) how you read 'what people care about today' from the candidate list, (b) why these picks balance **reach/virality** with accuracy for finance Shorts, (c) what you **deprioritized** and why. Plain English.",
  "picks": [
    {{
      "candidate_index": 0,
      "title": "string, punchy Shorts title, max 120 chars",
      "notes_lead": "string, 2-5 sentences: hook + what the viewer learns; merged with a style template later",
      "reason": "one line: why this pick wins on timeliness / shareability / curiosity"
    }}
  ]
}}

Rules:
- ``selection_summary`` must be non-empty.
- ``candidate_index`` must refer to the provided list only.
- At most {max_picks} picks (fewer if the pool is weak).
- No duplicate candidate_index values.
"""


def _parse_json_object(text: str) -> dict[str, Any]:
    text = (text or "").strip()
    if not text:
        raise RuntimeError("Claude returned empty ranking response")
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"\s*```\s*$", "", text)
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        text = m.group(0)
    return json.loads(text)


def _message_text(msg: Any) -> str:
    parts: list[str] = []
    for block in getattr(msg, "content", []) or []:
        if getattr(block, "type", None) == "text":
            parts.append(getattr(block, "text", "") or "")
    return "".join(parts).strip()


@dataclass
class ClaudeRankingResult:
    """Structured output from the daily topic-rank call."""

    picks: list[dict[str, Any]]
    selection_summary: str


def rank_candidates_with_claude(
    candidates: list[dict[str, Any]],
    *,
    max_picks: int,
    extra_instructions: str | None = None,
    model: str | None = None,
) -> ClaudeRankingResult:
    """
    Ask Claude to choose up to ``max_picks`` entries plus a batch-level ``selection_summary``.
    """
    if not candidates:
        return ClaudeRankingResult(picks=[], selection_summary="")
    if max_picks < 1:
        return ClaudeRankingResult(picks=[], selection_summary="")

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set (required for --claude-pick)")

    model = model or os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    n = min(max_picks, len(candidates))

    slim = []
    for c in candidates:
        slim.append(
            {
                "index": c["index"],
                "source": c["source"],
                "summary": c.get("summary") or c.get("title") or "",
            }
        )

    user_lines = [
        f"Pick at most {n} candidates for this run.",
        "Candidates JSON:",
        json.dumps(slim, indent=2),
        "",
        "Remember: optimize for **current audience interests** and **Shorts virality potential** while staying accurate and compliant for finance education.",
    ]
    if extra_instructions and str(extra_instructions).strip():
        user_lines.append("Additional operator priorities:")
        user_lines.append(str(extra_instructions).strip())
    user = "\n".join(user_lines)

    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model,
        max_tokens=4096,
        system=RANK_SYSTEM.format(max_picks=n),
        messages=[{"role": "user", "content": user}],
    )
    body = _message_text(msg)
    if not body:
        raise RuntimeError("Claude returned no text for ranking")

    data = _parse_json_object(body)
    raw_summary = data.get("selection_summary")
    selection_summary = str(raw_summary).strip() if raw_summary is not None else ""
    if not selection_summary:
        raise RuntimeError("Claude ranking JSON missing or empty selection_summary")

    picks = data.get("picks")
    if not isinstance(picks, list):
        raise RuntimeError("Claude ranking JSON missing picks array")

    out: list[dict[str, Any]] = []
    seen_idx: set[int] = set()
    for p in picks:
        if not isinstance(p, dict):
            continue
        try:
            idx = int(p.get("candidate_index"))
        except (TypeError, ValueError):
            continue
        if idx in seen_idx or idx < 0 or idx >= len(candidates):
            continue
        title = str(p.get("title") or "").strip()
        notes_lead = str(p.get("notes_lead") or "").strip()
        reason = str(p.get("reason") or "").strip()
        if not title or not notes_lead:
            continue
        seen_idx.add(idx)
        out.append(
            {
                "candidate_index": idx,
                "title": title[:500],
                "notes_lead": notes_lead[:4000],
                "reason": reason[:500],
            }
        )
        if len(out) >= n:
            break
    return ClaudeRankingResult(picks=out, selection_summary=selection_summary[:12000])
