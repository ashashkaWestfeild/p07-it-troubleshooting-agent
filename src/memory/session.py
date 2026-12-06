"""Short-term (working) memory updates. Owner: Pritesh."""
from app.models import AttemptedFix, Extraction, Outcome, SessionState


def apply_extraction(state: SessionState, extraction: Extraction) -> SessionState:
    """Return a copy of the state updated with the new facts.

    The input state is not changed. A change of category starts a new problem,
    so the caller must save the old one as an incident first if it should be
    recalled later.
    """
    if _is_new_problem(state, extraction):
        new = SessionState(session_id=state.session_id, user_id=state.user_id)
    else:
        new = state.model_copy(deep=True)

    if extraction.category is not None:
        new.category = extraction.category
    if extraction.target_id is not None:
        new.target_id = extraction.target_id

    _add_symptoms(new, extraction.symptoms)
    for fix in extraction.attempted_fixes:
        _record_fix(new, fix)
    return new


def _is_new_problem(state: SessionState, extraction: Extraction) -> bool:
    return (state.category is not None
            and extraction.category is not None
            and state.category != extraction.category)


def _add_symptoms(state: SessionState, symptoms: list[str]) -> None:
    """Append unseen symptoms, ignoring case and surrounding spaces."""
    seen = {symptom.casefold() for symptom in state.symptoms}
    for symptom in symptoms:
        cleaned = symptom.strip()
        if cleaned and cleaned.casefold() not in seen:
            state.symptoms.append(cleaned)
            seen.add(cleaned.casefold())


def _record_fix(state: SessionState, fix: AttemptedFix) -> None:
    """Add the fix, or update its outcome.

    UNKNOWN means "no new information", so it never erases WORKED or FAILED.
    """
    for index, known in enumerate(state.attempted_fixes):
        if known.fix_id == fix.fix_id:
            if fix.outcome != Outcome.UNKNOWN:
                state.attempted_fixes[index] = fix.model_copy()
            return
    state.attempted_fixes.append(fix.model_copy())
