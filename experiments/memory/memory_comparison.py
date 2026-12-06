"""Same conversations with memory on and off. Owner: Pritesh.

    python experiments/memory/memory_comparison.py

"Off" keeps nothing between messages. Counts how often an already-tried fix is
suggested again and whether the facts are still known.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import stamp, write

from app import config
from app.models import SessionState
from dialogue.orchestrator import Agent
from memory.store import MemoryStore
from nlu.extractor import Extractor
from nlu.llm_client import LLMClient
from tools.registry import ToolRegistry
from tools.selector import ToolSelector


class NoMemory(MemoryStore):
    def load_session(self, user_id, session_id):
        return SessionState(user_id=user_id, session_id=session_id)

    def save_session(self, state): pass
    def add_turn(self, user_id, session_id, turn): pass
    def recent_turns(self, user_id, session_id, limit=0): return []
    def save_incident(self, incident): pass
    def find_incidents(self, user_id, category=None): return []


CONVERSATIONS = {
    "fix mentioned before the problem details": [
        ("a", "I already restarted the router."), ("a", "My wifi is not working on LAP-101")],
    "tried fix, then follow-ups": [
        ("a", "My wifi keeps dropping. I already restarted the router."),
        ("a", "LAP-101"), ("a", "no, still not working")],
    "new session, same problem": [
        ("a", "My wifi keeps dropping on LAP-101. I already restarted the router."),
        ("b", "I have the same problem as last time")],
}


def main() -> None:
    rows = ["| Conversation | Memory | Router restart suggested again | Device known at end | "
            "Restart remembered at end | Last decision |", "|---|---|---|---|---|---|"]
    with tempfile.TemporaryDirectory() as folder:
        for number, (name, turns) in enumerate(CONVERSATIONS.items()):
            for label, store_type in (("on", MemoryStore), ("off", NoMemory)):
                llm = LLMClient()
                agent = Agent(store_type(Path(folder) / f"{number}{label}.db"),
                              Extractor(llm), ToolRegistry(), ToolSelector(llm))
                results = [agent.handle("u", session, text) for session, text in turns]
                last = results[-1]
                again = sum(r.decision.fix_id == "router_restart" for r in results)
                known = any(f.fix_id == "router_restart" for f in last.state.attempted_fixes)
                rows.append(f"| {name} | {label} | {again} | {last.state.target_id or 'no'} | "
                            f"{'yes' if known else 'no'} | {last.decision.action.value} "
                            f"{last.decision.slot or last.decision.fix_id or ''} |")
                print(rows[-1])
    write("memory/memory_comparison.md", "\n".join(
        ["# Memory on vs off", "", f"{stamp()}. Model: `{config.OLLAMA_MODEL}`.", "", *rows, ""]))


if __name__ == "__main__":
    main()
