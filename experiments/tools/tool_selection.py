"""How often the model's own function call passes validation. Owner: Tushar.

    python experiments/tools/tool_selection.py

Uses the utterances that have a category. Each gets a matching synthetic device
ID, and the message itself is given as the symptom.
"""
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import stamp, write

from app import config
from app.models import Category, CheckRequest, SessionState
from app.playbook import load_playbook
from nlu.llm_client import LLMClient, LLMUnavailable
from tools.selector import ToolSelector

DATA = Path(__file__).resolve().parents[1] / "nlu" / "utterances.jsonl"


def main() -> None:
    rows = [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines() if line]
    rows = [row for row in rows if row["category"]]
    client = LLMClient(timeout_s=180)
    try:  # warm-up, so load time is not counted
        client.generate_json("Return {}", [{"role": "user", "content": "hi"}], {"type": "object"})
    except LLMUnavailable as error:
        print(f"warm-up failed: {error}")

    selector, times, rejected, accepted = ToolSelector(client), [], [], 0
    for row in rows:
        category = Category(row["category"])
        target = row["target"] or ("PRN-01" if category == Category.PRINTER else "LAP-101")
        state = SessionState(session_id="x", user_id="x", category=category,
                             symptoms=[row["text"]], target_id=target)
        expected = CheckRequest(tool=load_playbook()[category].check_tool, target_id=target)
        start = time.perf_counter()
        selection = selector.select(state, expected)
        times.append(time.perf_counter() - start)
        if selection.source == "model":
            accepted += 1
        else:
            rejected.append(f"- `{row['text']}`: {selection.note}")

    summary = (f"Accepted model calls: {accepted}/{len(rows)}. Median {statistics.median(times):.2f} s, "
               f"max {max(times):.2f} s.")
    print(summary)
    write("tools/tool_selection.md", "\n".join([
        "# Model function-call selection", "", f"{stamp()}. Model: `{config.OLLAMA_MODEL}`.",
        "The problem area is part of the prompt, so this measures correct calling, not diagnosis.",
        "", summary, "", "## Rejected calls (policy request used instead)", "",
        *(rejected or ["none"]), ""]))


if __name__ == "__main__":
    main()
