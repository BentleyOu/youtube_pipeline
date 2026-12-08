# Video styles

Set `"style"` in the topic JSON (or in the render props) to pick the look of the whole Short.

| style | look | scene types |
|---|---|---|
| `motion` (default) | dark motion graphics, big type, charts | hook, bigNumber, barChart, comparison, timeline, list, quote, cta |
| `illustrated` | cartoon explainer: warm paper, flat colour, ink outlines, a recurring host character | all of the above, plus `explainer` and `versus` |

## Illustrated style

- **Host** (`src/illustrated/Host.tsx`): an SVG character with posed arms, blinking, idle bob, and a mouth that
  moves with the voiceover's word timings. Poses: neutral, wave, point, present, think, shrug, celebrate, worried.
  He waves on the hook and celebrates on the CTA automatically. Change his look per channel with
  `"host": {"shirt": "teal", "skin": "#F2C29B", "hair": "#2B2233", "glasses": true}`.
- **Props** (`src/illustrated/Icons.tsx`): 26 flat props on a 200x200 grid (card, coin, cash, piggy, plane, hotel,
  food, lounge, gift, chip, robot, building, capitol, newspaper, phone, chartUp, chartDown, shield, clock, bulb,
  globe, warning, house, person, scale, handshake). Colours are palette names from `src/theme.ts`.
- **explainer**: host beside 1-3 props that pop in one by one; `flow: true` adds arrows for cause and effect.
- **versus**: two props face off, points tick in, optional crown for the winner.

Preview: `python3 scripts/make_illustrated_sample.py`, then `npm run dev` and open `IllustratedSample`.

Example topic fields:

```json
{"title": "Amex Platinum vs Chase Sapphire Reserve", "style": "illustrated", "accent": "#FF6B4A", "host": {"shirt": "teal"}}
```
