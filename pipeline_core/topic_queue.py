"""Dated topic queue for daily automation (list JSON → topic file path for a given day).

Used by ``scripts/run_daily.py``. For operator semantics (manual topic path vs queue by date),
see PLAN.md §11.1.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from pipeline_core.queue_run_state import has_final_mp4

_QUEUE_KEYS_DATE = ("date", "day")
_QUEUE_KEYS_TOPIC = ("topic", "file", "topic_file")


def _as_date(s: str) -> date:
    return date.fromisoformat(s.strip()[:10])


def load_schedule_entries(queue_path: Path) -> list[dict[str, Any]]:
    raw = json.loads(queue_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "schedule" in raw:
        raw = raw["schedule"]
    if not isinstance(raw, list):
        raise ValueError(
            f"Queue file must be a JSON array or an object with 'schedule': {queue_path}"
        )
    return [e for e in raw if isinstance(e, dict)]


def topic_paths_for_date(
    queue_path: Path,
    *,
    root: Path,
    on_day: date | None = None,
) -> list[Path]:
    """
    Return absolute paths to **all** topic JSON rows scheduled for ``on_day`` (default: today).

    Order follows the queue file. Duplicate topic paths (same resolved file) appear once.
    Each matching row must include a date field (``date`` or ``day``) and a topic path
    (``topic``, ``file``, or ``topic_file``).
    """
    day = on_day or date.today()
    want = day.isoformat()
    entries = load_schedule_entries(queue_path)
    out: list[Path] = []
    seen: set[str] = set()
    for row in entries:
        raw_d = None
        for k in _QUEUE_KEYS_DATE:
            if k in row and row[k] is not None:
                raw_d = row[k]
                break
        if raw_d is None:
            continue
        if isinstance(raw_d, str):
            try:
                d = _as_date(raw_d)
            except ValueError:
                continue
        else:
            continue
        if d.isoformat() != want:
            continue
        rel = None
        for k in _QUEUE_KEYS_TOPIC:
            if k in row and row[k]:
                rel = row[k]
                break
        if rel is None:
            raise ValueError(
                f"Queue entry for {want} in {queue_path} must set one of: {_QUEUE_KEYS_TOPIC}"
            )
        p = Path(str(rel).strip())
        if not p.is_absolute():
            p = (root / p).resolve()
        else:
            p = p.resolve()
        if not p.is_file():
            raise FileNotFoundError(f"No topic file for {want}: {p}")
        key = str(p.resolve())
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    if not out:
        raise LookupError(f"No queue entry for date {want} in {queue_path}")
    return out


def topic_path_for_date(
    queue_path: Path,
    *,
    root: Path,
    on_day: date | None = None,
) -> Path:
    """
    Return the absolute path to the **first** topic JSON for ``on_day`` (default: today).

    Same row rules as ``topic_paths_for_date``; use that function to run every topic
    scheduled for the same calendar day.
    """
    return topic_paths_for_date(queue_path, root=root, on_day=on_day)[0]


def parse_cli_date(s: str) -> date:
    return _as_date(s)


def row_scheduled_date(row: dict[str, Any]) -> date | None:
    raw_d = None
    for k in _QUEUE_KEYS_DATE:
        if k in row and row[k] is not None:
            raw_d = row[k]
            break
    if raw_d is None or not isinstance(raw_d, str):
        return None
    try:
        return _as_date(raw_d)
    except ValueError:
        return None


def _row_topic_rel(row: dict[str, Any]) -> str | None:
    for k in _QUEUE_KEYS_TOPIC:
        if k in row and row[k]:
            return str(row[k]).strip()
    return None


def iter_schedule_in_order(
    queue_path: Path,
    *,
    root: Path,
) -> list[tuple[dict[str, Any], Path]]:
    """
    All queue rows with a parseable ``date``/``day`` and a topic path, in file order.

    Resolves topic paths against ``root``. Rows with missing/invalid date or topic keys
    are skipped. Emits a one-line warning if the same topic path appears more than once.
    """
    entries = load_schedule_entries(queue_path)
    out: list[tuple[dict[str, Any], Path]] = []
    seen_topic: set[str] = set()
    for row in entries:
        d = row_scheduled_date(row)
        if d is None:
            continue
        rel = _row_topic_rel(row)
        if not rel:
            continue
        p = Path(rel)
        if not p.is_absolute():
            p = (root / p).resolve()
        else:
            p = p.resolve()
        key = str(p)
        if key in seen_topic:
            print(
                f"Warning: duplicate topic path in queue (same file twice): {p}",
                file=sys.stderr,
            )
        seen_topic.add(key)
        out.append((row, p))
    return out


def eligible_pending_rows(
    queue_path: Path,
    *,
    root: Path,
    pacific_day: date,
    ledger_path: Path,
    force_rerender: bool = False,
) -> list[tuple[dict[str, Any], Path]]:
    """
    Rows whose scheduled ``date`` is on or before ``pacific_day``, topic file exists,
    and ``has_final_mp4`` is false (unless ``force_rerender``).
    """
    eligible: list[tuple[dict[str, Any], Path]] = []
    for row, p in iter_schedule_in_order(queue_path, root=root):
        d = row_scheduled_date(row)
        assert d is not None
        if d > pacific_day:
            continue
        if not p.is_file():
            continue
        if not force_rerender and has_final_mp4(ledger_path, root, p):
            continue
        eligible.append((row, p))
    return eligible


def append_queue_schedule_rows(
    queue_path: Path,
    *,
    new_rows: list[dict[str, Any]],
) -> None:
    """Append dict rows to ``schedule`` (creates wrapper + file if missing)."""
    if queue_path.is_file():
        raw = json.loads(queue_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("schedule"), list):
            wrapper = raw
            rows = list(raw["schedule"])
        elif isinstance(raw, list):
            wrapper = {"schedule": list(raw)}
            rows = list(raw)
        else:
            wrapper = {"schedule": []}
            rows = []
    else:
        queue_path.parent.mkdir(parents=True, exist_ok=True)
        wrapper = {"schedule": []}
        rows = []
    for r in new_rows:
        if isinstance(r, dict):
            rows.append(r)
    wrapper["schedule"] = rows
    queue_path.write_text(json.dumps(wrapper, indent=2) + "\n", encoding="utf-8")
