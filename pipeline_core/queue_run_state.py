"""Track which queue topics have finished a successful pipeline run (for batch daily runs)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def default_ledger_path(root: Path) -> Path:
    return (root / "data" / "queue_run_state.json").resolve()


def _topic_rel_key(root: Path, topic_path: Path) -> str:
    root_r = root.resolve()
    p = topic_path.resolve()
    try:
        return p.relative_to(root_r).as_posix()
    except ValueError:
        return p.as_posix()


def topic_rel_key(root: Path, topic_path: Path) -> str:
    """Repo-relative POSIX path used in the completion ledger."""
    return _topic_rel_key(root, topic_path)


def _run_dir_rel_key(root: Path, run_dir: Path) -> str:
    return _topic_rel_key(root, run_dir)


def load_ledger(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"completed": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {"completed": []}
    comp = data.get("completed")
    if not isinstance(comp, list):
        data["completed"] = []
    return data


def save_ledger(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def has_final_mp4(ledger_path: Path, root: Path, topic_path: Path) -> bool:
    """
    True if the ledger records a successful run for this topic file and ``final.mp4``
    still exists under that ``run_dir`` (global per topic path, any ledger ``date``).
    """
    want = _topic_rel_key(root, topic_path)
    root_r = root.resolve()
    for row in load_ledger(ledger_path).get("completed", []):
        if not isinstance(row, dict):
            continue
        if row.get("topic") != want:
            continue
        if row.get("ok") is False:
            continue
        rel_run = row.get("run_dir")
        if not isinstance(rel_run, str) or not rel_run.strip():
            continue
        run_abs = (root_r / rel_run).resolve()
        if (run_abs / "final.mp4").is_file():
            return True
    return False


def is_topic_completed(
    ledger_path: Path,
    root: Path,
    *,
    day_iso: str,
    topic_path: Path,
) -> bool:
    """True if we have a successful completion row for this calendar day and topic file."""
    key = _topic_rel_key(root, topic_path)
    for row in load_ledger(ledger_path).get("completed", []):
        if not isinstance(row, dict):
            continue
        if row.get("date") != day_iso:
            continue
        if row.get("topic") != key:
            continue
        if row.get("ok") is False:
            continue
        return True
    return False


def record_successful_run(
    ledger_path: Path,
    root: Path,
    *,
    day_iso: str,
    topic_path: Path,
    run_dir: Path,
    queue_row_date: str | None = None,
) -> None:
    """Append a completion record (read / merge / write)."""
    data = load_ledger(ledger_path)
    comp = data.setdefault("completed", [])
    if not isinstance(comp, list):
        data["completed"] = []
        comp = data["completed"]
    entry: dict[str, Any] = {
        "date": day_iso,
        "topic": _topic_rel_key(root, topic_path),
        "run_dir": _run_dir_rel_key(root, run_dir),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "ok": True,
    }
    if queue_row_date:
        entry["queue_row_date"] = queue_row_date
    comp.append(entry)
    save_ledger(ledger_path, data)


def parse_run_dir_from_output(text: str) -> Path | None:
    """Parse ``PIPELINE_RUN_DIR=...`` from captured script stdout."""
    for line in (text or "").splitlines():
        line = line.strip()
        if line.startswith("PIPELINE_RUN_DIR="):
            raw = line[len("PIPELINE_RUN_DIR=") :].strip()
            if raw:
                return Path(raw)
    return None
