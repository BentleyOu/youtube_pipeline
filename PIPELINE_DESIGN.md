# Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        INPUT                                    │
│                    topic.json                                   │
│         (title, category, notes, voice_id)                      │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SCRIPT GENERATION                            │
│                   Claude (Anthropic)                            │
│                                                                 │
│  notes prompt → hook → context → mid_hook → insight → cta      │
│  + youtube_title, description, tags, search_keywords           │
│                       script.json                               │
└──────────────┬──────────────────────────────┬───────────────────┘
               │                              │
               ▼                              ▼
┌──────────────────────────┐    ┌─────────────────────────────────┐
│       VOICEOVER          │    │        STOCK VIDEO              │
│   ElevenLabs (TTS)       │    │   Pexels / Storyblocks          │
│                          │    │   (or local library)            │
│  full_script → .mp3      │    │                                 │
│  (~60s audio)            │    │  search_keywords → clips        │
└──────────┬───────────────┘    │  aligned to Whisper timestamps  │
           │                    │  → stock_source.mp4             │
           │   ┌────────────────┘         │                       │
           │   │   Whisper                │                       │
           │   │  (word timestamps        │                       │
           │   │   for B-roll beats)      │                       │
           │   └──────────┬───────────────┘                       │
           │              │
           ▼              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      MUXING (ffmpeg)                            │
│                                                                 │
│           audio.mp3  +  stock_source.mp4  →  9:16 video        │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      CAPTIONS                                   │
│                                                                 │
│   Whisper transcribes .mp3 → .srt                               │
│   ffmpeg burns subtitles into video                             │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                       final.mp4                                 │
│              9:16 vertical  •  ~60s  •  captioned               │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                   YOUTUBE UPLOAD                                │
│              YouTube Data API v3 (OAuth)                        │
│                                                                 │
│   title + description + tags + privacy → video_id + URL        │
│                      publish.json                               │
└─────────────────────────────────────────────────────────────────┘
```

## Two parallel tracks merge at muxing

- **Left track:** `topic.json → Claude → ElevenLabs → voiceover.mp3`
- **Right track:** `script.json search_keywords → stock video fetch`, timed by Whisper beat alignment

## Single command end-to-end

```bash
python scripts/run_pipeline_upload.py topics/episodes/my_topic.json --privacy private
```

## Output per run

```
output/runs/YYYYMMDD_HHMMSS/
├── topic.json          # input config
├── script.json         # Claude-generated script + metadata
├── voiceover.mp3       # ElevenLabs TTS
├── voiceover.srt       # Whisper transcription
├── stock_source.mp4    # raw stock footage
├── final.mp4           # captioned, muxed, ready to publish
└── publish.json        # video_id, URL, upload timestamp
```
