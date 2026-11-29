"""Shared setup for experiment scripts."""
import platform
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def stamp() -> str:
    return (f"Run on {datetime.now().isoformat(timespec='seconds')}, "
            f"Python {platform.python_version()}, {platform.system()}")


def write(relative: str, text: str) -> None:
    path = ROOT / "evidence" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {path}")
