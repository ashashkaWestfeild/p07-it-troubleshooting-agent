"""Feed bad and failing requests to the tool layer. Owner: Tushar.

    python experiments/tools/failure_injection.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import stamp, write

from app.models import CheckRequest
from tools import registry
from tools.registry import ToolRegistry

CASES = [
    ("valid", "check_network", "LAP-101", "fault"),
    ("healthy device", "check_vpn", "LAP-101", "ok"),
    ("unknown device", "check_network", "LAP-555", "not_found"),
    ("hanging device", "check_network", "LAP-999", "timeout"),
    ("tool not on allowlist", "run_shell", "LAP-101", "invalid"),
    ("shell injection text", "check_network", "LAP-101; rm -rf /", "invalid"),
    ("path traversal text", "check_network", "../../etc/passwd", "invalid"),
    ("printer ID for laptop tool", "check_network", "PRN-01", "invalid"),
    ("lower-case ID", "check_network", "lap-101", "invalid"),
    ("empty ID", "check_network", "", "invalid"),
    ("very long ID", "check_network", "L" * 10000, "invalid"),
    ("function raises", "check_network", "LAP-101", "invalid"),
]


def crash(target_id):
    raise OSError("injected failure")


def main() -> None:
    rows = ["| Case | Tool | ID | Expected | Actual | Seconds | Result |", "|---|---|---|---|---|---|---|"]
    tools = ToolRegistry()
    original = registry.FUNCTIONS["check_network"]
    for name, tool, target, expected in CASES:
        if name == "function raises":
            registry.FUNCTIONS["check_network"] = crash
        start = time.perf_counter()
        result = tools.run(CheckRequest(tool=tool, target_id=target))
        elapsed = time.perf_counter() - start
        registry.FUNCTIONS["check_network"] = original
        shown = target if len(target) < 30 else target[:10] + f"... ({len(target)} chars)"
        verdict = "PASS" if result.status.value == expected else "FAIL"
        rows.append(f"| {name} | {tool} | `{shown}` | {expected} | {result.status.value} | "
                    f"{elapsed:.3f} | {verdict} |")
        print(rows[-1])
    write("tools/failure_injection.md", "\n".join(
        ["# Tool failure injection", "", stamp() + ".", "", *rows, ""]))


if __name__ == "__main__":
    main()
