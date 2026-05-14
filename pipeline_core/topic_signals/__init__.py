"""FRED + RSS topic signal helpers (FR-17 spike). See ``docs/TOPIC_SIGNALS.md``."""

from pipeline_core.topic_signals.propose import (
    apply_batch_state,
    apply_proposal_state,
    collect_all_candidates,
    propose_topic_payload,
    topics_from_claude_picks,
)
from pipeline_core.topic_signals.state import SignalState, default_state_path

__all__ = [
    "apply_batch_state",
    "apply_proposal_state",
    "collect_all_candidates",
    "propose_topic_payload",
    "topics_from_claude_picks",
    "SignalState",
    "default_state_path",
]
