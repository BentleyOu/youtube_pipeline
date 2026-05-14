#!/usr/bin/env python3
"""
One-time YouTube OAuth (Desktop app) on Mac.
Places Google OAuth client JSON next to this script or pass --client-secret.

After success, token.json is written — keep it secret (chmod 600).

Requests scope ``https://www.googleapis.com/auth/youtube`` (upload + change privacy on existing videos). If you have an old token or see ``invalid_scope``, delete that token file and run this again.

**Default (single channel):** run ``python scripts/youtube_oauth_setup.py`` — writes ``scripts/token.json`` (see ``--token-out``).

**Multiple channels (optional):** use a separate ``--token-out scripts/other.json`` per channel and set ``youtube_token_file`` on each topic (or ``YOUTUBE_TOKEN`` / ``YOUTUBE_TOKEN_<CATEGORY>`` in ``.env``).

**Production / cron:** authorize once per token file; scheduled jobs reuse ``token.json`` and rely on automatic refresh (see ``pipeline_core/youtube_auth.py``). Use the **same working directory and token path** the job uses (or set ``YOUTUBE_TOKEN`` in ``.env`` to an absolute path). In Google Cloud Console: **YouTube Data API v3** enabled; OAuth consent screen **Published** (recommended) or **Testing** with every uploader account added as a **test user**; Desktop OAuth client JSON as ``client_secret.json``.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline_core.youtube_auth import SCOPES  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="YouTube Desktop OAuth → token.json")
    parser.add_argument(
        "--client-secret",
        type=Path,
        default=None,
        help="Path to Google OAuth Desktop client JSON (from Cloud Console)",
    )
    parser.add_argument(
        "--token-out",
        type=Path,
        default=Path("token.json"),
        help="Where to write credentials. Relative: use scripts/token.json or token.json "
        "(project-root paths like scripts/foo.json are supported; default token.json → under scripts/).",
    )
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    secret = args.client_secret
    if secret is None:
        candidates = sorted(script_dir.glob("client_secret*.json"))
        if len(candidates) == 1:
            secret = candidates[0]
        elif len(candidates) > 1:
            print("Multiple client_secret*.json found; use --client-secret", file=sys.stderr)
            return 1
        else:
            print(
                "No client secret found. Download OAuth Desktop JSON from Google Cloud\n"
                "  APIs & Services → Credentials → OAuth client (Desktop)\n"
                "Save it as client_secret.json in:\n  "
                f"{script_dir}\n"
                "Or pass: --client-secret /path/to/client_secret_....json",
                file=sys.stderr,
            )
            return 1

    if not secret.is_file():
        print(f"File not found: {secret}", file=sys.stderr)
        return 1

    token_out = args.token_out
    if not token_out.is_absolute():
        rel = token_out.as_posix()
        # Avoid scripts/scripts/... when user passes paths like "scripts/token.json" from repo root.
        if rel.startswith("scripts/") or rel == "scripts":
            token_out = (ROOT / token_out).resolve()
        else:
            token_out = (script_dir / token_out).resolve()

    token_out.parent.mkdir(parents=True, exist_ok=True)

    flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
    print("Opening browser for Google sign-in…")
    creds = flow.run_local_server(port=0, prompt="consent")

    token_out.write_text(creds.to_json(), encoding="utf-8")
    try:
        token_out.chmod(0o600)
    except OSError:
        pass

    print(f"Saved: {token_out}")
    print("Use this file with the YouTube Data API on this machine or copy to your VPS (keep private).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
