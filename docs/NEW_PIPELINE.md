# Motion-graphics pipeline (make_short.py)

One command turns a topic into a finished Short with code-drawn visuals:

```
python scripts/make_short.py topics/topic.example.json            # render only
python scripts/make_short.py TOPIC.json --research notes.md        # ground the script in research
python scripts/make_short.py TOPIC.json --upload --privacy private  # render, QC, upload
python scripts/make_short.py --from-script output/runs/<run_id>     # re-render after editing script.json
python scripts/make_short.py TOPIC.json --no-voice                  # preview without ElevenLabs
```

Steps:
1. `pipeline_core/scene_script.py`: Claude writes 7-10 beats, each a narration line plus one scene (hook, bigNumber, barChart, comparison, timeline, list, quote, cta).
2. `pipeline_core/voiceover.py`: ElevenLabs `with-timestamps` returns the voice and per-character timings.
3. `pipeline_core/scene_timing.py`: timings become word captions and scene start/end times.
4. `renderer/`: Remotion draws every frame (1080x1920, 30 fps). Preview with `cd renderer && npm run dev`.
5. QC: length 15-60 s and loudness between -20 and -9 LUFS. Upload is skipped when QC fails.

Setup: Node 20+, then `cd renderer && npm ci`; Python deps from `requirements-pipeline.txt`.
To add a scene type, add it to `renderer/src/schema.ts`, a component in `renderer/src/scenes/`, and its JSON schema in `pipeline_core/scene_script.py`.

## Story arc (monetization rule)

YouTube stopped paying for templated AI content in July 2026, so every script follows a real arc, tagged per beat in `script.json` (`arc`):

| Stage | Time | Beats |
| --- | --- | --- |
| hook | 0-3 s | 1, at most 10 words |
| tension | 3-12 s | 1-2, the last ends on an open question |
| mechanism | 12-45 s | exactly 3 |
| payoff | 45-55 s | 1, answers the question |
| loop | 55-60 s | 1 (the cta scene), leads back into the hook |

`scene_script.arc_problems` rejects a script that breaks this (Claude gets one retry with the problems). After rendering, `make_short.py` QC also fails a video whose hook runs past about 4.5 s or whose payoff lands in the first half, which blocks upload. Each new script is shown the scene-type orders of the last 5 runs and must not repeat one, so videos don't all look alike. No real person is ever animated speaking.

## Free upgrades (2026-12-08)

- **Web research:** without `--research`, `make_short.py` first has Claude research the topic with web search and saves `research.md` (facts with source URLs). The script may only use those facts. Skip with `--no-web-research`.
- **Music bed:** put royalty-free tracks in `assets/music/` (YouTube Studio > Audio Library, "Attribution not required"). One is mixed under the voice at about -22 dB, rotating per run. Skip with `--no-music`.
- **Thumbnail:** the hook frame is saved as `thumbnail.jpg`, and the uploader sets it automatically.
- **Learning what works:** `python scripts/fetch_performance.py` pulls views and likes for every uploaded run into `output/performance.json` (same token as uploads). `generate_topic_ideas.py` then tells Claude which topics did best and worst. It needs at least 4 public videos that are 2 or more days old.
