"""Build sample/rule-of-72.json with estimated word timings (no audio).

Real runs get word timings from ElevenLabs; this only exists so the renderer
can be previewed without an API key.
"""
import json
import re
from pathlib import Path

BEATS = [
    ("When does your money double? There's a trick you can do in your head.",
     {"type": "hook", "kicker": "Money math", "title": "When does your money double?", "highlight": "double"}),
    ("It's called the Rule of 72.",
     {"type": "bigNumber", "value": 72, "label": "The Rule of 72"}),
    ("Take 72. Divide it by your yearly return. The answer is how many years it takes to double.",
     {"type": "list", "title": "How it works", "items": ["Take 72", "Divide by your yearly return", "That's years to double"]}),
    ("A savings account at 4 percent doubles in 18 years. An index fund averaging 10 percent doubles in about 7.",
     {"type": "comparison", "title": "Same math, different speed",
      "left": {"heading": "Savings at 4%", "value": "18 yrs"},
      "right": {"heading": "Index fund at 10%", "value": "7.2 yrs"}, "winner": "right"}),
    ("So ten thousand dollars becomes twenty, then forty, then eighty, in about 22 years.",
     {"type": "barChart", "title": "$10,000 at 10% a year", "unit": "$",
      "bars": [{"label": "Today", "value": 10000}, {"label": "Year 7", "value": 20000},
               {"label": "Year 14", "value": 40000}, {"label": "Year 22", "value": 80000, "highlight": True}]}),
    ("It works against you too. Credit card debt at 24 percent doubles in just 3 years.",
     {"type": "timeline", "title": "$5,000 of card debt at 24%",
      "points": [{"label": "Today", "value": "$5,000"}, {"label": "Year 3", "value": "$10,000"},
                 {"label": "Year 6", "value": "$20,000"}]}),
    ("Save this, and follow for one money trick a day.",
     {"type": "cta", "title": "Save this for later", "subtitle": "One money trick a day"}),
]


def build(beats, title: str, accent: str, name: str, **extra) -> None:
    t, words, scenes = 0.3, [], []
    for text, scene in beats:
        start = t
        for tok in text.split():
            dur = 0.14 + 0.045 * len(re.sub(r"\W", "", tok))
            words.append({"text": tok, "start": round(t, 3), "end": round(t + dur, 3)})
            t += dur + 0.05
            if re.search(r"[.!?]$", tok):
                t += 0.25
        scenes.append({**scene, "start": round(max(0, start - 0.1), 3), "end": round(t - 0.05, 3)})
    out = {"title": title, "accent": accent, **extra, "words": words, "scenes": scenes}
    path = Path(__file__).resolve().parent.parent / "sample" / f"{name}.json"
    path.write_text(json.dumps(out, indent=1))
    print(f"{path}: {len(words)} words, {t:.1f}s")


def main() -> None:
    build(BEATS, "The Rule of 72", "#3DDC97", "rule-of-72")


if __name__ == "__main__":
    main()
