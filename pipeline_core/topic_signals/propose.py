from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from pipeline_core.topic_signals import claude_rank
from pipeline_core.topic_signals import evergreen_gap
from pipeline_core.topic_signals import fred as fred_mod
from pipeline_core.topic_signals import newsapi_source
from pipeline_core.topic_signals import rss as rss_mod
from pipeline_core.topic_signals.state import SignalState


def _repo_root() -> Path:
    """``pipeline/`` directory (parent of ``pipeline_core``)."""
    return Path(__file__).resolve().parents[2]


DEFAULT_STYLE_NOTES = """Viral Shorts arc - "everything you know is wrong" (works for ANY topic in the title): hook by disrupting a common belief, not by soft setup. Tone: confident, clear, educational; no personalized advice; no telling viewers to buy/sell specific securities. Stay legally safe: general education and typical comparisons only.

Force this pacing inside one continuous full_script (~30s spoken): (1) 0:00-0:03 PATTERN INTERRUPT -- one shocking counter-intuitive line that contradicts what 'everyone knows' about THIS topic; imply a simple visual the editor could show (you may name it in one short phrase). (2) 0:03-0:10 THE CONFLICT -- name the hidden tension (what people think vs what is actually happening) in plain language; END this section on a question or tension, not a statement, to pull the viewer into the insight. (3) 0:10-0:24 THE INSIGHT / 'MATH OR MECHANISM' -- lead with the surprising number or reveal FIRST, then explain; one tight comparison, analogy, or simplified numbers; if you use a formula, say it in spoken English only. (4) 0:24-0:30 THE LOOP + ACTION -- combine one concrete habit with a soft identity/FOMO close that matches script_cta_style.

Output: hook/context/key_insight/cta must align with full_script; no fluff; assume a smart viewer who was about to scroll past."""


def load_signals_config(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Config must be a JSON object: {path}")
    return raw


def _style_notes(cfg: dict[str, Any]) -> str:
    s = cfg.get("default_style_notes")
    if isinstance(s, str) and s.strip():
        return s.strip()
    return DEFAULT_STYLE_NOTES


def _base_topic(cfg: dict[str, Any]) -> dict[str, Any]:
    base = cfg.get("topic_defaults")
    if not isinstance(base, dict):
        base = {}
    out: dict[str, Any] = {
        "title": "",
        "category": "finance",
        "youtube_channel_label": "Finance pipeline",
        "video_source": "pexels",
        "stock_library_auto": True,
        "youtube_token_file": "",
        "elevenlabs_voice_id": "",
        "notes": "",
        "script_target_words": 75,
        "script_cta_style": "standard",
        "script_hook_style": "bold_claim",
        "script_optimize": False,
    }
    for k, v in base.items():
        if k in out or k in ("title", "notes"):
            out[k] = v
    return out


@dataclass
class Proposal:
    source: str
    detail: str
    topic: dict[str, Any] | None
    fred_series_id: str | None
    fred_obs_date: str | None
    rss_feed_url: str | None
    rss_entry_id: str | None


def _fred_row(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    rows = cfg.get("fred_series")
    if not isinstance(rows, list):
        return []
    return [r for r in rows if isinstance(r, dict)]


def _rss_row(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    rows = cfg.get("rss_feeds")
    if not isinstance(rows, list):
        return []
    return [r for r in rows if isinstance(r, dict)]


def propose_topic_payload(
    cfg: dict[str, Any],
    state: SignalState,
    *,
    fred_api_key: str,
) -> Proposal:
    """
    FRED-first: if any watched series has a newer observation date than state, emit that topic.
    Otherwise RSS: pick the newest feed head that differs from stored head (per feed), then
    choose the candidate with max sort_key among feeds that have new heads.
    """
    style = _style_notes(cfg)
    base = _base_topic(cfg)

    # --- FRED (priority) ---
    fred_errors: list[str] = []
    for row in _fred_row(cfg):
        sid = str(row.get("id") or row.get("series_id") or "").strip()
        if not sid:
            continue
        last = state.fred_last_obs_date(sid)
        if last is None:
            continue
        try:
            latest_list = fred_mod.fetch_latest_observation(sid, fred_api_key, limit=1)
        except Exception as e:
            fred_errors.append(f"{sid}: {e}")
            continue
        if not latest_list:
            continue
        latest = latest_list[0]
        if fred_mod.is_new_fred_release(latest, last_stored_date=last):
            label = str(row.get("label") or sid).strip()
            title_t = str(row.get("title_template") or "Fresh data drop: {label}").strip()
            title = title_t.format(label=label, series_id=sid, date=latest.obs_date, value=latest.value)
            fred_url = f"https://fred.stlouisfed.org/series/{sid}"
            notes = (
                f"Signal: FRED series **{sid}** ({label}) latest observation **{latest.obs_date}** = **{latest.value}**.\n"
                f"Chart: {fred_url}\n\n"
                f"{style}"
            )
            t = dict(base)
            t["title"] = title[:500]
            t["notes"] = notes
            return Proposal(
                source="fred",
                detail=f"{sid} @ {latest.obs_date}",
                topic=t,
                fred_series_id=sid,
                fred_obs_date=latest.obs_date,
                rss_feed_url=None,
                rss_entry_id=None,
            )

    # --- RSS fallback ---
    candidates: list[tuple[tuple[int, int, int, int, int], rss_mod.RssItem, str]] = []
    for row in _rss_row(cfg):
        url = str(row.get("url") or row.get("feed") or "").strip()
        if not url:
            continue
        last_id = state.rss_last_entry_id(url)
        if last_id is None:
            continue
        try:
            head = rss_mod.fetch_feed_head(url)
        except Exception:
            continue
        if head is None:
            continue
        if rss_mod.head_is_newer_than_stored(head, last_entry_id=last_id):
            candidates.append((head.sort_key, head, url))

    if not candidates:
        detail = "No new FRED releases vs state and no new RSS heads (bootstrap if needed)."
        if fred_errors:
            detail += " FRED errors: " + "; ".join(fred_errors[:3])
        return Proposal(
            source="none",
            detail=detail,
            topic=None,
            fred_series_id=None,
            fred_obs_date=None,
            rss_feed_url=None,
            rss_entry_id=None,
        )

    candidates.sort(key=lambda x: x[0], reverse=True)
    _, item, feed_url = candidates[0]
    title = str(item.title)[:500]
    notes = (
        f"Signal: RSS **{feed_url}**\n"
        f"Article: {item.title}\n"
        f"Link: {item.link}\n"
    )
    if item.summary:
        notes += f"\nSummary (trimmed): {item.summary[:1200]}\n"
    notes += f"\n{style}"
    t = dict(base)
    t["title"] = title
    t["notes"] = notes
    return Proposal(
        source="rss",
        detail=f"{feed_url} :: {item.entry_id}",
        topic=t,
        fred_series_id=None,
        fred_obs_date=None,
        rss_feed_url=feed_url,
        rss_entry_id=item.entry_id,
    )


def bootstrap_state(
    cfg: dict[str, Any],
    state: SignalState,
    *,
    fred_api_key: str,
) -> list[str]:
    """Set FRED/RSS high-water marks to current heads without emitting a topic. Returns log lines."""
    lines: list[str] = []
    for row in _fred_row(cfg):
        sid = str(row.get("id") or row.get("series_id") or "").strip()
        if not sid:
            continue
        try:
            latest = fred_mod.fetch_latest_observation(sid, fred_api_key, limit=1)
        except Exception as e:
            lines.append(f"FRED {sid}: error {e}")
            continue
        if not latest:
            lines.append(f"FRED {sid}: no observations")
            continue
        d = latest[0].obs_date
        state.set_fred_last(sid, d)
        lines.append(f"FRED {sid}: set last_obs_date={d}")

    for row in _rss_row(cfg):
        url = str(row.get("url") or row.get("feed") or "").strip()
        if not url:
            continue
        try:
            head = rss_mod.fetch_feed_head(url)
        except Exception as e:
            lines.append(f"RSS {url}: error {e}")
            continue
        if head is None:
            lines.append(f"RSS {url}: empty feed")
            continue
        state.set_rss_last(url, head.entry_id)
        lines.append(f"RSS {url}: set last_entry_id={head.entry_id!r}")

    state.save()
    return lines


def apply_proposal_state(state: SignalState, p: Proposal) -> None:
    """Advance high-water marks after writing a topic file for ``p``."""
    if p.source == "fred" and p.fred_series_id and p.fred_obs_date:
        state.set_fred_last(p.fred_series_id, p.fred_obs_date)
    elif p.source == "rss" and p.rss_feed_url and p.rss_entry_id:
        state.set_rss_last(p.rss_feed_url, p.rss_entry_id)
    state.save()


def _fred_sort_key(obs_date: str) -> tuple[int, int, int, int, int]:
    parts = obs_date.split("-")
    if len(parts) == 3:
        try:
            return (int(parts[0]), int(parts[1]), int(parts[2]), 23, 59)
        except ValueError:
            pass
    return (0, 0, 0, 0, 0)


def _ranking_cfg(cfg: dict[str, Any]) -> dict[str, Any]:
    r = cfg.get("claude_ranking")
    return r if isinstance(r, dict) else {}


def collect_all_candidates(
    cfg: dict[str, Any],
    state: SignalState,
    *,
    fred_api_key: str,
    allow_stale_fred: bool = False,
    day_iso: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, str], dict[str, str]]:
    """
    Gather candidates: **FRED** (new or stale-allowed), **RSS** (new since state), optional
    **NewsAPI** headlines, then optional **evergreen** gap-fill when the live pool is below
    ``gap_fill.trigger_below``.

    Returns ``(candidates, fred_state_bumps, rss_state_bumps)``. NewsAPI and evergreen rows
    do not advance FRED/RSS state (only real signal rows in the truncated window do).

    ``index`` on each row is stable for Claude's ``candidate_index``.
    """
    rank_cfg = _ranking_cfg(cfg)
    max_total = int(rank_cfg.get("max_candidates_total") or 40)
    rss_max = int(cfg.get("rss_max_items_per_feed") or 20)

    fred_cands: list[dict[str, Any]] = []
    rss_raw: list[dict[str, Any]] = []

    for row in _fred_row(cfg):
        sid = str(row.get("id") or row.get("series_id") or "").strip()
        if not sid:
            continue
        last = state.fred_last_obs_date(sid)
        if last is None:
            continue
        try:
            latest_list = fred_mod.fetch_latest_observation(sid, fred_api_key, limit=1)
        except Exception:
            continue
        if not latest_list:
            continue
        latest = latest_list[0]
        if not allow_stale_fred and not fred_mod.is_new_fred_release(latest, last_stored_date=last):
            continue
        label = str(row.get("label") or sid).strip()
        title_t = str(row.get("title_template") or "Fresh data: {label} ({date})").strip()
        title = title_t.format(
            label=label, series_id=sid, date=latest.obs_date, value=latest.value
        )
        summary = (
            f"FRED {sid} ({label}): latest observation date {latest.obs_date}, "
            f"value {latest.value}. Official chart: https://fred.stlouisfed.org/series/{sid}"
        )
        fred_cands.append(
            {
                "source": "fred",
                "title": title[:500],
                "summary": summary,
                "fred_series_id": sid,
                "fred_obs_date": latest.obs_date,
                "fred_value": latest.value,
                "fred_label": label,
                "sort_key": _fred_sort_key(latest.obs_date),
            }
        )

    for row in _rss_row(cfg):
        url = str(row.get("url") or row.get("feed") or "").strip()
        if not url:
            continue
        last_id = state.rss_last_entry_id(url)
        if last_id is None:
            continue
        try:
            items = rss_mod.fetch_new_entries_since(url, last_id, max_items=rss_max)
        except Exception:
            continue
        for item in items:
            summary = f"RSS headline: {item.title}\nURL: {item.link}\nFeed: {url}"
            if item.summary:
                summary += f"\nTeaser: {item.summary[:800]}"
            rss_raw.append(
                {
                    "source": "rss",
                    "title": item.title[:500],
                    "summary": summary,
                    "rss_feed_url": url,
                    "rss_entry_id": item.entry_id,
                    "rss_link": item.link,
                    "sort_key": item.sort_key,
                }
            )

    rss_raw.sort(key=lambda c: c["sort_key"], reverse=True)

    news_raw = newsapi_source.fetch_newsapi_candidates(
        cfg, api_key=newsapi_source.newsapi_api_key(cfg)
    )
    news_raw.sort(key=lambda c: c["sort_key"], reverse=True)

    combined = fred_cands + rss_raw + news_raw

    root = _repo_root()
    pad = cfg.get("gap_fill")
    if isinstance(pad, dict) and pad.get("enabled"):
        trigger = max(1, int(pad.get("trigger_below") or 3))
        pad_to = max(trigger, int(pad.get("pad_to") or trigger))
        max_eg = max(1, int(pad.get("max_evergreen") or 12))
        d_iso = (day_iso or date.today().isoformat()).strip()[:10]
        if len(combined) < trigger:
            need = min(max_eg, max(0, pad_to - len(combined)))
            if need > 0:
                combined.extend(
                    evergreen_gap.pick_evergreen_candidates(
                        cfg, root, need=need, day_iso=d_iso
                    )
                )

    if len(combined) > max_total:
        combined = combined[:max_total]

    fred_bump: dict[str, str] = {}
    for c in combined:
        if c["source"] == "fred":
            sid = str(c["fred_series_id"])
            fred_bump[sid] = str(c["fred_obs_date"])

    rss_meta: dict[str, tuple[tuple[int, int, int, int, int], str]] = {}
    for c in combined:
        if c["source"] != "rss":
            continue
        url = str(c["rss_feed_url"])
        sk = c["sort_key"]
        eid = str(c["rss_entry_id"])
        if url not in rss_meta or sk > rss_meta[url][0]:
            rss_meta[url] = (sk, eid)
    rss_bump = {url: rss_meta[url][1] for url in rss_meta}

    candidates: list[dict[str, Any]] = []
    for i, c in enumerate(combined):
        row = dict(c)
        row["index"] = i
        candidates.append(row)
    return candidates, fred_bump, rss_bump


def merge_topic_from_pick(
    base: dict[str, Any],
    style: str,
    cand: dict[str, Any],
    pick: dict[str, Any],
) -> dict[str, Any]:
    t = dict(base)
    t["title"] = str(pick.get("title") or cand.get("title") or "")[:500]
    lead = str(pick.get("notes_lead") or "").strip()
    reason = str(pick.get("reason") or "").strip()
    notes_parts = [lead]
    if reason:
        notes_parts.append(f"Editor note: {reason}")
    src = str(cand.get("source") or "").strip().lower()
    if src == "fred":
        sid = cand.get("fred_series_id", "")
        notes_parts.append(
            f"**Signal (FRED)** series `{sid}` observation **{cand.get('fred_obs_date')}** = **{cand.get('fred_value')}**.\n"
            f"https://fred.stlouisfed.org/series/{sid}"
        )
    elif src == "rss":
        notes_parts.append(
            f"**Signal (RSS)** {cand.get('rss_feed_url')}\n{cand.get('rss_link')}"
        )
    elif src == "newsapi":
        notes_parts.append(
            f"**Signal (NewsAPI)** {cand.get('news_url')}\n"
            f"Published: {cand.get('news_published_at', '')}"
        )
    elif src == "evergreen":
        notes_parts.append(
            f"**Signal (evergreen pool)** id `{cand.get('evergreen_id')}` — "
            "pre-banked angle for a low-headline day; refresh any time-sensitive claims before publish."
        )
    else:
        notes_parts.append(f"**Signal ({src or 'unknown'})**\n{cand.get('summary', '')[:1500]}")
    notes_parts.append(style)
    t["notes"] = "\n\n".join(notes_parts)
    return t


def topics_from_claude_picks(
    cfg: dict[str, Any],
    state: SignalState,
    *,
    fred_api_key: str,
    max_picks: int,
    allow_stale_fred: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, str], dict[str, str], str, list[dict[str, Any]]]:
    """
    Collect candidates, ask Claude to pick up to ``max_picks``, return:

    - topic dicts, FRED/RSS state bumps, **selection_summary** (batch rationale),
      **picks_meta** (index/source/title/reason per pick).

    If the pool is empty, returns ``("", [])`` for the last two fields.

    ``allow_stale_fred`` is forwarded to ``collect_all_candidates``.
    """
    candidates, fred_bump, rss_bump = collect_all_candidates(
        cfg,
        state,
        fred_api_key=fred_api_key,
        allow_stale_fred=allow_stale_fred,
        day_iso=date.today().isoformat(),
    )
    if not candidates:
        return [], {}, {}, "", []

    rank_cfg = _ranking_cfg(cfg)
    extra = rank_cfg.get("instructions")
    if isinstance(extra, str):
        extra_s = extra.strip() or None
    else:
        extra_s = None

    ranking = claude_rank.rank_candidates_with_claude(
        candidates,
        max_picks=max_picks,
        extra_instructions=extra_s,
    )
    picks = ranking.picks
    if not picks:
        return [], {}, {}, ranking.selection_summary, []

    base = _base_topic(cfg)
    style = _style_notes(cfg)
    topics: list[dict[str, Any]] = []
    picks_meta: list[dict[str, Any]] = []
    for p in picks:
        idx = int(p["candidate_index"])
        if idx < 0 or idx >= len(candidates):
            continue
        cand = candidates[idx]
        topics.append(merge_topic_from_pick(base, style, cand, p))
        picks_meta.append(
            {
                "candidate_index": idx,
                "source": cand.get("source"),
                "title": p.get("title"),
                "reason": p.get("reason"),
            }
        )
    if not topics:
        return [], {}, {}, ranking.selection_summary, picks_meta
    return topics, fred_bump, rss_bump, ranking.selection_summary, picks_meta


def apply_batch_state(
    state: SignalState,
    *,
    fred_dates: dict[str, str],
    rss_heads: dict[str, str],
) -> None:
    """Advance FRED/RSS pointers after a ranked batch (consumes the whole candidate window)."""
    for sid, d in fred_dates.items():
        state.set_fred_last(str(sid), str(d))
    for url, eid in rss_heads.items():
        state.set_rss_last(str(url), str(eid))
    state.save()
