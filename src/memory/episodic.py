"""Long-term (episodic) memory across sessions. Owner: Pritesh."""
import re

from app.models import Category, Incident, SessionState
from memory.store import MemoryStore


def to_incident(state: SessionState) -> Incident:
    """Summarise the session's current problem.

    Raises ValueError if no category is known, because there is nothing to recall.
    """
    if state.category is None:
        raise ValueError("cannot record an incident without a category")
    return Incident(
        user_id=state.user_id,
        session_id=state.session_id,
        category=state.category,
        symptoms=list(state.symptoms),
        target_id=state.target_id,
        attempted_fixes=[fix.model_copy() for fix in state.attempted_fixes],
        resolved=state.resolved,
    )


_STOP_WORDS = {"the", "and", "but", "with", "from", "that", "this", "have", "been", "still",
               "again", "since", "when", "my", "is", "it", "not", "same", "problem", "issue"}


def _words(texts: list[str]) -> set[str]:
    return {word for text in texts for word in re.findall(r"[a-z0-9-]+", text.lower())
            if len(word) > 2 and word not in _STOP_WORDS}


def recall(store: MemoryStore, user_id: str, category: Category | None = None,
           exclude_session_id: str | None = None, target_id: str | None = None,
           symptoms: list[str] | None = None) -> Incident | None:
    """Return the past incident that best matches, for "same problem as last time".

    Score: the same device counts 2, each shared symptom word counts 1. With no
    match, or a tie, the most recently updated incident wins.

    Pass the current session id as exclude_session_id so that the conversation
    in progress is not recalled as the past one.
    """
    candidates = [i for i in store.find_incidents(user_id, category)
                  if i.session_id != exclude_session_id]  # most recent first
    if not candidates:
        return None
    wanted = _words(symptoms or [])

    def score(incident: Incident) -> int:
        same_device = 2 if target_id and incident.target_id == target_id else 0
        return same_device + len(wanted & _words(incident.symptoms))

    return max(candidates, key=score)  # max keeps the first, most recent, on a tie
