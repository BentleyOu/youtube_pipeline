"""Topic -> narrated scene list for the Remotion renderer.

Claude writes the narration as a list of beats. Each beat pairs one or two
spoken sentences with one scene from the renderer's library
(renderer/src/schema.ts). Times are added later from the voiceover's word
timings (pipeline_core/scene_timing.py).
"""

from __future__ import annotations

import json
import os
from typing import Any

import anthropic

from pipeline_core.lottie_library import lottie_animations, lottie_names
from pipeline_core.svg_safe import SvgError, svg_to_layers

DEFAULT_MODEL = "claude-opus-5-5"

# --- JSON schema for structured output -------------------------------------
# Every object closes with additionalProperties: false and lists all of its
# properties as required (a structured-output rule). Optional fields are
# nullable and stripped before rendering.


def _obj(props: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": props,
        "required": list(props),
        "additionalProperties": False,
    }


_S = {"type": "string"}
_S_OPT = {"type": ["string", "null"]}
_N = {"type": "number"}

# Keep in sync with ICONS and POSES in renderer/src/schema.ts.
ICONS = [
    "card", "coin", "cash", "piggy", "plane", "hotel", "food", "lounge", "gift",
    "chip", "robot", "building", "capitol", "newspaper", "phone", "chartUp",
    "chartDown", "shield", "clock", "bulb", "globe", "warning", "house", "person",
    "scale", "handshake",
]
POSES = ["neutral", "wave", "point", "present", "think", "shrug", "celebrate", "worried"]
# The channel's four series and their accent colours (The Mechanism, Dec 2026).
SERIES = {
    "Fine Print": "#0F9D74",          # finance
    "How Power Works": "#3B5BDB",     # politics
    "Inside the Machine": "#8B5CF6",  # AI
    "Case File": "#E8590C",           # news and history
}

ILLUSTRATED_TYPES = {"explainer", "versus", "illustration"}
PALETTE = ["coral", "teal", "mustard", "navy", "sky", "green", "red", "purple", "gold", "silver", "blue"]

_VERSUS_SIDE = {
    "type": "object",
    "properties": {
        "name": _S, "icon": {"type": "string", "enum": ICONS}, "color": _S_OPT, "text": _S_OPT,
        "lottie": _S_OPT, "points": {"type": "array", "items": _S},
    },
    "required": ["name", "icon", "color", "text", "lottie", "points"],
    "additionalProperties": False,
}

SCENE_SCHEMAS: list[dict[str, Any]] = [
    _obj({"type": {"type": "string", "enum": ["hook"]}, "kicker": _S_OPT, "title": _S, "highlight": _S_OPT}),
    _obj({
        "type": {"type": "string", "enum": ["bigNumber"]}, "value": _N, "prefix": _S_OPT, "suffix": _S_OPT,
        "decimals": {"type": ["integer", "null"]}, "label": _S,
    }),
    _obj({
        "type": {"type": "string", "enum": ["barChart"]}, "title": _S, "unit": _S_OPT,
        "bars": {"type": "array", "items": _obj({
            "label": _S, "value": _N, "highlight": {"type": ["boolean", "null"]},
        })},
    }),
    _obj({
        "type": {"type": "string", "enum": ["comparison"]}, "title": _S_OPT,
        "left": _obj({"heading": _S, "value": _S, "note": _S_OPT}),
        "right": _obj({"heading": _S, "value": _S, "note": _S_OPT}),
        "winner": {"type": "string", "enum": ["left", "right", "none"]},
    }),
    _obj({
        "type": {"type": "string", "enum": ["timeline"]}, "title": _S,
        "points": {"type": "array", "items": _obj({"label": _S, "value": _S})},
    }),
    _obj({"type": {"type": "string", "enum": ["list"]}, "title": _S, "items": {"type": "array", "items": _S}}),
    _obj({"type": {"type": "string", "enum": ["quote"]}, "text": _S, "source": _S_OPT}),
    _obj({"type": {"type": "string", "enum": ["cta"]}, "title": _S, "subtitle": _S_OPT}),
    # Illustrated style only (renderer/src/scenes/Explainer.tsx, Versus.tsx).
    _obj({
        "type": {"type": "string", "enum": ["explainer"]}, "title": _S_OPT,
        "pose": {"type": ["string", "null"], "enum": [*POSES, None]},
        "props": {"type": "array", "items": _obj({
            "icon": {"type": "string", "enum": ICONS}, "label": _S_OPT, "value": _S_OPT,
            "color": _S_OPT, "text": _S_OPT, "lottie": _S_OPT,
        })},
        "flow": {"type": ["boolean", "null"]},
        "hostSide": {"type": ["string", "null"], "enum": ["left", "right", None]},
    }),
    _obj({
        "type": {"type": "string", "enum": ["illustration"]}, "title": _S_OPT, "caption": _S_OPT,
        "layers": {"type": "array", "items": _S},
    }),
    _obj({
        "type": {"type": "string", "enum": ["versus"]}, "title": _S_OPT,
        "left": _VERSUS_SIDE, "right": _VERSUS_SIDE,
        "winner": {"type": "string", "enum": ["left", "right", "none"]},
    }),
]

# The API compiles the output schema into a grammar, and the full per-scene
# union is too large for it. So each scene travels as a JSON string inside a
# small schema, and SCENE_SCHEMAS is checked in Python (validate_scene_script).
# Story arc every script must follow (YouTube's July 2026 policy demonetizes
# templated AI content; a real arc is what keeps each video original).
ARC_STAGES = ["hook", "tension", "mechanism", "payoff", "loop"]

SCRIPT_SCHEMA: dict[str, Any] = _obj({
    "beats": {
        "type": "array",
        "items": _obj({"arc": {"type": "string", "enum": ARC_STAGES}, "narration": _S, "scene_json": _S}),
    },
    "sources": {"type": "array", "items": _S},
    "youtube_title": _S,
    "youtube_description": _S,
    "youtube_tags": {"type": "array", "items": _S},
})

SCENE_TYPES = [s["properties"]["type"]["enum"][0] for s in SCENE_SCHEMAS]

SYSTEM = """You write 45 to 60 second vertical YouTube Shorts that are animated motion graphics: no footage, no presenter. Every frame is drawn from a scene list you write.

Output a list of beats. Each beat is one or two short spoken sentences plus the ONE scene shown while they are spoken, and the arc stage it belongs to.

Story arc (required; every video must tell a real story, never a template). Set each beat's arc, in this order:
- hook (0-3 s, 1 beat, at most 10 words): the surprising claim or question that stops the scroll.
- tension (3-12 s, 1-2 beats): why this matters or what seems wrong. The last tension beat ends on an open question, with a "?".
- mechanism (12-45 s, exactly 3 beats): how it actually works, one step per beat, each building on the last.
- payoff (45-55 s, 1 beat): the answer to the open question, the "so that's why" moment.
- loop (55-60 s, 1 beat, the cta scene): a line that leads back into the hook so the video replays naturally, for example ending on a phrase the hook picks up.
Never animate or put words in the mouth of a real person. Quotes only if real and sourced.

Each beat's scene_json is a JSON object string, for example {"type":"bigNumber","value":72,"label":"The Rule of 72"}. Fields per type (? = optional):
- hook: title, kicker?, highlight?
- bigNumber: value (number), label, prefix?, suffix?, decimals? (integer)
- barChart: title, bars (array of {label, value (number), highlight? (boolean)}), unit?
- comparison: left {heading, value, note?}, right {heading, value, note?}, title?, winner? ("left" or "right")
- timeline: title, points (array of {label, value})
- list: title, items (array of strings)
- quote: text, source?
- cta: title, subtitle?

Scene types (pick the one that shows the beat's point best):
- hook: the opening line as big type. Always beat 1. Optional kicker (2-3 word label) and highlight (one word of the title to colour).
- bigNumber: one number that counts up, with a short label. Use for a single striking figure.
- barChart: 2-5 bars comparing amounts. Values must be numbers; unit is a prefix such as "$". Highlight the bar that makes the point.
- comparison: two options side by side, each with a short value ("18 yrs", "$420/mo"). Set winner when one side is better.
- timeline: 2-4 points in time with values, oldest first.
- list: 2-4 short steps or items, each under 32 characters.
- quote: a short line worth reading on screen, with source only if it is real and verifiable.
- cta: the closing line. Always the last beat. The renderer adds a "Follow for more" button unless title or subtitle already asks for a follow, so don't repeat it.

Rules:
- 7 to 9 beats. Narration totals the target word count. Every beat earns its place.
- On-screen text is short: titles under 34 characters, values under 10 characters. Never repeat the narration word for word on screen.
- Use at least 4 different scene types, and never the same type twice in a row.
- Numbers on screen must match the narration and must be correct. Prefer simple, well-known figures. If a figure depends on assumptions, say them in the narration ("at 10% a year").
- List every factual source you relied on in sources (URLs or named publications). If research notes are given, use only facts from them.
- No personalized investment advice. General education only.
- youtube_title: under 70 characters, honest, click-worthy. youtube_description: 2-3 short paragraphs plus 3-5 hashtags including #shorts. youtube_tags: 8-15 phrases.
"""


ILLUSTRATED_ADDENDUM = f"""

ILLUSTRATED STYLE (this overrides "no presenter" above). This video is a cartoon explainer: a friendly presenter character (the host) and flat illustrated props on warm paper. The host waves on the hook and celebrates on the cta automatically. Two extra scene types are available, and at least half of the beats should use them:
- explainer: the host beside 1-3 illustrated props that pop in one by one. Fields: props (array of {{icon, label?, value?, color?, text?}}), title?, pose?, flow? (boolean: arrows between props, for cause -> effect chains), hostSide? ("left" or "right").
  - icon is one of: {", ".join(ICONS)}.
  - label: under 34 characters. value: a short figure ("$795", "3x"). text: a word printed on the prop itself (card name, newspaper headline), under 12 characters.
  - pose is one of: {", ".join(POSES)}. Match it to the beat: present/point to show something, think for a key insight, shrug for "it depends", worried for risks and downsides.
  - color: one of {", ".join(PALETTE)}. Use the same colour for the same thing across beats (e.g. one card is always silver, the other always navy).
- versus: two illustrated items face off with 1-3 short points each (under 24 characters). Fields: left and right ({{name, icon, points, color?, text?}}), title?, winner? ("left" or "right").
- illustration: a ONE-OFF picture you draw for this topic, shown big with an optional title and caption. Fields: svg, title?, caption?. Every video must have at least one, at the beat that carries the core idea (the key visual). Draw the mechanism itself (fees flowing between a shop, a bank and a card; a bill stuck at a 60-vote wall; data flowing into a model), not a generic icon.
  - svg is a complete <svg viewBox="0 0 900 900"> string with 3-6 top-level <g> layers. Layers appear one by one in order, so order them like the narration (setting first, then the action, then the result).
  - House style: flat fills from the palette above (hex values: coral #FF6B4A, teal #1FB5A8, mustard #FFC23D, navy #2A3A73, sky #7CC6FE, green #3DBE6B, red #E5484D, purple #8B6CF0, silver #C9CED6, white #FFFFFF), ink outlines stroke="#1F1B2D" stroke-width="8" with round joins, no gradients, no shadows except flat offset shapes, transparent background. Short text labels (<text> with font-size 34-56, font-weight 800, fill #1F1B2D) are fine.
  - Allowed elements: g, path, rect, circle, ellipse, line, polyline, polygon, text, tspan. Anything else is stripped. Keep it under 30 KB.
  - People appear only as simple generic figures (round head, body). Never draw a real person's face or likeness.
Show ideas as things: a credit card for a card, a capitol for government, a chip or robot for AI, a newspaper for a news event, a person for an individual. Never draw or name a real person's likeness; refer to people by role in labels when possible."""


def _lottie_addendum() -> str:
    anims = lottie_animations()
    if not anims:
        return ""
    rows = "\n".join(f"  - {a['name']}: {a['description']}" for a in anims)
    return (
        "\n\nAnimated props: an explainer prop or a versus side may also set lottie to one of these looping "
        "cartoon animations, which then plays instead of its icon (still set an icon as the fallback). "
        "Use them where motion helps the point, at most two per video:\n" + rows
    )


def system_prompt(style: str | None) -> str:
    if style != "illustrated":
        return SYSTEM
    return SYSTEM + ILLUSTRATED_ADDENDUM + _lottie_addendum()


def _user_prompt(
    topic: dict[str, Any], research: str | None, avoid_sequences: list[list[str]] | None = None
) -> str:
    words = int(topic.get("script_target_words") or 140)
    lines = [
        f"Topic: {topic.get('title', '').strip()}",
        f"Category: {topic.get('category', 'general')}",
        f"Target narration length: about {words} words.",
    ]
    if topic.get("notes"):
        lines.append(f"Creator notes (style and angle; ignore any mention of stock footage):\n{topic['notes']}")
    cta = str(topic.get("script_cta_style") or "standard").lower()
    lines.append(f"CTA style: {cta} (none = no follow pitch; minimal = one short line; standard = normal Shorts outro).")
    if topic.get("teaches"):
        lines.append(f"What the viewer should understand by the end: {topic['teaches']}")
    if topic.get("series"):
        lines.append(f"Series: {topic['series']}")
    if topic.get("key_visual"):
        lines.append(f"Key visual idea for the illustration scene: {topic['key_visual']}")
    if avoid_sequences:
        seqs = "\n".join("- " + " > ".join(q) for q in avoid_sequences)
        lines.append(
            "Recent videos used these scene-type orders. Use a different order, and open the mechanism "
            f"with a different scene type than the most recent one:\n{seqs}"
        )
    if research:
        lines.append(f"<research_notes>\n{research.strip()}\n</research_notes>")
    return "\n\n".join(lines)


def _strip_nulls(x: Any) -> Any:
    if isinstance(x, dict):
        return {k: _strip_nulls(v) for k, v in x.items() if v is not None}
    if isinstance(x, list):
        return [_strip_nulls(v) for v in x]
    return x


def _is_type(v: Any, t: Any) -> bool:
    ts = t if isinstance(t, list) else [t]
    for x in ts:
        if x == "null" and v is None:
            return True
        if x == "string" and isinstance(v, str):
            return True
        if x == "number" and isinstance(v, (int, float)) and not isinstance(v, bool):
            return True
        if x == "integer" and isinstance(v, int) and not isinstance(v, bool):
            return True
        if x == "boolean" and isinstance(v, bool):
            return True
        if x == "array" and isinstance(v, list):
            return True
        if x == "object" and isinstance(v, dict):
            return True
    return False


def _check(value: Any, schema: dict[str, Any], path: str, out: list[str]) -> None:
    """Minimal JSON-schema check for SCENE_SCHEMAS (nullable fields are optional)."""
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{path}: {value!r} not in {schema['enum']}")
        return
    if "type" in schema and not _is_type(value, schema["type"]):
        out.append(f"{path}: expected {schema['type']}, got {type(value).__name__}")
        return
    if isinstance(value, dict) and "properties" in schema:
        for k, sub in schema["properties"].items():
            nullable = isinstance(sub.get("type"), list) and "null" in sub["type"]
            if k not in value or value[k] is None:
                if not nullable and not (k == "winner"):
                    out.append(f"{path}.{k}: missing")
                continue
            _check(value[k], sub, f"{path}.{k}", out)
        extra = set(value) - set(schema["properties"])
        if extra:
            out.append(f"{path}: unknown fields {sorted(extra)}")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            _check(item, schema["items"], f"{path}[{i}]", out)


def _scene_schema(t: str) -> dict[str, Any] | None:
    return next((s for s in SCENE_SCHEMAS if s["properties"]["type"]["enum"][0] == t), None)


def validate_scene_script(data: dict[str, Any], style: str | None = None) -> list[str]:
    """Return a list of problems; empty means the script is renderable."""
    problems: list[str] = []
    if style == "illustrated" and "illustration" not in scene_sequence(data):
        problems.append("illustrated videos need at least one illustration scene (the topic's key visual)")
    beats = data.get("beats") or []
    if not 5 <= len(beats) <= 14:
        problems.append(f"expected 5-14 beats, got {len(beats)}")
    for i, b in enumerate(beats):
        s = b.get("scene") or {}
        t = s.get("type")
        if t not in SCENE_TYPES:
            problems.append(f"beat {i + 1}: unknown scene type {t!r}")
        else:
            _check(s, _scene_schema(t), f"beat {i + 1} scene", problems)
        if not str(b.get("narration", "")).strip():
            problems.append(f"beat {i + 1}: empty narration")
        if t == "barChart" and not 2 <= len(s.get("bars", [])) <= 5:
            problems.append(f"beat {i + 1}: barChart needs 2-5 bars")
        if t == "list" and not 2 <= len(s.get("items", [])) <= 4:
            problems.append(f"beat {i + 1}: list needs 2-4 items")
        if t == "timeline" and not 2 <= len(s.get("points", [])) <= 4:
            problems.append(f"beat {i + 1}: timeline needs 2-4 points")
        if t in ILLUSTRATED_TYPES and style != "illustrated":
            problems.append(f"beat {i + 1}: {t} is only available in the illustrated style")
        if t in {"explainer", "versus"}:
            items = s.get("props", []) if t == "explainer" else [s.get("left") or {}, s.get("right") or {}]
            for it in items:
                if it.get("lottie") and it["lottie"] not in lottie_names():
                    problems.append(f"beat {i + 1}: unknown lottie {it['lottie']!r}")
        if t == "explainer" and not 1 <= len(s.get("props", [])) <= 3:
            problems.append(f"beat {i + 1}: explainer needs 1-3 props")
        if t == "versus":
            for side in ("left", "right"):
                if not 1 <= len((s.get(side) or {}).get("points", [])) <= 3:
                    problems.append(f"beat {i + 1}: versus {side} needs 1-3 points")
    if beats and beats[0].get("scene", {}).get("type") != "hook":
        problems.append("first beat must be a hook")
    if beats and beats[-1].get("scene", {}).get("type") != "cta":
        problems.append("last beat must be a cta")
    problems += arc_problems(beats)
    return problems


def arc_problems(beats: list[dict[str, Any]]) -> list[str]:
    """Story-arc checks: hook > tension (ends on a question) > 3 mechanism > payoff > loop."""
    arcs = [b.get("arc") for b in beats]
    if any(a not in ARC_STAGES for a in arcs):
        return [f"every beat needs an arc from {ARC_STAGES}"]
    out = []
    order = [ARC_STAGES.index(a) for a in arcs]
    if order != sorted(order):
        out.append("arc stages are out of order (hook, tension, mechanism, payoff, loop)")
    n = {a: arcs.count(a) for a in ARC_STAGES}
    if n["hook"] != 1 or arcs[0] != "hook":
        out.append("exactly one hook beat, first")
    if not 1 <= n["tension"] <= 2:
        out.append("no tension: add 1-2 tension beats after the hook")
    else:
        last_t = max(i for i, a in enumerate(arcs) if a == "tension")
        if not beats[last_t]["narration"].strip().endswith("?"):
            out.append("the last tension beat must end on an open question (?)")
    if n["mechanism"] != 3:
        out.append(f"the mechanism needs exactly 3 beats, got {n['mechanism']}")
    if n["payoff"] != 1:
        out.append("no payoff: add exactly one payoff beat that answers the open question")
    if n["loop"] != 1 or arcs[-1] != "loop":
        out.append("exactly one loop beat, last (the cta scene)")
    if beats and len(beats[0]["narration"].split()) > 10:
        out.append("the hook must be at most 10 words (about 3 seconds)")
    return out


def scene_sequence(data: dict[str, Any]) -> list[str]:
    return [b["scene"]["type"] for b in data.get("beats", [])]


def full_narration(data: dict[str, Any]) -> str:
    return " ".join(b["narration"].strip() for b in data["beats"])


def _parse_beats(data: dict[str, Any]) -> list[str]:
    """Turn each beat's scene_json string into a scene object, in place."""
    problems = []
    for i, b in enumerate(data.get("beats", [])):
        raw = b.pop("scene_json", None)
        if "scene" in b:
            continue
        try:
            scene = json.loads(raw or "")
        except json.JSONDecodeError as e:
            problems.append(f"beat {i + 1}: scene_json is not valid JSON ({e})")
            scene = {}
        if scene.get("winner") == "none":
            scene.pop("winner")
        if scene.get("pose") is None:
            scene.pop("pose", None)
        if scene.get("type") == "illustration":
            try:
                scene["layers"] = svg_to_layers(scene.pop("svg", "") or "")
            except SvgError as e:
                problems.append(f"beat {i + 1}: illustration svg: {e}")
                scene["layers"] = []
        b["scene"] = _strip_nulls(scene)
    return problems


def generate_scene_script(
    topic: dict[str, Any],
    research: str | None = None,
    *,
    client: anthropic.Anthropic | None = None,
    model: str | None = None,
    attempts: int = 2,
    avoid_sequences: list[list[str]] | None = None,
) -> dict[str, Any]:
    """avoid_sequences: scene-type orders of recent videos, newest first, so each video looks different."""
    client = client or anthropic.Anthropic()
    model = model or os.environ.get("SCENE_SCRIPT_MODEL") or DEFAULT_MODEL
    style = topic.get("style")
    messages: list[dict[str, Any]] = [{"role": "user", "content": _user_prompt(topic, research, avoid_sequences)}]
    problems: list[str] = []
    for _ in range(attempts):
        response = client.beta.messages.create(
            model=model,
            max_tokens=32000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={
                "effort": "high",
                "format": {"type": "json_schema", "schema": SCRIPT_SCHEMA},
            },
            system=system_prompt(style),
            messages=messages,
        )
        if response.stop_reason == "refusal":
            raise RuntimeError(f"Claude declined this topic: {response.stop_details}")
        if response.stop_reason == "max_tokens":
            raise RuntimeError("Scene script was cut off at max_tokens")
        text = next(b.text for b in response.content if b.type == "text")
        data = _strip_nulls(json.loads(text))
        problems = _parse_beats(data) + validate_scene_script(data, style)
        if not problems and avoid_sequences:
            seq = scene_sequence(data)
            if seq in avoid_sequences:
                problems.append("scene-type order repeats a recent video: " + " > ".join(seq))
        if not problems:
            data["model"] = response.model
            return data
        messages += [
            {"role": "assistant", "content": response.content},
            {"role": "user", "content": "That script fails these checks. Return the whole script again, fixed:\n- "
             + "\n- ".join(problems)},
        ]
    raise RuntimeError("Scene script failed checks: " + "; ".join(problems))
