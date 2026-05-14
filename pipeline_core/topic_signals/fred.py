from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

FRED_OBS_URL = "https://api.stlouisfed.org/fred/series/observations"


@dataclass
class FredLatest:
    series_id: str
    obs_date: str
    value: str
    realtime_start: str | None


def fetch_latest_observation(series_id: str, api_key: str, *, limit: int = 2) -> list[FredLatest]:
    """Return newest observations first (FRED sort_order=desc)."""
    r = requests.get(
        FRED_OBS_URL,
        params={
            "series_id": series_id,
            "api_key": api_key,
            "file_type": "json",
            "sort_order": "desc",
            "limit": limit,
        },
        timeout=60,
    )
    r.raise_for_status()
    data = r.json()
    obs = data.get("observations") or []
    out: list[FredLatest] = []
    for row in obs:
        if not isinstance(row, dict):
            continue
        d = str(row.get("date") or "").strip()
        v = row.get("value")
        if not d or v in (None, ".", ""):
            continue
        rs = row.get("realtime_start")
        out.append(
            FredLatest(
                series_id=series_id,
                obs_date=d,
                value=str(v),
                realtime_start=str(rs) if rs else None,
            )
        )
    return out


def is_new_fred_release(
    latest: FredLatest,
    *,
    last_stored_date: str | None,
) -> bool:
    """True if this observation date is newer than what we have stored (YYYY-MM-DD compare)."""
    if last_stored_date is None:
        return False
    return latest.obs_date > last_stored_date


