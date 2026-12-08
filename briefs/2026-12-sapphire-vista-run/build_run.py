"""Build the Sapphire Vista run folder (topic.json + script.json) for make_short.py --from-script."""
import json, sys
from pathlib import Path
ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
sys.path.insert(0, str(ROOT))
from pipeline_core.svg_safe import svg_to_layers
from pipeline_core.scene_script import arc_problems, scene_sequence

INK = 'stroke="#1F1B2D" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"'
T = 'text-anchor="middle" font-weight="900"'
def card(x, y, fill, name, price, txt="#FFFFFF"):
    return (f'<rect x="{x}" y="{y}" width="200" height="128" rx="16" fill="{fill}" {INK}/>'
            f'<rect x="{x+22}" y="{y+30}" width="40" height="30" rx="6" fill="#FFC23D" stroke="#1F1B2D" stroke-width="5"/>'
            f'<text x="{x+100}" y="{y+100}" {T} font-size="34" fill="{txt}">{name}</text>'
            f'<text x="{x+100}" y="{y-24}" {T} font-size="46" fill="#1F1B2D">{price}</text>')
KEY_VISUAL = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 900">
<g>
  <rect x="60" y="640" width="260" height="140" fill="#C9CED6" {INK}/>
  <rect x="320" y="500" width="260" height="280" fill="#FFFFFF" fill-opacity="0.5" {INK} stroke-dasharray="18 14"/>
  <rect x="580" y="360" width="260" height="420" fill="#C9CED6" {INK}/>
</g>
<g>{card(90, 500, "#2F6FE4", "Preferred", "$95")}</g>
<g>{card(610, 220, "#2A3A73", "Reserve", "$795")}</g>
<g>
  <path d="M 345 500 Q 350 330 450 320 Q 550 330 555 500 Z" fill="#FFFFFF" {INK}/>
  <text x="450" y="450" {T} font-size="110" fill="#1F1B2D">?</text>
  <text x="450" y="600" {T} font-size="40" fill="#1F1B2D">Vista?</text>
  <text x="450" y="650" {T} font-size="40" fill="#1F1B2D">$???</text>
</g>
<g transform="rotate(-12 450 160)">
  <rect x="290" y="110" width="320" height="100" rx="12" fill="#FFFFFF" stroke="#E5484D" stroke-width="10"/>
  <text x="450" y="185" {T} font-size="66" fill="#E5484D">RUMOR</text>
</g>
</svg>"""

PREF, RES = "blue", "navy"
beats = [
 ("hook", "Did you know Chase may add a third Sapphire card?",
  {"type": "hook", "kicker": "Did you know", "title": "A third Sapphire card?", "highlight": "third"}),
 ("tension", "Right now there are two. One costs ninety-five dollars a year. The other costs seven ninety-five. So which one is actually for you?",
  {"type": "barChart", "title": "The Sapphire gap", "unit": "$", "bars": [
     {"label": "Preferred", "value": 95}, {"label": "Reserve", "value": 795, "highlight": True}]}),
 ("mechanism", "The Preferred is the starter. Three points per dollar on dining and gas, five on trips booked through Chase, and a hundred-dollar hotel credit that can cover the fee by itself.",
  {"type": "explainer", "title": "Sapphire Preferred: $95/yr", "pose": "present", "props": [
     {"icon": "food", "color": PREF, "value": "3x", "label": "Dining & gas"},
     {"icon": "plane", "color": PREF, "value": "5x", "label": "Chase Travel"},
     {"icon": "hotel", "color": "green", "value": "$100", "label": "Hotel credit*"}]}),
 ("mechanism", "The Reserve is for frequent flyers. Eight points on Chase travel, airport lounges, and a three-hundred-dollar travel credit. But that fee only pays off if you actually use the perks.",
  {"type": "versus", "title": "Sapphire Reserve: $795/yr",
   "left": {"name": "Preferred", "icon": "card", "color": PREF, "text": "Preferred", "points": ["$95 a year", "3x dining", "$100 hotel credit"]},
   "right": {"name": "Reserve", "icon": "card", "color": RES, "text": "Reserve", "points": ["8x Chase Travel", "Airport lounges", "$300 travel credit"]}}),
 ("mechanism", "Now the rumor. A card called Sapphire Vista showed up in Chase's referral terms, right between the two, then vanished. Chase hasn't announced a thing.",
  {"type": "illustration", "title": "Sapphire Vista?", "caption": "RUMOR: not announced by Chase", "layers": svg_to_layers(KEY_VISUAL)}),
 ("payoff", "If it's real, that spot hints at a middle option, for people who outgrow the Preferred but can't justify seven ninety-five.",
  {"type": "explainer", "title": "If Vista is real...", "pose": "think", "flow": True, "props": [
     {"icon": "card", "color": PREF, "text": "Preferred", "label": "Eat out, 1-2 trips"},
     {"icon": "card", "color": "silver", "text": "Vista?", "label": "Somewhere between"},
     {"icon": "card", "color": RES, "text": "Reserve", "label": "Fly often, use perks"}]}),
 ("loop", "So pick the card that fits how you spend. And did you know...",
  {"type": "cta", "title": "Follow for the Vista update", "subtitle": "Not financial advice. Terms as of Dec 2026."}),
]
script = {"beats": [{"arc": a, "narration": n, "scene": s} for a, n, s in beats],
  "youtube_title": "Chase may be adding a third Sapphire card",
  "sources": ["https://media.chase.com/news/Meet-the-New-Chase-Sapphire-Preferred",
              "https://www.nerdwallet.com/reviews/credit-cards/chase-sapphire-reserve",
              "https://upgradedpoints.com/news/chase-sapphire-vista-credit-card/",
              "https://www.insideflyer.com/posts/chase-sapphire-vista-name-surfaces-in-referral-terms/"]}
script["full_script"] = " ".join(b["narration"] for b in script["beats"])
topic = {"title": "Chase Sapphire Preferred vs Reserve vs the rumored Vista", "series": "Fine Print",
         "category": "finance", "style": "illustrated", "host": {"shirt": "teal"},
         "key_visual": "price ladder with a covered ghost card on the missing middle step, RUMOR stamp"}
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "topic.json").write_text(json.dumps(topic, indent=2))
(OUT / "script.json").write_text(json.dumps(script, indent=2))
print("arc problems:", list(arc_problems(script["beats"])))
print("seq:", scene_sequence(script), "words:", len(script["full_script"].split()))
