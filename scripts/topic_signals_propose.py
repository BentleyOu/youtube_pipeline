#!/usr/bin/env python3
"""
FRED + RSS topic proposal (FR-17 spike).

**Single topic (legacy):** first new FRED series wins, else newest new RSS head — one JSON.

**Claude ranking (``--claude-pick N``):** collect *all* new FRED rows, RSS backlog items, optional **NewsAPI** headlines, and optional **evergreen** gap-fill when the live pool is thin; then
send summaries to Claude, get up to **N** diverse picks plus a **selection_summary**
(why these topics fit *today*, virality vs accuracy, what was deprioritized). With
``--out-dir``, writes ``signal_<UTC>_selection.json`` (rationale + pick metadata) and
``signal_<UTC>_{00,01,…}.json`` topic files, then advances state for the **whole**
candidate window (items not picked are skipped until you manually queue them).

1. ``--bootstrap`` — record FRED/RSS high-water marks (no topics).
2. ``--claude-pick 3 --out-dir topics/episodes/`` — ranked batch (needs ``ANTHROPIC_API_KEY``).
3. Without ``--claude-pick`` — original single-topic ``--print-json`` / ``--out``.

Requires ``FRED_API_KEY`` in ``.env`` when ``fred_series`` is non-empty.

Usage:
  cd pipeline && source .venv/bin/activate
  cp topics/topic_signals.example.json topics/topic_signals.json
  python scripts/topic_signals_propose.py --config topics/topic_signals.json --bootstrap
  python scripts/topic_signals_propose.py --config topics/topic_signals.json --claude-pick 3 --out-dir topics/episodes/
  # If FRED is already caught up and RSS is quiet, use --allow-stale-fred for a demo pick.
  python scripts/topic_signals_propose.py --config topics/topic_signals.json --print-json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env", override=True)

from pipeline_core.topic_signals.propose import (  # noqa: E402
    apply_batch_state,
    apply_proposal_state,
    bootstrap_state,
    load_signals_config,
    propose_topic_payload,
    topics_from_claude_picks,
)
from pipeline_core.topic_signals.state import SignalState, default_state_path  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Propose topic JSON from FRED/RSS; optional Claude batch ranking",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "topics" / "topic_signals.json",
        help="Path to topic_signals JSON (default: topics/topic_signals.json)",
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=None,
        help="State file (default: data/topic_signals_state.json under repo root)",
    )
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="Initialize state from current FRED/RSS heads; no topic output",
    )
    parser.add_argument(
        "--claude-pick",
        type=int,
        default=0,
        metavar="N",
        help="Ask Claude to pick up to N topics from all new FRED+RSS candidates (0=off)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="With --claude-pick: write signal_*.json files here",
    )
    parser.add_argument(
        "--allow-stale-fred",
        action="store_true",
        help="With --claude-pick: include latest FRED print per series even if state already has that date (demos; RSS rules unchanged)",
    )
    parser.add_argument(
        "--print-json",
        action="store_true",
        help="Print JSON (single topic; with --claude-pick: object with selection_summary, topics, picks)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Write a single topic JSON here (legacy mode; not with --claude-pick)",
    )
    args = parser.parse_args()

    if args.claude_pick > 0 and args.out is not None:
        print("Use --out-dir with --claude-pick, not --out", file=sys.stderr)
        return 1
    if args.claude_pick > 0 and not args.print_json and args.out_dir is None:
        print("With --claude-pick, pass --out-dir to write files and/or --print-json", file=sys.stderr)
        return 1

    cfg_path = args.config if args.config.is_absolute() else ROOT / args.config
    if not cfg_path.is_file():
        print(f"Config not found: {cfg_path}", file=sys.stderr)
        print("  cp topics/topic_signals.example.json topics/topic_signals.json", file=sys.stderr)
        return 1

    cfg = load_signals_config(cfg_path)
    state_path = args.state if args.state is not None else default_state_path(ROOT)
    if not state_path.is_absolute():
        state_path = ROOT / state_path
    state = SignalState.load(state_path)

    fred_key = (os.environ.get("FRED_API_KEY") or "").strip()
    has_fred = bool(cfg.get("fred_series"))

    if args.bootstrap:
        if has_fred and not fred_key:
            print("FRED_API_KEY is required when fred_series is set in config.", file=sys.stderr)
            return 1
        lines = bootstrap_state(cfg, state, fred_api_key=fred_key or "dummy")
        for ln in lines:
            print(ln)
        print(f"State saved: {state_path}")
        return 0

    if has_fred and not fred_key:
        print("FRED_API_KEY is required when fred_series is set in config.", file=sys.stderr)
        return 1

    if args.claude_pick > 0:
        try:
            topics, f_bump, r_bump, selection_summary, picks_meta = topics_from_claude_picks(
                cfg,
                state,
                fred_api_key=fred_key or "dummy",
                max_picks=min(args.claude_pick, 10),
                allow_stale_fred=args.allow_stale_fred,
            )
        except Exception as e:
            print(f"Claude pick failed: {e}", file=sys.stderr)
            return 1

        if not topics:
            print("No topics produced (empty candidate pool or Claude returned no picks).", flush=True)
            if not selection_summary.strip():
                print(
                    "Candidate pool was empty: FRED only adds rows when the latest observation date "
                    "is newer than state; RSS only adds items newer than each feed's last_entry_id. "
                    "Wait for releases, or use --allow-stale-fred to re-pick from latest FRED prints anyway.",
                    file=sys.stderr,
                )
            if selection_summary.strip():
                print("\n--- selection_summary (from model) ---\n", flush=True)
                print(selection_summary.strip(), flush=True)
            return 2

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        claude_payload = {
            "selection_summary": selection_summary,
            "topics": topics,
            "picks": picks_meta,
        }
        if args.print_json:
            print(json.dumps(claude_payload, indent=2) + "\n", end="")

        if args.out_dir:
            out_dir = args.out_dir if args.out_dir.is_absolute() else ROOT / args.out_dir
            out_dir.mkdir(parents=True, exist_ok=True)
            gen_at = datetime.now(timezone.utc).isoformat()
            sel_path = out_dir / f"signal_{stamp}_selection.json"
            sel_path.write_text(
                json.dumps(
                    {
                        "generated_at": gen_at,
                        "selection_summary": selection_summary,
                        "picks": picks_meta,
                        "topic_count": len(topics),
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            print(f"Wrote {sel_path}", flush=True)
            for i, t in enumerate(topics):
                path = out_dir / f"signal_{stamp}_{i:02}.json"
                path.write_text(json.dumps(t, indent=2) + "\n", encoding="utf-8")
                print(f"Wrote {path}", flush=True)
            apply_batch_state(state, fred_dates=f_bump, rss_heads=r_bump)
            print(f"State updated: {state_path}", flush=True)
        return 0

    prop = propose_topic_payload(cfg, state, fred_api_key=fred_key or "dummy")
    print(f"source={prop.source} detail={prop.detail}", flush=True)

    if prop.topic is None:
        return 2

    text = json.dumps(prop.topic, indent=2) + "\n"
    if args.print_json:
        print(text, end="")

    if args.out:
        out = args.out if args.out.is_absolute() else ROOT / args.out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        apply_proposal_state(state, prop)
        print(f"Wrote {out}", flush=True)
        return 0

    if not args.print_json:
        print("No action: pass --print-json and/or --out, or use --claude-pick", file=sys.stderr)
        return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
