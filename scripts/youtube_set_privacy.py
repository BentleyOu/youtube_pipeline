#!/usr/bin/env python3
"""
Change privacy on an existing YouTube video (videos.update). No re-upload.

Requires OAuth token from youtube_oauth_setup.py (``https://www.googleapis.com/auth/youtube`` scope).
If you see 403 insufficient permissions, run youtube_oauth_setup.py again to re-consent.

Usage:
  python scripts/youtube_set_privacy.py dQw4w9WgXcQ --privacy public
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from pipeline_core.youtube_auth import load_credentials

DEFAULT_TOKEN = SCRIPTS / "token.json"


def _is_youtube_signup_required(e: HttpError) -> bool:
    for d in getattr(e, "error_details", None) or []:
        if isinstance(d, dict) and d.get("reason") == "youtubeSignupRequired":
            return True
    return "youtubeSignupRequired" in str(e)


def main() -> int:
    parser = argparse.ArgumentParser(description="Set YouTube video privacy status via API")
    parser.add_argument("video_id", help="Video ID from the watch URL or publish.json")
    parser.add_argument(
        "--privacy",
        choices=("private", "unlisted", "public"),
        required=True,
    )
    parser.add_argument(
        "--token",
        type=Path,
        default=DEFAULT_TOKEN,
        help="Path to token.json",
    )
    args = parser.parse_args()

    token_path = args.token if args.token.is_absolute() else (SCRIPTS / args.token).resolve()
    if not token_path.is_file():
        token_path = Path(args.token).expanduser().resolve()

    try:
        creds = load_credentials(token_path)
        youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
        youtube.videos().update(
            part="status",
            body={
                "id": args.video_id,
                "status": {"privacyStatus": args.privacy},
            },
        ).execute()
    except HttpError as e:
        if _is_youtube_signup_required(e):
            print(
                "YouTube channel not fully set up for this account (youtubeSignupRequired).\n"
                "Open https://www.youtube.com and finish channel creation, then retry.\n",
                file=sys.stderr,
            )
        if getattr(e, "resp", None) is not None and e.resp.status == 403:
            print(
                "403: token may lack permission to update videos.\n"
                "Run: python scripts/youtube_oauth_setup.py\n"
                "and sign in again (scopes include manage/upload).\n",
                file=sys.stderr,
            )
        print(f"YouTube API error: {e}", file=sys.stderr)
        return 1
    except SystemExit:
        raise
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(f"Updated video {args.video_id} → privacyStatus={args.privacy}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
