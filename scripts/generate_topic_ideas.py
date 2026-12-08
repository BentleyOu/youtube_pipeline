#!/usr/bin/env python3
"""
Use Claude to generate N evergreen finance topic JSON files and append dated rows to ``topics/queue.json``.

Does not run the video pipeline. See ``docs/EVERGREEN_QUEUE.md``.

Examples:
  cd pipeline && source .venv/bin/activate
  python scripts/generate_topic_ideas.py --count 10 --dry-run
  python scripts/generate_topic_ideas.py --count 10 --start-date 2026-04-15
  python scripts/generate_topic_ideas.py --count 5 --template topics/topic.example.json --extra-instructions "Focus on first-time investors."
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
PACIFIC = ZoneInfo("America/Los_Angeles")

load_dotenv(ROOT / ".env", override=True)
sys.path.insert(0, str(ROOT))

from pipeline_core.topic_ideas_claude import generate_topic_idea_specs  # noqa: E402
from pipeline_core.performance import performance_notes  # noqa: E402
from pipeline_core.topic_queue import append_queue_schedule_rows  # noqa: E402


def _norm_title(s: str) -> str:
    s = (s or "").strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s


_STOP = {
    "the",
    "a",
    "an",
    "and",
    "or",
    "to",
    "of",
    "for",
    "in",
    "on",
    "your",
    "you",
    "is",
    "are",
    "that",
    "this",
    "with",
    "why",
    "how",
}


def _concept_tokens(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+", (text or "").lower())
    return [t for t in toks if len(t) > 2 and t not in _STOP]


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    if union == 0:
        return 0.0
    return inter / union


def _bigrams(xs: list[str]) -> set[str]:
    if len(xs) < 2:
        return set()
    return {f"{xs[i]}::{xs[i+1]}" for i in range(len(xs) - 1)}


def _concept_similarity(a_text: str, b_text: str) -> float:
    a = _concept_tokens(a_text)
    b = _concept_tokens(b_text)
    a_set, b_set = set(a), set(b)
    uni = _jaccard(a_set, b_set)
    bi = _jaccard(_bigrams(a), _bigrams(b))
    return max(uni, bi)


def _slug(title: str, idx: int) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", title.lower())[:40].strip("_")
    return s or f"idea_{idx:02d}"


def _pacific_today() -> date:
    return datetime.now(PACIFIC).date()


def _merge_topic(template: dict, spec: dict) -> dict:
    out = copy.deepcopy(template)
    out["title"] = str(spec["title"]).strip()[:500]
    notes = str(spec.get("notes") or "").strip()
    if notes:
        out["notes"] = notes
    return out


def _existing_titles(out_dir: Path) -> set[str]:
    out: set[str] = set()
    if not out_dir.is_dir():
        return out
    for p in out_dir.glob("*.json"):
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(raw, dict):
            t = _norm_title(str(raw.get("title") or ""))
            if t:
                out.add(t)
    return out


def _existing_idea_rows(out_dir: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    if not out_dir.is_dir():
        return rows
    for p in out_dir.glob("*.json"):
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(raw, dict):
            continue
        title = str(raw.get("title") or "").strip()
        notes = str(raw.get("notes") or "").strip()
        if not title:
            continue
        rows.append({"title": title, "notes": notes})
    return rows


def _unique_path(base: Path) -> Path:
    if not base.exists():
        return base
    stem = base.stem
    suffix = base.suffix
    i = 2
    while True:
        cand = base.with_name(f"{stem}_{i:02d}{suffix}")
        if not cand.exists():
            return cand
        i += 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate evergreen topic JSON files with Claude and append to queue.json",
    )
    parser.add_argument("--count", type=int, default=10, metavar="N", help="Number of topics (default: 10, max 30)")
    parser.add_argument(
        "--start-date",
        type=str,
        default=None,
        metavar="YYYY-MM-DD",
        help="First queue row date in Pacific (default: Pacific today)",
    )
    parser.add_argument(
        "--template",
        type=Path,
        default=ROOT / "topics" / "topic.example.json",
        help="Base topic JSON merged with each Claude idea (default: topics/topic.example.json)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "topics" / "ideas",
        help="Directory for written topic files (default: topics/ideas)",
    )
    parser.add_argument(
        "--queue",
        type=Path,
        default=ROOT / "topics" / "queue.json",
        help="Queue file to append (default: topics/queue.json)",
    )
    parser.add_argument(
        "--extra-instructions",
        type=str,
        default="",
        help="Extra operator instructions passed to Claude",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not call Claude or write files; print planned paths and queue rows",
    )
    parser.add_argument(
        "--allow-duplicates",
        action="store_true",
        help="Allow duplicate idea titles (default: skip titles already present in topics/ideas)",
    )
    parser.add_argument(
        "--concept-similarity-threshold",
        type=float,
        default=0.62,
        help=(
            "Skip ideas too similar in concept to existing topics/ideas "
            "(0..1, default: 0.62; lower = stricter dedupe)"
        ),
    )
    args = parser.parse_args()

    n = max(1, min(int(args.count), 30))
    template_path = args.template if args.template.is_absolute() else ROOT / args.template
    template_path = template_path.resolve()
    if not template_path.is_file():
        print(f"Template not found: {template_path}", file=sys.stderr)
        return 1

    template = json.loads(template_path.read_text(encoding="utf-8"))
    if not isinstance(template, dict):
        print("Template must be a JSON object.", file=sys.stderr)
        return 1

    if args.start_date:
        start = date.fromisoformat(args.start_date.strip()[:10])
    else:
        start = _pacific_today()

    out_dir = args.out_dir if args.out_dir.is_absolute() else ROOT / args.out_dir
    out_dir = out_dir.resolve()
    queue_path = args.queue if args.queue.is_absolute() else ROOT / args.queue
    queue_path = queue_path.resolve()

    stamp = datetime.now(PACIFIC).strftime("%Y%m%d")

    if args.dry_run:
        print(f"[dry-run] Would call Claude for {n} topic specs.", flush=True)
        print(
            f"[dry-run] Files under {out_dir}/ (each name is idea_{stamp}_NN_<title_slug>.json):",
            flush=True,
        )
        for i in range(n):
            print(f"  idea_{stamp}_{i + 1:02d}_<slug>.json", flush=True)
        print(f"[dry-run] Would append {n} queue rows starting {start.isoformat()}:", flush=True)
        for i in range(n):
            d = start + timedelta(days=i)
            rel = out_dir.relative_to(ROOT) / f"idea_{stamp}_{i + 1:02d}.json"
            print(f"  date={d.isoformat()}  topic={rel.as_posix()}  label=auto …", flush=True)
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    seen_titles = _existing_titles(out_dir)
    existing_rows = _existing_idea_rows(out_dir)
    avoid_examples = [r["title"] for r in existing_rows[-20:]]
    threshold = max(0.0, min(float(args.concept_similarity_threshold), 1.0))

    extra = args.extra_instructions or ""
    perf = performance_notes()  # from scripts/fetch_performance.py, if it has been run
    if perf:
        extra = f"{extra}\n\n{perf}".strip()
        print("Using output/performance.json to steer ideas.", flush=True)
    specs = generate_topic_idea_specs(
        count=n,
        extra_instructions=extra,
        avoid_examples=avoid_examples,
    )

    new_rows: list[dict[str, Any]] = []
    used_norm_in_batch: set[str] = set()
    used_concepts_in_batch: list[str] = []
    kept = 0
    skipped = 0
    for i, spec in enumerate(specs):
        title_raw = str(spec.get("title") or "").strip()
        title_norm = _norm_title(title_raw)
        notes_raw = str(spec.get("notes") or "").strip()
        concept_text = f"{title_raw}\n{notes_raw}"
        if not args.allow_duplicates:
            if title_norm in seen_titles or title_norm in used_norm_in_batch:
                skipped += 1
                print(f"Skipped duplicate title: {title_raw}", flush=True)
                continue
            too_close = False
            for row in existing_rows:
                sc = _concept_similarity(concept_text, f"{row['title']}\n{row['notes']}")
                if sc >= threshold:
                    too_close = True
                    print(
                        f"Skipped similar concept ({sc:.2f} >= {threshold:.2f}): {title_raw}",
                        flush=True,
                    )
                    break
            if too_close:
                skipped += 1
                continue
            for prev in used_concepts_in_batch:
                sc = _concept_similarity(concept_text, prev)
                if sc >= threshold:
                    too_close = True
                    print(
                        f"Skipped in-batch similar concept ({sc:.2f} >= {threshold:.2f}): {title_raw}",
                        flush=True,
                    )
                    break
            if too_close:
                skipped += 1
                continue
        merged = _merge_topic(template, spec)
        slug = _slug(title_raw, i + 1)
        fname = f"idea_{stamp}_{i + 1:02d}_{slug}.json"
        fpath = _unique_path(out_dir / fname)
        fpath.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {fpath.relative_to(ROOT)}", flush=True)
        d = start + timedelta(days=kept)
        rel = fpath.relative_to(ROOT).as_posix()
        title_short = title_raw[:60]
        new_rows.append(
            {
                "date": d.isoformat(),
                "topic": rel,
                "label": f"auto idea {title_short}",
            }
        )
        kept += 1
        if title_norm:
            seen_titles.add(title_norm)
            used_norm_in_batch.add(title_norm)
        used_concepts_in_batch.append(concept_text)
        existing_rows.append({"title": title_raw, "notes": notes_raw})

    if skipped:
        print(f"Skipped {skipped} duplicate idea(s).", flush=True)
    if not new_rows:
        print("No new unique ideas to append.", flush=True)
        return 0
    append_queue_schedule_rows(queue_path, new_rows=new_rows)
    print(f"Appended {len(new_rows)} row(s) to {queue_path.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
