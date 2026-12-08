# Video styles

Set `"style"` in the topic JSON (or in the render props) to pick the look of the whole Short.

| style | look | scene types |
|---|---|---|
| `motion` (default) | dark motion graphics, big type, charts | hook, bigNumber, barChart, comparison, timeline, list, quote, cta |
| `illustrated` | cartoon explainer: warm paper, flat colour, ink outlines, a recurring host character | all of the above, plus `explainer`, `versus` and `illustration` |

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
- **illustration**: a one-off picture Claude draws as SVG for this topic (the key visual), revealed layer by layer.
  Every illustrated video must have one. `pipeline_core/svg_safe.py` strips everything except plain shapes and text.

## Lottie animated props

`@remotion/lottie` plays looping Lottie animations as props: set `"lottie": "<name>"` on an explainer prop or a
versus side (the icon stays as the fallback). The library lives in `public/lottie/` and is listed in
`manifest.json`; the script writer offers whatever is listed there.

Add one: download the "Lottie JSON" from LottieFiles (free animations use the Lottie Simple License, which allows
commercial use), then run
`python renderer/scripts/add_lottie.py file.json --name coins-rain --description "..." --source <url> --license "Lottie Simple License"`.
Starter: `coin-bounce` (own work).

## Original-content rules (YouTube, July 2026)

YouTube doesn't monetize templated, mass-produced AI videos and reviews the whole channel. So:
- each illustrated video gets at least one illustration drawn for its topic (`illustration` scene, required by validation);
- the script writer is told to tell one story with an arc, and is shown the scene orders of the last 10 runs;
  a script that repeats one (or its first five scenes) is sent back;
- the four series have their own accent colour and a badge (`"series"` in the topic):
  Fine Print `#0F9D74`, How Power Works `#3B5BDB`, Inside the Machine `#8B5CF6`, Case File `#E8590C`;
- never animate a real person's face or voice; people appear as generic figures or props.

Preview: `python3 scripts/make_illustrated_sample.py`, then `npm run dev` and open `IllustratedSample`.

Example topic fields:

```json
{"title": "Amex Platinum vs Chase Sapphire Reserve", "series": "Fine Print", "style": "illustrated",
 "key_visual": "a seesaw: the $895 fee outweighs the credits you'd actually use", "host": {"shirt": "teal"}}
```
