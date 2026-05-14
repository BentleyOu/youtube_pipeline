"""Local Shorts pipeline: topic.json → final.mp4 (used by CLI and upload wrapper)."""

from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def _print_upload_next_steps(run_dir: Path, final_path: Path) -> None:
    print(
        "\nNext (upload): defaults to private for testing.\n"
        f"  python scripts/upload_youtube_short.py {final_path} --from-run {run_dir}\n"
        "Or one step: python scripts/run_pipeline_upload.py TOPIC.json\n"
        "When ready for everyone to see it, use --privacy public, YouTube Studio, or\n"
        "  python scripts/youtube_set_privacy.py VIDEO_ID --privacy public\n"
    )


def _resolve_under_root(path: Path) -> Path:
    path = path if path.is_absolute() else (ROOT / path)
    return path.resolve()


def _run_voice_video_captions(
    *,
    run_dir: Path,
    topic: dict[str, Any],
    script: dict[str, Any],
    skip_captions: bool,
    print_upload_hint: bool,
) -> Path:
    from pipeline_core.captions import burn_subtitles, transcribe_to_srt
    from pipeline_core.topic_preset import resolve_elevenlabs_voice_id
    from pipeline_core.util import ffprobe_duration_seconds
    from pipeline_core.video_pexels import (
        build_script_aligned_stock_video,
        concat_stock_videos_for_mux,
        fetch_stock_mp4,
        mux_loop_to_audio,
        stock_queries_from_script,
    )
    from pipeline_core.stock_library_pick import (
        pick_stock_library_file,
        pick_stock_paths_filling_duration,
        pick_stock_script_aligned_plan,
        script_alignment_beat_texts,
        stock_library_auto_enabled,
        stock_library_multi_enabled,
        stock_library_multi_max_clips,
        stock_library_script_align_enabled,
        stock_library_script_align_use_whisper,
    )
    from pipeline_core.whisper_align import (
        beat_time_ranges_from_whisper,
        transcribe_words,
        words_json_path,
    )
    from pipeline_core.video_storyblocks import fetch_storyblocks_mp4
    from pipeline_core.voiceover import synthesize_voice

    full = script["full_script"].strip()
    title_fb = str(topic.get("title", "") or "news").strip()[:120]
    pexels_queries = stock_queries_from_script(script, fallback=title_fb or None)

    voice_id = resolve_elevenlabs_voice_id(topic)
    genre = topic.get("preset") or topic.get("category") or "default"
    print(f"→ Voiceover (ElevenLabs, voice_id={voice_id}, preset/category={genre})…")
    audio_path = run_dir / "voiceover.mp3"
    synthesize_voice(full, audio_path, voice_id=voice_id)

    stock_path = run_dir / "stock_source.mp4"
    local_raw = (
        str(topic.get("stock_library_file") or topic.get("local_stock_mp4") or "").strip()
    )
    if local_raw:
        src = _resolve_under_root(Path(local_raw))
        if not src.is_file():
            print(f"Local stock file not found: {src}", file=sys.stderr)
            raise SystemExit(1)
        print(f"→ Stock video (local library): {src.name}")
        shutil.copyfile(src, stock_path)
    elif stock_library_auto_enabled(topic):
        got_library = False
        try:
            audio_dur = float(ffprobe_duration_seconds(audio_path))
        except Exception:
            audio_dur = 30.0
            print(
                "→ Could not read voiceover duration; using 30s for stock timing",
                flush=True,
            )

        if stock_library_script_align_enabled(topic):
            beat_ranges: list[tuple[float, float]] | None = None
            if stock_library_script_align_use_whisper(topic):
                try:
                    print("→ Whisper word timestamps (B-roll beat alignment)…", flush=True)
                    w_cache = words_json_path(audio_path)
                    words = transcribe_words(audio_path, json_out=w_cache)
                    beat_ranges = beat_time_ranges_from_whisper(
                        words,
                        script_alignment_beat_texts(script),
                        voice_end_seconds=audio_dur,
                    )
                    if beat_ranges is None:
                        print(
                            "→ Whisper beat match failed; using word-count beat lengths",
                            flush=True,
                        )
                except Exception as e:
                    print(
                        f"→ Whisper word pass failed ({e!r}); using word-count beat lengths",
                        flush=True,
                    )
                    beat_ranges = None
            align_plan = pick_stock_script_aligned_plan(
                ROOT,
                topic,
                script,
                audio_dur,
                beat_time_ranges=beat_ranges,
            )
            if align_plan:
                got_library = True
                print(
                    f"→ Stock video (script-aligned, {len(align_plan)} beats, "
                    f"{audio_dur:.1f}s voice)…",
                    flush=True,
                )
                build_script_aligned_stock_video(
                    align_plan,
                    stock_path,
                    work_dir=run_dir / "stock_align_work",
                )
        if not got_library and stock_library_multi_enabled(topic):
            multi_paths = pick_stock_paths_filling_duration(
                ROOT,
                topic,
                script,
                min_total_seconds=audio_dur,
                max_clips=stock_library_multi_max_clips(),
            )
            if multi_paths:
                got_library = True
                if len(multi_paths) == 1:
                    print(f"→ Stock video (library auto, 1 clip): {multi_paths[0].name}")
                    shutil.copyfile(multi_paths[0], stock_path)
                else:
                    print(
                        f"→ Stock video (library multi, {len(multi_paths)} clips → "
                        f"{stock_path.name}; voice {audio_dur:.1f}s)",
                        flush=True,
                    )
                    concat_stock_videos_for_mux(multi_paths, stock_path)
        if not got_library:
            src = pick_stock_library_file(ROOT, topic, script)
            if src is not None:
                print(f"→ Stock video (library auto): {src.name}")
                shutil.copyfile(src, stock_path)
                got_library = True
        if not got_library:
            print(
                "→ No library match (manifest / empty folder); using API stock…",
                flush=True,
            )
            source = str(topic.get("video_source") or os.environ.get("VIDEO_SOURCE") or "pexels").strip().lower()
            if source in ("storyblocks", "videoblocks", "video_blocks"):
                print("→ Stock video (Storyblocks)…")
                fetch_storyblocks_mp4(pexels_queries, stock_path)
            else:
                print("→ Stock video (Pexels)…")
                fetch_stock_mp4(pexels_queries, stock_path)
    else:
        source = str(topic.get("video_source") or os.environ.get("VIDEO_SOURCE") or "pexels").strip().lower()
        if source in ("storyblocks", "videoblocks", "video_blocks"):
            print("→ Stock video (Storyblocks)…")
            fetch_storyblocks_mp4(pexels_queries, stock_path)
        else:
            print("→ Stock video (Pexels)…")
            fetch_stock_mp4(pexels_queries, stock_path)

    print("→ Mux 9:16 video + audio (ffmpeg)…")
    raw_path = run_dir / "raw_video.mp4"
    mux_loop_to_audio(stock_path, audio_path, raw_path)

    if skip_captions:
        final_path = run_dir / "final.mp4"
        shutil.copyfile(raw_path, final_path)
        print(f"Done (no captions): {final_path}")
        if print_upload_hint:
            _print_upload_next_steps(run_dir, final_path)
        return run_dir

    print("→ Captions (Whisper; may download model on first run)…")
    srt_path = transcribe_to_srt(audio_path)

    print("→ Burn subtitles (ffmpeg)…")
    final_path = run_dir / "final.mp4"
    burn_subtitles(raw_path, srt_path, final_path)
    print(f"Done: {final_path}")
    if print_upload_hint:
        _print_upload_next_steps(run_dir, final_path)
    return run_dir


def run_local_pipeline(
    *,
    topic_path: Path | None = None,
    continue_run: Path | None = None,
    skip_captions: bool = False,
    print_upload_hint: bool = True,
    optimize_script: bool = False,
) -> Path:
    """
    Run the full local pipeline. Returns ``run_dir`` (contains ``final.mp4``).

    Pass exactly one of ``topic_path`` (new run) or ``continue_run`` (reuse ``script.json``
    in that folder).

    Raises ``SystemExit(1)`` on validation errors; propagates other exceptions from APIs/ffmpeg.
    """
    _env_path = ROOT / ".env"
    load_dotenv(_env_path, override=True)

    if (topic_path is None) == (continue_run is None):
        print(
            "Specify exactly one of: topic JSON path, or --continue-run RUN_DIR",
            file=sys.stderr,
        )
        raise SystemExit(1)

    from pipeline_core.script_generator import (
        generate_script,
        optimize_script as claude_optimize_script,
        write_script_json,
    )
    from pipeline_core.topic_preset import merge_topic_with_preset
    from pipeline_core.util import require_ffmpeg_subtitles_filter, resolve_ffmpeg

    resolve_ffmpeg()
    if not skip_captions:
        require_ffmpeg_subtitles_filter()

    if continue_run is not None:
        run_dir = _resolve_under_root(continue_run)
        if not run_dir.is_dir():
            print(f"Run directory not found: {run_dir}", file=sys.stderr)
            raise SystemExit(1)
        t_path = run_dir / "topic.json"
        s_path = run_dir / "script.json"
        if not t_path.is_file() or not s_path.is_file():
            print(
                f"--continue-run requires {t_path.name} and {s_path.name} in {run_dir}",
                file=sys.stderr,
            )
            raise SystemExit(1)
        topic = json.loads(t_path.read_text(encoding="utf-8"))
        script = json.loads(s_path.read_text(encoding="utf-8"))
        for k in ("full_script", "hook", "search_keywords"):
            if k not in script:
                print(f"script.json missing key: {k}", file=sys.stderr)
                raise SystemExit(1)
        print(f"→ Continuing run in-place: {run_dir}")
        return _run_voice_video_captions(
            run_dir=run_dir,
            topic=topic,
            script=script,
            skip_captions=skip_captions,
            print_upload_hint=print_upload_hint,
        )

    assert topic_path is not None
    topic_path = _resolve_under_root(topic_path)
    if not topic_path.is_file():
        print(f"Topic file not found: {topic_path}", file=sys.stderr)
        raise SystemExit(1)

    if not _env_path.is_file():
        ex = ROOT / ".env.example"
        print(
            f"Missing secrets file: {_env_path}\n"
            f"  cp {ex} {_env_path}\n"
            f"Then edit {_env_path} and add your API keys (start with ANTHROPIC_API_KEY).",
            file=sys.stderr,
        )
        raise SystemExit(1)
    if not (os.environ.get("ANTHROPIC_API_KEY") or "").strip():
        print(
            f"ANTHROPIC_API_KEY is empty. Set it in {_env_path} (no quotes around the value).",
            file=sys.stderr,
        )
        raise SystemExit(1)

    topic_raw = json.loads(topic_path.read_text(encoding="utf-8"))
    topic = merge_topic_with_preset(topic_raw, ROOT)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    run_dir = ROOT / "output" / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "topic.json").write_text(json.dumps(topic, indent=2), encoding="utf-8")

    print("→ Generating script (Claude)…")
    script = generate_script(topic)
    do_optimize = optimize_script or bool(topic.get("script_optimize"))
    if do_optimize:
        print("→ Optimizing script (second Claude pass)…")
        script = claude_optimize_script(script, topic)
    write_script_json(script, run_dir / "script.json")

    return _run_voice_video_captions(
        run_dir=run_dir,
        topic=topic,
        script=script,
        skip_captions=skip_captions,
        print_upload_hint=print_upload_hint,
    )
