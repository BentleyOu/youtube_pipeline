"""Turn the illustrated sample into a run folder that make_short.py can voice and render.

    python renderer/scripts/sample_run_dir.py
    python scripts/make_short.py --from-script output/runs/<printed folder>
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from make_illustrated_sample import ARC_BEATS

ROOT = Path(__file__).resolve().parents[2]

topic = {
    "title": "Amex Platinum vs Chase Sapphire Reserve: who pays for your perks?",
    "series": "Fine Print",
    "category": "finance",
    "style": "illustrated",
    "host": {"shirt": "teal"},
}
script = {
    "beats": [{"arc": arc, "narration": text, "scene": scene} for arc, text, scene in ARC_BEATS],
    "youtube_title": "Amex Platinum vs Sapphire Reserve: who pays for your perks?",
    "sources": ["https://www.nerdwallet.com/credit-cards/learn/chase-sapphire-reserve-vs-amex-platinum-comparison"],
}
script["full_script"] = " ".join(b["narration"] for b in script["beats"])

stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
run = ROOT / "output" / "runs" / f"{stamp}_amex-vs-sapphire-sample"
run.mkdir(parents=True, exist_ok=True)
(run / "topic.json").write_text(json.dumps(topic, indent=2))
(run / "script.json").write_text(json.dumps(script, indent=2))
print(run)
