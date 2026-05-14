from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def default_state_path(root: Path) -> Path:
    return root / "data" / "topic_signals_state.json"


@dataclass
class SignalState:
    """Persisted high-water marks so we only react to *new* FRED rows or RSS entries."""

    path: Path
    fred: dict[str, dict[str, str]] = field(default_factory=dict)
    rss: dict[str, dict[str, str]] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> SignalState:
        if not path.is_file():
            return cls(path=path)
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return cls(path=path)
        f = raw.get("fred") if isinstance(raw.get("fred"), dict) else {}
        r = raw.get("rss") if isinstance(raw.get("rss"), dict) else {}
        # normalize inner dicts to str->str
        f2: dict[str, dict[str, str]] = {}
        for k, v in f.items():
            if isinstance(v, dict):
                f2[str(k)] = {str(a): str(b) for a, b in v.items()}
        r2: dict[str, dict[str, str]] = {}
        for k, v in r.items():
            if isinstance(v, dict):
                r2[str(k)] = {str(a): str(b) for a, b in v.items()}
        return cls(path=path, fred=f2, rss=r2)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload: dict[str, Any] = {"fred": self.fred, "rss": self.rss}
        self.path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def fred_last_obs_date(self, series_id: str) -> str | None:
        block = self.fred.get(series_id)
        if not block:
            return None
        return block.get("last_obs_date")

    def set_fred_last(self, series_id: str, obs_date: str) -> None:
        self.fred.setdefault(series_id, {})
        self.fred[series_id]["last_obs_date"] = obs_date

    def rss_last_entry_id(self, feed_url: str) -> str | None:
        block = self.rss.get(feed_url)
        if not block:
            return None
        return block.get("last_entry_id")

    def set_rss_last(self, feed_url: str, entry_id: str) -> None:
        self.rss.setdefault(feed_url, {})
        self.rss[feed_url]["last_entry_id"] = entry_id
