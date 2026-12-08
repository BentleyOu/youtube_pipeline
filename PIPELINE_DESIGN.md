# Pipeline Architecture

Topic in, finished vertical Short out. Every frame is drawn in code; there is no stock footage.

```
topic.json (title, category, notes, voice)
      │   optional: research notes (--research)
      ▼
SCENE SCRIPT      pipeline_core/scene_script.py
  Claude writes 7-10 beats: narration + one scene each
  (hook, bigNumber, barChart, comparison, timeline, list, quote, cta)
  + youtube_title / description / tags          → script.json
      ▼
VOICE             pipeline_core/voiceover.py
  ElevenLabs text-to-speech /with-timestamps
  → voiceover.mp3 + per-character timings, normalized to -14 LUFS
      ▼
TIMING            pipeline_core/scene_timing.py
  characters → words (captions) → scene start/end times   → words.json, props.json
      ▼
RENDER            renderer/ (Remotion, React, headless Chrome)
  1080x1920, 30 fps: animated scenes + word-by-word captions + voice → final.mp4
      ▼
QC                scripts/make_short.py
  15-60 s, loudness -20..-9 LUFS                           → qc.json
      ▼
UPLOAD            scripts/upload_youtube_short.py (YouTube Data API v3, OAuth)
```

Entry points:
- One video: `python scripts/make_short.py TOPIC.json [--research notes.md] [--upload --privacy private]`
- Queue and schedule: `scripts/run_daily.py`, `scripts/run_queue_pending.py`, `scripts/daily_pacific_publish.py`, `scripts/daily_backlog_publish.py` (all call `make_short.py`)
- Topic ideas: `scripts/generate_topic_ideas.py`, `scripts/topic_signals_propose.py`

See `docs/NEW_PIPELINE.md` for usage and how to add a scene type.
