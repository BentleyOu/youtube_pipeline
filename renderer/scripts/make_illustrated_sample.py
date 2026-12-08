"""Build sample/amex-vs-sapphire.json: a preview of the illustrated style.

Card terms are from NerdWallet's comparison, updated Oct 12, 2026
(nerdwallet.com/credit-cards/learn/chase-sapphire-reserve-vs-amex-platinum-comparison).
Timings are estimated (no audio), like make_sample.py.
"""
from make_sample import build

BEATS = [
    ("Amex Platinum or Chase Sapphire Reserve? Here's who each card is actually for.",
     {"type": "hook", "kicker": "Card wars", "title": "Which premium card is for you?", "highlight": "you"}),
    ("First, both are expensive. Platinum costs eight ninety-five a year. Sapphire Reserve costs seven ninety-five.",
     {"type": "explainer", "title": "The price of entry", "pose": "present", "props": [
         {"icon": "card", "color": "silver", "text": "Platinum", "value": "$895", "label": "Amex Platinum"},
         {"icon": "card", "color": "navy", "text": "Reserve", "value": "$795", "label": "Sapphire Reserve"}]}),
    ("The fees are offset by credits. But a credit only saves you money if you'd spend that money anyway.",
     {"type": "explainer", "pose": "think", "props": [
         {"icon": "bulb", "label": "Credits only count if you'd spend anyway"}]}),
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
    build(BEATS, "Amex Platinum vs Sapphire Reserve", "#FF6B4A", "amex-vs-sapphire",
          style="illustrated", host={"shirt": "teal"})
