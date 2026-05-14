"""Shared YouTube Data API v3 OAuth scopes and credential loading.

**Daily automation:** you do not re-authenticate every day. ``load_credentials`` refreshes
short-lived access tokens using the **refresh_token** stored in ``token.json`` and writes
the file back. Re-run ``youtube_oauth_setup.py`` only when Google returns ``invalid_grant``
(revoked/expired refresh token) or you rotate credentials.

**Production:** publish the OAuth consent screen (or keep Testing with all upload accounts
listed as test users); enable YouTube Data API v3; use a stable absolute path to
``token.json`` in cron/launchd; ``chmod 600`` on token and ``.env``.
"""

from __future__ import annotations

from pathlib import Path

from filelock import FileLock
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

# Upload (videos.insert) + update privacy (videos.update).
# We use ``youtube`` (not ``youtube.upload`` alone) so ``videos.update`` works.
# Note: ``youtube.force-ssl`` sometimes yields invalid_scope for Desktop OAuth clients;
# ``https://www.googleapis.com/auth/youtube`` is the stable choice in those cases.
# Re-run youtube_oauth_setup.py after changing scopes.
SCOPES = ["https://www.googleapis.com/auth/youtube"]


def load_credentials(token_path: Path) -> Credentials:
    """Load and (if needed) refresh OAuth credentials from *token_path*.

    A ``FileLock`` serialises concurrent refreshes so parallel pipeline runs
    cannot race on the same token file (``invalid_grant`` / token-conflict bug).
    The lock is acquired before the first read so the second waiter always sees
    the freshly-written token and skips the redundant refresh.
    """
    if not token_path.is_file():
        raise SystemExit(f"Missing {token_path}. Run: python scripts/youtube_oauth_setup.py")

    lock_path = token_path.with_suffix(".lock")
    with FileLock(str(lock_path), timeout=60):
        # Re-read inside the lock — another process may have already refreshed.
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        if not creds.valid:
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                token_path.write_text(creds.to_json(), encoding="utf-8")
            else:
                raise SystemExit(
                    "Token expired or invalid; run youtube_oauth_setup.py again to re-authorize."
                )
    return creds
