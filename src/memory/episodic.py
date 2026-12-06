"""Long-term (episodic) memory across sessions. Owner: Pritesh."""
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


def recall(store: MemoryStore, user_id: str, category: Category | None = None,
           exclude_session_id: str | None = None) -> Incident | None:
    """Return the user's newest past incident, for "same problem as last time".

    Pass the current session id as exclude_session_id so that the conversation
    in progress is not recalled as the past one.
    """
    for incident in store.find_incidents(user_id, category):
        if incident.session_id != exclude_session_id:
            return incident
    return None
