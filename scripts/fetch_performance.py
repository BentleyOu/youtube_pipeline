#!/usr/bin/env python3
"""Pull view counts for every uploaded Short into output/performance.json.

Reads the video ids from output/runs/*/publish.json and asks the YouTube Data
API for statistics, using the same token.json as uploads (no new sign-in).
generate_topic_ideas.py reads the result and tells Claude which topics did
well and which didn't.

  python scripts/fetch_performance.py
  python scripts/fetch_performance.py --token scripts/token.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from googleapiclient.discovery import build  # noqa: E402

from pipeline_core.performance import PERFORMANCE_PATH  # noqa: E402
from pipeline_core.youtube_auth import load_credentials  # noqa: E402


def _published_runs() -> list[dict]:
    out = []
    for pub in sorted((ROOT / "output" / "runs").glob("*/publish.json")):
        try:
            rec = json.loads(pub.read_text())
        except ValueError:
            continue
        if rec.get("video_id"):
            topic = {}
            try:
                topic = json.loads((pub.parent / "topic.json").read_text())
            except (OSError, ValueError):
                pass
            out.append({
                "video_id": rec["video_id"],
                "run": pub.parent.name,
                "title": rec.get("title") or topic.get("title", ""),
                "series": topic.get("series"),
                "category": topic.get("category"),
                "uploaded_at": rec.get("uploaded_at"),
            })
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--token", type=Path, default=ROOT / "scripts" / "token.json")
    args = ap.parse_args()

    runs = _published_runs()
    if not runs:
        print("No uploaded runs found (output/runs/*/publish.json).")
        return 0
    youtube = build("youtube", "v3", credentials=load_credentials(args.token), cache_discovery=False)
    stats: dict[str, dict] = {}
    for i in range(0, len(runs), 50):
        ids = ",".join(r["video_id"] for r in runs[i:i + 50])
        resp = youtube.videos().list(part="statistics,status", id=ids).execute()
        for item in resp.get("items", []):
            stats[item["id"]] = {**item.get("statistics", {}), "privacy": item.get("status", {}).get("privacyStatus")}
    rows = []
    for r in runs:
        s = stats.get(r["video_id"])
        if not s:
            continue  # deleted or not visible to this account
        rows.append({**r, "privacy": s.get("privacy"), "views": int(s.get("viewCount", 0)),
                     "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0))})
    PERFORMANCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PERFORMANCE_PATH.write_text(json.dumps({
        "fetched_at": datetime.now(timezone.utc).isoformat(), "videos": rows,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {PERFORMANCE_PATH} ({len(rows)} videos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
