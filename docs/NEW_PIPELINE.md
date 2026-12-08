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
