#!/usr/bin/env python3
"""Topic -> scene script -> ElevenLabs voice -> Remotion render -> QC -> (upload).

  python scripts/make_short.py topics/topic.example.json
  python scripts/make_short.py TOPIC.json --research notes.md
  python scripts/make_short.py TOPIC.json --no-voice          # preview with estimated timings
  python scripts/make_short.py TOPIC.json --upload --privacy private
  python scripts/make_short.py --from-script output/runs/<id> # re-render an edited run

Without --research, Claude researches the topic with web search first and saves
research.md (skip with --no-web-research). Music: put royalty-free tracks
(e.g. from the YouTube Audio Library) in assets/music/; one is mixed under the
voice at low volume (skip with --no-music). A thumbnail.jpg is taken from the hook.

Each run lives in output/runs/<run_id>/: topic.json, script.json (scene script),
voiceover.mp3, words.json, props.json, final.mp4, qc.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline_core.scene_script import (  # noqa: E402
    SERIES, arc_problems, full_narration, generate_scene_script, scene_sequence,
)
from pipeline_core.scene_timing import build_render_props, estimate_words, words_from_chars  # noqa: E402

RENDERER = ROOT / "renderer"
MUSIC_DIR = ROOT / "assets" / "music"
MUSIC_EXT = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
MAX_SECONDS = 60.0


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:40] or "short"


def _write(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _ffmpeg() -> str:
    return os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"


def normalize_loudness(mp3: Path, target: float = -14.0) -> None:
    """Bring the voiceover to the Shorts loudness target (about -14 LUFS)."""
    tmp = mp3.with_suffix(".norm.mp3")
    subprocess.run(
        [_ffmpeg(), "-v", "error", "-y", "-i", str(mp3), "-af", f"loudnorm=I={target}:TP=-1.5:LRA=11",
         "-ar", "44100", "-b:a", "192k", str(tmp)],
        check=True,
    )
    tmp.replace(mp3)


def pick_music(run_name: str) -> Path | None:
    """Pick a track from assets/music/, rotating by run so videos don't all share one."""
    tracks = sorted(p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in MUSIC_EXT) if MUSIC_DIR.is_dir() else []
    if not tracks:
        return None
    return tracks[sum(map(ord, run_name)) % len(tracks)]


def mix_music(voice: Path, music: Path, volume_db: float = -22.0) -> None:
    """Mix *music* under *voice* (looped, ducked by volume, faded out); voice length + 1 s tail."""
    tmp = voice.with_suffix(".mix.mp3")
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voice)],
        check=True, capture_output=True, text=True,
    ).stdout.strip()) + 1.0
    filt = (
        f"[1:a]volume={volume_db}dB,afade=t=in:d=0.5,afade=t=out:st={max(0.0, dur - 1.5):.2f}:d=1.5[m];"
        "[0:a]apad=pad_dur=1[v];[v][m]amix=inputs=2:duration=first:normalize=0[a]"
    )
    subprocess.run(
        [_ffmpeg(), "-v", "error", "-y", "-i", str(voice), "-stream_loop", "-1", "-i", str(music),
         "-filter_complex", filt, "-map", "[a]", "-t", f"{dur:.2f}", "-ar", "44100", "-b:a", "192k", str(tmp)],
        check=True,
    )
    tmp.replace(voice)


def grab_thumbnail(video: Path, out: Path, at: float = 1.2) -> None:
    """Save the hook frame as the YouTube thumbnail (the uploader picks up thumbnail.jpg)."""
    subprocess.run(
        [_ffmpeg(), "-v", "error", "-y", "-ss", f"{at}", "-i", str(video), "-frames:v", "1", "-q:v", "2", str(out)],
        check=False,
    )


def render(run_dir: Path, props: dict) -> Path:
    """Copy audio into renderer/public, render with Remotion, return final.mp4."""
    public_rel = None
    if props.get("audioSrc"):
        public_rel = f"runs/{run_dir.name}/voiceover.mp3"
        dst = RENDERER / "public" / public_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(run_dir / "voiceover.mp3", dst)
        props = {**props, "audioSrc": public_rel}
    props_path = run_dir / "props.json"
    _write(props_path, props)
    out = run_dir / "final.mp4"
    if not (RENDERER / "node_modules").is_dir():
        subprocess.run(["npm", "ci"], cwd=RENDERER, check=True)
    cmd = ["npx", "remotion", "render", "Short", str(out), f"--props={props_path}"]
    browser = os.environ.get("REMOTION_BROWSER")
    mac_chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if not browser and sys.platform == "darwin" and Path(mac_chrome).exists():
        browser = mac_chrome  # Remotion's bundled Chrome crashes on some Macs (icudtl.dat)
    if browser:
        cmd.append(f"--browser-executable={browser}")
    subprocess.run(cmd, cwd=RENDERER, check=True)
    if public_rel:
        shutil.rmtree((RENDERER / "public" / public_rel).parent, ignore_errors=True)
    return out


def recent_sequences(limit: int = 5) -> list[list[str]]:
    """Scene-type orders of the latest runs, newest first, so the next video looks different."""
    out = []
    for d in sorted((ROOT / "output" / "runs").glob("*"), reverse=True):
        try:
            seq = scene_sequence(json.loads((d / "script.json").read_text()))
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if seq and seq not in out:
            out.append(seq)
        if len(out) >= limit:
            break
    return out


def arc_timing_problems(script: dict, scenes: list[dict]) -> list[str]:
    """Check the voiced arc: tension starts by about 4 s, payoff lands in the second half."""
    beats = script.get("beats", [])
    if not all(b.get("arc") for b in beats):
        return ["script has no story arc (made before arc rules); regenerate it"]
    out = list(arc_problems(beats))
    total = scenes[-1]["end"] if scenes else 0
    t = next((s["start"] for b, s in zip(beats, scenes) if b["arc"] == "tension"), None)
    p = next((s["start"] for b, s in zip(beats, scenes) if b["arc"] == "payoff"), None)
    if t is not None and t > 4.5:
        out.append(f"hook runs too long: tension starts at {t:.1f}s (target 3s)")
    if p is not None and total and p < 0.55 * total:
        out.append(f"payoff comes too early at {p:.1f}s of {total:.1f}s")
    return out


def qc(video: Path, has_audio: bool) -> dict:
    """Length and loudness checks. Shorts target: <= 60 s, about -14 LUFS."""
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
        check=True, capture_output=True, text=True,
    ).stdout.strip())
    report = {"duration_s": round(dur, 2), "problems": []}
    if dur > MAX_SECONDS:
        report["problems"].append(f"too long: {dur:.1f}s > {MAX_SECONDS:.0f}s")
    if dur < 15:
        report["problems"].append(f"too short: {dur:.1f}s")
    if has_audio:
        r = subprocess.run(
            [_ffmpeg(), "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128", "-f", "null", "-"],
            capture_output=True, text=True,
        )
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
        if m:
            lufs = float(m[-1])
            report["integrated_lufs"] = lufs
            if not -20 <= lufs <= -9:
                report["problems"].append(f"loudness {lufs} LUFS is outside -20..-9")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic", nargs="?", type=Path, help="topic JSON")
    ap.add_argument("--research", type=Path, help="research notes (markdown) to ground the script")
    ap.add_argument("--from-script", type=Path, help="existing run dir: reuse its script.json")
    ap.add_argument("--no-voice", action="store_true", help="skip ElevenLabs; estimate timings")
    ap.add_argument("--no-web-research", action="store_true", help="skip the web-search research step")
    ap.add_argument("--no-music", action="store_true", help="don't mix a music bed under the voice")
    ap.add_argument("--upload", action="store_true", help="upload after a clean QC")
    ap.add_argument("--privacy", default="private", choices=("private", "unlisted", "public"))
    ap.add_argument("--category-id", default="22", help="YouTube category (passed to the uploader)")
    ap.add_argument("--chunk-mb", type=int, default=8, help="upload chunk size (passed to the uploader)")
    ap.add_argument("--token", type=Path, default=None, help="YouTube token.json (passed to the uploader)")
    ap.add_argument("--no-publish-json", action="store_true", help="passed to the uploader")
    args = ap.parse_args()
    load_dotenv(ROOT / ".env", override=True)

    if args.from_script:
        run_dir = args.from_script.resolve()
        topic = json.loads((run_dir / "topic.json").read_text())
        script = json.loads((run_dir / "script.json").read_text())
    else:
        if not args.topic:
            ap.error("topic is required unless --from-script is given")
        topic = json.loads(args.topic.read_text())
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        run_dir = ROOT / "output" / "runs" / f"{stamp}_{_slug(topic.get('title', ''))}"
        run_dir.mkdir(parents=True, exist_ok=True)
        _write(run_dir / "topic.json", topic)
        if args.research:
            research = args.research.read_text()
        elif args.no_web_research:
            research = None
        else:
            from pipeline_core.web_research import research_topic

            print("→ Researching with Claude web search…", flush=True)
            research = research_topic(topic)
            (run_dir / "research.md").write_text(research + "\n", encoding="utf-8")
        print("→ Writing scene script with Claude…", flush=True)
        script = generate_scene_script(topic, research, avoid_sequences=recent_sequences())
        script["full_script"] = full_narration(script)
        _write(run_dir / "script.json", script)
    print(f"  {len(script['beats'])} beats: " + ", ".join(b["scene"]["type"] for b in script["beats"]))

    narration = full_narration(script)
    if args.no_voice:
        words, audio = estimate_words(narration), None
    else:
        from pipeline_core.voiceover import synthesize_voice_with_timings

        print("→ Voicing with ElevenLabs…", flush=True)
        chars = synthesize_voice_with_timings(
            narration, run_dir / "voiceover.mp3", voice_id=topic.get("elevenlabs_voice_id")
        )
        words, audio = words_from_chars(chars), "voiceover.mp3"
        music = None if args.no_music else pick_music(run_dir.name)
        if music:
            print(f"→ Mixing music bed: {music.name}", flush=True)
            mix_music(run_dir / "voiceover.mp3", music)
        normalize_loudness(run_dir / "voiceover.mp3")
    _write(run_dir / "words.json", words)

    props = build_render_props(
        script, words, audio_src=audio, accent=topic.get("accent") or SERIES.get(topic.get("series", "")),
        style=topic.get("style"), host=topic.get("host"), series=topic.get("series"),
    )
    print("→ Rendering with Remotion…", flush=True)
    final = render(run_dir, props)

    grab_thumbnail(final, run_dir / "thumbnail.jpg")
    report = qc(final, has_audio=audio is not None)
    report["problems"] += arc_timing_problems(script, props["scenes"])
    _write(run_dir / "qc.json", report)
    print(f"→ QC: {report}")
    print(f"\nDone: {final}")

    if args.upload:
        if report["problems"]:
            print("Not uploading: QC found problems (see qc.json).", file=sys.stderr)
            return 1
        up = [sys.executable, str(ROOT / "scripts" / "upload_youtube_short.py"), str(final),
              "--from-run", str(run_dir), "--privacy", args.privacy,
              "--category-id", args.category_id, "--chunk-mb", str(args.chunk_mb)]
        if args.token:
            up += ["--token", str(args.token)]
        if args.no_publish_json:
            up.append("--no-publish-json")
        subprocess.run(up, check=True)
    print(f"PIPELINE_RUN_DIR={run_dir}", flush=True)  # read by run_daily.py / run_queue_pending.py
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
