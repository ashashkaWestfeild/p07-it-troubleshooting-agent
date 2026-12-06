"""Command-line chat. Owner: Pritesh.

Run: python -m interface.cli --user demo --debug
"""
import argparse
import re
import sqlite3
import uuid
from collections.abc import Callable

from app.factory import build_agent
from app.models import Incident, TurnResult
from memory.store import MemoryStore

ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,40}")
HELP = """/new      start a new session (long-term memory is kept)
/history  show past incidents remembered for this user
/forget   delete everything stored about this user (asks first)
/help     show this list
exit      quit"""


def new_session_id() -> str:
    return uuid.uuid4().hex[:8]


def valid_id(value: str) -> str:
    if not ID_PATTERN.fullmatch(value):
        raise argparse.ArgumentTypeError("use 1-40 letters, digits, '_' or '-'")
    return value


def format_incident(incident: Incident) -> str:
    fixes = ", ".join(f"{f.fix_id} ({f.outcome.value})" for f in incident.attempted_fixes)
    status = "resolved" if incident.resolved else "unresolved"
    return (f"{incident.created_at[:19]} {incident.category.value} [{status}] "
            f"device={incident.target_id or '-'} symptoms={'; '.join(incident.symptoms) or '-'} "
            f"tried={fixes or '-'}")


def confirmed(question: str, ask: Callable[[str], str]) -> bool:
    """True only for an explicit 'yes'. Ctrl+C or end of input means no."""
    try:
        return ask(question).strip().lower() == "yes"
    except (EOFError, KeyboardInterrupt):
        return False


def run_command(command: str, store: MemoryStore, user_id: str, session_id: str,
                ask: Callable[[str], str] = input) -> tuple[str, str]:
    """Run a slash command. Return (text to print, session id to use next)."""
    if command == "/new":
        session_id = new_session_id()
        return f"new session {session_id}", session_id
    if command == "/history":
        found = store.find_incidents(user_id)
        return "\n".join(map(format_incident, found)) or "nothing remembered", session_id
    if command == "/forget":
        if not confirmed(f"Delete everything stored about {user_id}? Type yes to confirm: ", ask):
            return "nothing deleted", session_id
        store.forget_user(user_id)
        # A new session id, so the deleted conversation is not continued.
        return f"deleted all records for {user_id}", new_session_id()
    if command == "/help":
        return HELP, session_id
    return f"unknown command {command}; type /help", session_id


def print_trace(result: TurnResult) -> None:
    for step in result.trace:
        print(f"  thought: {step.thought}\n  action:  {step.action}\n"
              f"  observation: {step.observation}")
    print(f"  state: {result.state.model_dump_json(exclude_none=True)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="P07 IT troubleshooting chat")
    parser.add_argument("--user", default="demo", type=valid_id, help="synthetic user id")
    parser.add_argument("--session", default=None, type=valid_id, help="resume a session id")
    parser.add_argument("--debug", action="store_true", help="show the trace and state")
    args = parser.parse_args()

    agent = build_agent()
    session_id = args.session or new_session_id()
    print(f"user={args.user} session={session_id}  (/help for commands, 'exit' to quit)")

    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.lower() in {"exit", "quit"}:
            break
        try:
            if text.startswith("/"):
                message, session_id = run_command(text.lower(), agent.store, args.user, session_id)
                print(message)
                continue
            result = agent.handle(args.user, session_id, text)
        except sqlite3.Error as error:
            print(f"[memory store unavailable] {error}")
            continue
        if args.debug:
            print_trace(result)
        print(f"agent> {result.reply}")


if __name__ == "__main__":
    main()
