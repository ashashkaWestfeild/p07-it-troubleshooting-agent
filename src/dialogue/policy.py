"""Dialogue policy: decides the next action. Owner: Akanksha.

Pure Python with no model calls, so every rule can be unit tested.
"""
from app.models import (Action, CheckRequest, CheckStatus, Decision, Extraction, Intent,
                        Outcome, SessionState)
from app.playbook import Fix, load_playbook


def next_fix(state: SessionState) -> Fix | None:
    """The next untried fix: first those for the check finding, then general ones.

    A fix that addresses a different finding is never suggested.
    """
    fixes = load_playbook()[state.category].fixes
    finding = state.last_check.finding if state.last_check else None
    tried = {fix.fix_id for fix in state.attempted_fixes}
    matching = [f for f in fixes if finding in f.findings]
    general = [f for f in fixes if not f.findings]
    return next((f for f in [*matching, *general] if f.id not in tried), None)


def decide(state: SessionState, extraction: Extraction) -> Decision:
    """Choose ASK, CHECK, SUGGEST, ESCALATE, RESOLVE, REFUSE or FORGET."""
    if extraction.intent == Intent.OUT_OF_SCOPE:
        return Decision(action=Action.REFUSE, reason="the request is outside the four supported problems")
    if extraction.intent == Intent.FORGET_ME:
        return Decision(action=Action.FORGET, reason="the user asked for their data to be deleted")
    if state.category is None:
        return Decision(action=Action.ASK, slot="category", reason="the problem type is unknown")
    if state.resolved or any(f.outcome == Outcome.WORKED for f in extraction.attempted_fixes):
        return Decision(action=Action.RESOLVE, reason="the user says the problem is fixed",
                        fix_id=next((f.fix_id for f in state.attempted_fixes
                                     if f.outcome == Outcome.WORKED), None))
    if not state.symptoms:
        return Decision(action=Action.ASK, slot="symptoms", reason="no symptom is known yet")
    if state.target_id is None:
        return Decision(action=Action.ASK, slot="target_id", reason="a check needs a device ID")

    tool = load_playbook()[state.category].check_tool
    check = state.last_check
    if check is None or check.tool != tool or check.target_id != state.target_id:
        return Decision(action=Action.CHECK, check=CheckRequest(tool=tool, target_id=state.target_id),
                        reason=f"no {tool} result for {state.target_id} yet")
    if check.status in (CheckStatus.NOT_FOUND, CheckStatus.INVALID):
        return Decision(action=Action.ASK, slot="target_id",
                        reason=f"the check could not use {state.target_id}")
    if check.status == CheckStatus.TIMEOUT:
        return Decision(action=Action.ASK, slot="retry", reason="the check timed out")

    fix = next_fix(state)
    if fix is None:
        return Decision(action=Action.ESCALATE, reason="no untried fix is left")
    return Decision(action=Action.SUGGEST, fix_id=fix.id,
                    reason=f"{fix.id} is untried and fits the check result")
