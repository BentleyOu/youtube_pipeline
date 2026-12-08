"""Build sample/amex-vs-sapphire.json: a preview of the illustrated style.

Card terms are from NerdWallet's comparison, updated Oct 12, 2026
(nerdwallet.com/credit-cards/learn/chase-sapphire-reserve-vs-amex-platinum-comparison).
Timings are estimated (no audio), like make_sample.py.
"""
import sys
from pathlib import Path

from make_sample import build

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pipeline_core.svg_safe import svg_to_layers  # noqa: E402

INK = 'stroke="#1F1B2D" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"'
TILT = 'transform="rotate(-6 450 560)"'
# Key visual: the fee outweighs the credits you'd actually use.
KEY_VISUAL = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 900">
<g>
  <rect x="290" y="700" width="320" height="34" rx="10" fill="#C9CED6" {INK}/>
  <polygon points="450,560 375,700 525,700" fill="#FFC23D" {INK}/>
  <rect x="110" y="545" width="680" height="30" rx="12" fill="#FF6B4A" {INK} {TILT}/>
</g>
<g {TILT}>
  <path d="M 190 410 Q 190 360 220 360 Q 250 360 250 410" fill="none" stroke="#1F1B2D" stroke-width="14" stroke-linecap="round"/>
  <rect x="140" y="405" width="160" height="140" rx="20" fill="#2A3A73" {INK}/>
  <text x="220" y="482" text-anchor="middle" font-size="54" font-weight="900" fill="#FFFFFF">$895</text>
  <text x="220" y="522" text-anchor="middle" font-size="30" font-weight="800" fill="#FFFFFF">FEE</text>
</g>
<g {TILT}>
  <rect x="580" y="485" width="190" height="60" rx="10" fill="#3DBE6B" {INK}/>
  <text x="675" y="528" text-anchor="middle" font-size="36" font-weight="900" fill="#1F1B2D">$300</text>
  <rect x="595" y="425" width="170" height="60" rx="10" fill="#FFC23D" {INK}/>
  <text x="680" y="468" text-anchor="middle" font-size="36" font-weight="900" fill="#1F1B2D">$200</text>
</g>
<g {TILT}>
  <rect x="585" y="365" width="190" height="60" rx="10" fill="#FFFFFF" fill-opacity="0.6" {INK} stroke-dasharray="14 12"/>
  <text x="680" y="407" text-anchor="middle" font-size="30" font-weight="800" fill="#1F1B2D" opacity="0.5">unused</text>
  <rect x="600" y="305" width="160" height="60" rx="10" fill="#FFFFFF" fill-opacity="0.6" {INK} stroke-dasharray="14 12"/>
  <text x="680" y="347" text-anchor="middle" font-size="30" font-weight="800" fill="#1F1B2D" opacity="0.5">unused</text>
</g>
<g>
  <text x="225" y="300" text-anchor="middle" font-size="40" font-weight="800" fill="#1F1B2D">what you pay</text>
  <text x="680" y="230" text-anchor="middle" font-size="40" font-weight="800" fill="#1F1B2D">what you use</text>
</g>
</svg>"""

BEATS = [
    ("Amex Platinum or Chase Sapphire Reserve? Here's who each card is actually for.",
     {"type": "hook", "kicker": "Card wars", "title": "Which premium card is for you?", "highlight": "you"}),
    ("First, both are expensive. Platinum costs eight ninety-five a year. Sapphire Reserve costs seven ninety-five.",
     {"type": "explainer", "title": "The price of entry", "pose": "present", "props": [
         {"icon": "card", "color": "silver", "text": "Platinum", "value": "$895", "label": "Amex Platinum"},
         {"icon": "card", "color": "navy", "text": "Reserve", "value": "$795", "label": "Sapphire Reserve"}]}),
    ("The fees are offset by credits. But a credit only saves you money if you'd spend that money anyway.",
     {"type": "illustration", "title": "Who pays for your perks?", "caption": "Unused credits are worth $0",
      "layers": svg_to_layers(KEY_VISUAL)}),
    ("For travel, Amex gives five points per dollar on flights, plus access to over fifteen hundred airport lounges. "
     "Sapphire gives eight points on travel booked through Chase, and a simple three hundred dollar travel credit.",
     {"type": "versus", "title": "Travel perks",
      "left": {"name": "Platinum", "icon": "plane", "points": ["5x on flights", "1,550+ lounges", "$200 airline credit"]},
      "right": {"name": "Reserve", "icon": "plane", "color": "navy",
                "points": ["8x via Chase Travel", "4x booked direct", "$300 travel credit"]}}),
    ("But at restaurants, Sapphire Reserve wins. Three points per dollar on dining. Platinum earns just one.",
     {"type": "explainer", "pose": "point", "props": [
         {"icon": "food", "color": "navy", "value": "3x", "label": "Reserve on dining"},
         {"icon": "food", "color": "silver", "value": "1x", "label": "Platinum on dining"}]}),
    ("Platinum's value hides in lots of small monthly credits, like Uber, Resy and streaming. Forget them, and you lose money.",
     {"type": "explainer", "pose": "shrug", "flow": True, "hostSide": "right", "props": [
         {"icon": "gift", "label": "Lots of monthly credits"},
         {"icon": "clock", "label": "Easy to forget"},
         {"icon": "chartDown", "label": "Unused = lost value"}]}),
    ("So if you fly a lot and love lounges, pick Platinum. If you eat out and want simpler credits, pick Sapphire Reserve.",
     {"type": "versus", "title": "Pick yours",
      "left": {"name": "Platinum", "icon": "card", "color": "silver", "text": "Platinum",
               "points": ["Flies often", "Loves lounges"]},
      "right": {"name": "Reserve", "icon": "card", "color": "navy", "text": "Reserve",
                "points": ["Eats out a lot", "Wants simple credits"]}}),
    ("Terms change often, so check before you apply. Follow for money, explained simply.",
     {"type": "cta", "title": "Know the card before the fee hits", "subtitle": "Terms as of Oct 2026"}),
]

if __name__ == "__main__":
    build(BEATS, "Amex Platinum vs Sapphire Reserve", "#0F9D74", "amex-vs-sapphire",
          style="illustrated", host={"shirt": "teal"}, series="Fine Print")
