"""Input and output checks. Owner: Akash."""
import re

from app import config
from app.models import Action, Decision, SessionState
from app.playbook import load_playbook

SECRET_RE = re.compile(
    r"\b(password|passwd|passcode|pwd|pin|otp)\b\s*(is\b|:|=)\s*"
    r"(?!(not|wrong|expired|incorrect|invalid|being|rejected)\b)\S+",
    re.IGNORECASE)

SAFE_REPLY = "I have no safe suggestion for that. Please contact IT support."


def check_input(text: str) -> str | None:
    """Return None if the message is acceptable, else the reply to send instead."""
    if not text.strip():
        return "Please describe the problem in a few words."
    if len(text) > config.MAX_INPUT_CHARS:
        return f"Please keep the message under {config.MAX_INPUT_CHARS} characters."
    if SECRET_RE.search(text):
        return "Please do not share passwords or codes. I have not saved that message."
    return None


def check_output(reply: str, decision: Decision, state: SessionState) -> str:
    """Block a repeated fix, or a check result that no check supports."""
    attempted = {fix.fix_id for fix in state.attempted_fixes}
    if decision.action == Action.SUGGEST and decision.fix_id in attempted:
        return SAFE_REPLY
    titles = {fix.id: fix.title for entry in load_playbook().values() for fix in entry.fixes}
    if any(f"Try this: {titles[i]}." in reply for i in attempted if i in titles):
        return SAFE_REPLY
    if "Check result:" in reply and (
            state.last_check is None or f"Check result: {state.last_check.detail}" not in reply):
        return SAFE_REPLY
    return reply
