#!/usr/bin/env python3
"""
Upload a vertical video as a YouTube Short using OAuth token from youtube_oauth_setup.py.

Prereqs:
  • scripts/client_secret.json + OAuth token JSON (OAuth scope: youtube — upload + privacy updates).
  • Default ``scripts/token.json``. Optional per-topic ``youtube_token_file`` if you add more channels later.
  • Each token is obtained by signing in as the Google account that **owns** that YouTube channel.

Usage:
  cd pipeline && source .venv/bin/activate
  python scripts/upload_youtube_short.py output/runs/.../final.mp4 --from-run output/runs/...
  python scripts/upload_youtube_short.py …/final.mp4 --from-run … --privacy public
  # With --from-run, writes publish.json unless --no-publish-json.

Optional custom thumbnail (after upload): place ``thumbnail.jpg``, ``thumbnail.jpeg``, or ``thumbnail.png``
in the run directory (checked in that order). Or set ``YOUTUBE_AUTO_THUMBNAIL=1`` (and optional
``YOUTUBE_THUMBNAIL_SEC``, default 1.0) to extract a JPEG frame with ffmpeg from the uploaded video.
Thumbnail API failures are warnings only; the video upload still counts as success.

Loads ``pipeline/.env`` so those env vars work when invoking this script directly.

See: https://developers.google.com/youtube/v3/guides/uploading_a_video
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env", override=True)

from pipeline_core.topic_preset import resolve_youtube_token_path  # noqa: E402
from pipeline_core.youtube_auth import load_credentials  # noqa: E402
from pipeline_core.youtube_snippet_tags import clip_tags_for_youtube_snippet  # noqa: E402

DEFAULT_TOKEN = SCRIPTS / "token.json"

_TAG_MAX = 30


def _description_includes_shorts_hashtag(description: str) -> bool:
    return "#shorts" in description.lower()


def _ensure_shorts_in_description(description: str) -> str:
    d = (description or "").strip()
    if not d:
        return "#Shorts"
    if _description_includes_shorts_hashtag(d):
        return d[:5000]
    combined = d + "\n\n#Shorts"
    return combined[:5000]


def _tags_from_youtube_tags_field(raw: Any) -> list[str]:
    tags: list[str] = []
    if isinstance(raw, list):
        for x in raw:
            if isinstance(x, str) and x.strip():
                tags.append(x.strip()[:_TAG_MAX])
    elif isinstance(raw, str):
        for part in raw.split(","):
            s = part.strip()
            if s:
                tags.append(s[:_TAG_MAX])
    seen: set[str] = set()
    out: list[str] = []
    for t in tags:
        low = t.lower()
        if low not in seen:
            seen.add(low)
            out.append(t)
    return out[:30]


def _tags_from_search_keywords(kw: Any) -> list[str]:
    if not isinstance(kw, str) or not kw.strip():
        return []
    return [t.strip()[:_TAG_MAX] for t in kw.split(",") if t.strip()][:30]


def _prepend_category(tags: list[str], category: Any) -> list[str]:
    if not category:
        return tags[:30]
    c = str(category).strip()
    if not c:
        return tags[:30]
    low = {t.lower() for t in tags}
    if c.lower() in low:
        return tags[:30]
    return [c[:_TAG_MAX], *tags][:30]


def _metadata_from_run(run_dir: Path) -> tuple[str, str, list[str]]:
    topic = json.loads((run_dir / "topic.json").read_text(encoding="utf-8"))
    script = json.loads((run_dir / "script.json").read_text(encoding="utf-8"))

    yt_title = script.get("youtube_title")
    if isinstance(yt_title, str) and yt_title.strip():
        title = yt_title.strip()[:100]
    else:
        title = (topic.get("title") or "Short")[:100]

    yt_desc = script.get("youtube_description")
    if isinstance(yt_desc, str) and yt_desc.strip():
        body = yt_desc.strip()
    else:
        body = (script.get("full_script") or "").strip()
    description = _ensure_shorts_in_description(body)

    yt_tags = _tags_from_youtube_tags_field(script.get("youtube_tags"))
    if yt_tags:
        tags = _prepend_category(yt_tags, topic.get("category"))
    else:
        tags = _tags_from_search_keywords(script.get("search_keywords"))
        tags = _prepend_category(tags, topic.get("category"))

    tags = clip_tags_for_youtube_snippet(tags)
    if not tags:
        cat = topic.get("category")
        if cat:
            c = str(cat).strip()[:_TAG_MAX]
            if len(c) >= 2:
                tags = clip_tags_for_youtube_snippet([c])

    return title, description, tags


def _is_youtube_signup_required(e: HttpError) -> bool:
    for d in getattr(e, "error_details", None) or []:
        if isinstance(d, dict) and d.get("reason") == "youtubeSignupRequired":
            return True
    return "youtubeSignupRequired" in str(e)


def _write_publish_json(
    run_dir: Path,
    *,
    video_id: str,
    privacy: str,
    title: str,
    channel_label: str | None = None,
    token_basename: str | None = None,
) -> None:
    rec = {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "privacy": privacy,
        "title": title,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
    }
    if channel_label:
        rec["youtube_channel_label"] = channel_label
    if token_basename:
        rec["youtube_token_file"] = token_basename
    path = run_dir / "publish.json"
    path.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def upload_video(
    video_path: Path,
    *,
    title: str,
    description: str,
    tags: list[str],
    privacy: str,
    category_id: str,
    token_path: Path,
    chunk_mb: int = 8,
) -> tuple[str, Any]:
    creds = load_credentials(token_path)
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

    tags = clip_tags_for_youtube_snippet(tags)

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags,
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        resumable=True,
        chunksize=max(256 * 1024, chunk_mb * 1024 * 1024),
    )

    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  … {int(status.progress() * 100)}% uploaded", flush=True)

    vid = response.get("id")
    if not vid:
        raise RuntimeError(f"Unexpected API response: {response!r}")
    return vid, youtube


def _ffmpeg_thumbnail_frame(video_path: Path, out_jpg: Path, sec: float) -> bool:
    ffmpeg = (os.environ.get("FFMPEG") or "").strip() or "ffmpeg"
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        str(sec),
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(out_jpg),
    ]
    try:
        r = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except FileNotFoundError as e:
        print(f"Warning: ffmpeg not found for thumbnail ({e}); skipping.", file=sys.stderr)
        return False
    except subprocess.TimeoutExpired:
        print("Warning: ffmpeg thumbnail timed out; skipping.", file=sys.stderr)
        return False
    if r.returncode != 0:
        err = (r.stderr or "").strip() or "unknown error"
        print(f"Warning: ffmpeg thumbnail failed: {err}", file=sys.stderr)
        return False
    return out_jpg.is_file() and out_jpg.stat().st_size > 0


def maybe_set_thumbnail(
    youtube: Any,
    video_id: str,
    run_dir: Path | None,
    video_path: Path,
) -> None:
    if run_dir is None or not run_dir.is_dir():
        return

    image_path: Path | None = None
    for name in ("thumbnail.jpg", "thumbnail.jpeg", "thumbnail.png"):
        p = run_dir / name
        if p.is_file():
            image_path = p
            break

    tmp_path: Path | None = None
    if image_path is None:
        auto = os.environ.get("YOUTUBE_AUTO_THUMBNAIL", "").strip().lower()
        if auto not in ("1", "true", "yes"):
            return
        try:
            sec = float(os.environ.get("YOUTUBE_THUMBNAIL_SEC", "1.0") or "1.0")
        except ValueError:
            sec = 1.0
        fd, tmp = tempfile.mkstemp(prefix="yt_thumb_", suffix=".jpg")
        os.close(fd)
        tmp_path = Path(tmp)
        if not _ffmpeg_thumbnail_frame(video_path, tmp_path, max(0.0, sec)):
            if tmp_path.is_file():
                tmp_path.unlink(missing_ok=True)
            return
        image_path = tmp_path

    assert image_path is not None
    ext = image_path.suffix.lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"

    try:
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(str(image_path), mimetype=mime),
        ).execute()
        print("Set custom thumbnail on YouTube.", flush=True)
    except HttpError as e:
        print(f"Warning: thumbnail upload failed ({e}); video upload succeeded.", file=sys.stderr)
    except OSError as e:
        print(f"Warning: thumbnail read/upload failed ({e}); video upload succeeded.", file=sys.stderr)
    finally:
        if tmp_path is not None and tmp_path.is_file():
            tmp_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload MP4 to YouTube (Shorts-friendly metadata)")
    parser.add_argument("video", type=Path, help="Path to final.mp4 (or any video file)")
    parser.add_argument(
        "--from-run",
        type=Path,
        default=None,
        help="Run directory with topic.json + script.json (fills title, description, tags)",
    )
    parser.add_argument("--title", default=None, help="Override title (max 100 chars)")
    parser.add_argument("--description", default=None, help="Override description")
    parser.add_argument(
        "--privacy",
        choices=("private", "unlisted", "public"),
        default="private",
        help="Upload visibility (default: private while testing)",
    )
    parser.add_argument(
        "--category-id",
        default="22",
        help="YouTube category ID (22=People & Blogs). See YouTube API category list.",
    )
    parser.add_argument(
        "--token",
        type=Path,
        default=None,
        help="OAuth token path (overrides topic/env). If omitted with --from-run, uses topic youtube_token_file / YOUTUBE_TOKEN_* / scripts/token.json",
    )
    parser.add_argument("--chunk-mb", type=int, default=8, help="Resumable upload chunk size (MB)")
    parser.add_argument(
        "--no-publish-json",
        action="store_true",
        help="Do not write publish.json (only applies with --from-run)",
    )
    args = parser.parse_args()

    video = args.video if args.video.is_absolute() else ROOT / args.video
    if not video.is_file():
        print(f"Video not found: {video}", file=sys.stderr)
        return 1

    run_dir: Path | None = None
    topic_data: dict | None = None
    if args.from_run:
        run_dir = args.from_run if args.from_run.is_absolute() else ROOT / args.from_run
        if not (run_dir / "script.json").is_file():
            print(f"--from-run missing script.json: {run_dir}", file=sys.stderr)
            return 1
        topic_data = json.loads((run_dir / "topic.json").read_text(encoding="utf-8"))
        t_title, t_desc, t_tags = _metadata_from_run(run_dir)
        title = args.title or t_title
        description = args.description or t_desc
        tags = t_tags
    else:
        title = args.title or video.stem[:100]
        description = args.description or "#Shorts"
        tags = []

    if args.token is not None:
        token_path = args.token if args.token.is_absolute() else (SCRIPTS / args.token)
        token_path = token_path.resolve()
        if not token_path.is_file():
            token_path = Path(args.token).expanduser().resolve()
    elif topic_data is not None:
        token_path = resolve_youtube_token_path(topic_data, ROOT, SCRIPTS)
    else:
        token_path = DEFAULT_TOKEN

    if not token_path.is_file():
        print(
            f"OAuth token not found: {token_path}\n"
            "  Create it: python scripts/youtube_oauth_setup.py\n"
            "  Or set youtube_token_file on the topic / YOUTUBE_TOKEN in .env",
            file=sys.stderr,
        )
        return 1

    print(f"Uploading: {video.name}")
    print(f"OAuth token: {token_path}")
    print(f"Title: {title}")
    print(f"Privacy: {args.privacy}")
    try:
        vid, youtube = upload_video(
            video,
            title=title,
            description=description,
            tags=tags,
            privacy=args.privacy,
            category_id=args.category_id,
            token_path=token_path,
            chunk_mb=args.chunk_mb,
        )
    except HttpError as e:
        if _is_youtube_signup_required(e):
            print(
                "This Google account has not finished YouTube setup (API: youtubeSignupRequired).\n\n"
                "Fix:\n"
                "  1. In a browser, sign in with the **same Google account** you used for OAuth.\n"
                "  2. Open https://www.youtube.com and complete any prompt to **create a channel**\n"
                "     (accept Terms of Service, choose a channel name).\n"
                "  3. Confirm you can open YouTube Studio: https://studio.youtube.com\n"
                "  4. Run this upload again (no need to redo OAuth unless you switch accounts).\n",
                file=sys.stderr,
            )
        print(f"YouTube API error: {e}", file=sys.stderr)
        return 1
    except SystemExit:
        raise
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    url = f"https://www.youtube.com/watch?v={vid}"
    print(f"Done. Video ID: {vid}")
    print(f"URL: {url}")

    maybe_set_thumbnail(youtube, vid, run_dir, video)

    if run_dir is not None and not args.no_publish_json:
        ch = topic_data.get("youtube_channel_label") if topic_data else None
        ch = ch if isinstance(ch, str) and ch.strip() else None
        _write_publish_json(
            run_dir,
            video_id=vid,
            privacy=args.privacy,
            title=title,
            channel_label=ch,
            token_basename=token_path.name,
        )

    if args.privacy != "public":
        print(
            "\nReminder: video is not public. When you are ready to go live:\n"
            "  • YouTube Studio → Content → this video → Visibility → Public, or\n"
            f"  • python scripts/youtube_set_privacy.py {vid} --privacy public\n"
            "  • Or re-upload with: python scripts/upload_youtube_short.py … --privacy public\n"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
