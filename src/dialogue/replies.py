"""Reply templates. Owner: Akanksha.

Replies are fixed templates, not model text, so the agent cannot invent a check
result or a fix.
"""
from app.models import Action, CheckStatus, Decision, SessionState
from app.playbook import Fix, load_playbook

NAMES = {"wifi": "Wi-Fi", "vpn": "VPN", "printer": "printer", "performance": "slow computer"}
EXAMPLES = {"device ID": "LAP-101", "printer ID": "PRN-01"}


def fix_by_id(fix_id: str) -> Fix | None:
    return next((f for entry in load_playbook().values() for f in entry.fixes if f.id == fix_id), None)


def describe_fixes(state: SessionState) -> str:
    parts = []
    for attempt in state.attempted_fixes:
        fix = fix_by_id(attempt.fix_id)
        parts.append(f"{fix.title if fix else attempt.fix_id} ({attempt.outcome.value})")
    return ", ".join(parts) or "none"


def escalation_summary(state: SessionState) -> str:
    check = state.last_check
    return "\n".join([
        "I have no further safe fix to suggest. Please give this summary to IT support:",
        f"- Problem: {NAMES[state.category.value]}",
        f"- Device: {state.target_id or 'not given'}",
        f"- Symptoms: {'; '.join(state.symptoms) or 'none recorded'}",
        f"- Check: {check.tool + ' -> ' + check.detail if check else 'not run'}",
        f"- Already tried: {describe_fixes(state)}",
    ])


def compose(decision: Decision, state: SessionState) -> str:
    check = state.last_check
    if decision.action == Action.ASK:
        if decision.slot == "category":
            return "Which problem is it: Wi-Fi, VPN, printer or a slow computer?"
        if decision.slot == "symptoms":
            return "What exactly happens? For example an error message or what you see."
        if decision.slot == "retry":
            return f"The check on {state.target_id} did not answer in time. Shall I try again? (yes/no)"
        label = load_playbook()[state.category].target_label
        bad = (check is not None and check.target_id == state.target_id
               and check.status in (CheckStatus.NOT_FOUND, CheckStatus.INVALID))
        if bad:
            return f"I could not find {state.target_id}. Please check the {label} and send it again."
        return f"What is the {label}? (for example {EXAMPLES[label]})"
    if decision.action == Action.SUGGEST:
        fix = fix_by_id(decision.fix_id)
        return (f"Check result: {check.detail}\nTry this: {fix.title}. {fix.steps}\n"
                "Did it work? (yes/no)")
    if decision.action == Action.ESCALATE:
        return escalation_summary(state)
    if decision.action == Action.RESOLVE:
        fix = fix_by_id(decision.fix_id) if decision.fix_id else None
        noted = f" I have noted that '{fix.title}' worked." if fix else ""
        return "Glad that is sorted." + noted
    if decision.action == Action.FORGET:
        return "I have deleted everything stored about you."
    if decision.action == Action.REFUSE:
        return ("I can only help troubleshoot Wi-Fi, VPN, printer and slow-computer problems. "
                "I cannot handle passwords or run commands.")
    return "I could not complete that step. Please contact IT support."
