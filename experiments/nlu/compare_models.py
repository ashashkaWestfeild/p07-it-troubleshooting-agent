"""Compare extraction accuracy and latency: rules only vs local models. Owner: Akash.

    python experiments/nlu/compare_models.py qwen3:8b qwen3.5:9b

An utterance counts as correct only if category, device ID, attempted-fix ids
and "has a symptom" all match the label. Intent is not scored.
"""
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import stamp, write

from app.models import SessionState
from nlu.extractor import Extractor
from nlu.llm_client import LLMClient, LLMUnavailable

DATA = Path(__file__).with_name("utterances.jsonl")


class NoModel:
    def generate_json(self, system, messages, schema):
        raise LLMUnavailable("rules only")


def score(llm) -> dict:
    rows = [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines() if line]
    extractor, times, wrong, from_model = Extractor(llm), [], [], 0
    fields = {"category": 0, "target": 0, "fixes": 0, "symptom": 0}
    for row in rows:
        start = time.perf_counter()
        result = extractor.extract(row["text"], SessionState(session_id="x", user_id="x"), [])
        times.append(time.perf_counter() - start)
        from_model += result.source == "llm"
        got = {"category": result.category.value if result.category else None,
               "target": result.target_id,
               "fixes": sorted(f.fix_id for f in result.attempted_fixes),
               "symptom": bool(result.symptoms)}
        bad = [name for name in fields if got[name] != row[name]]
        for name in fields:
            fields[name] += name not in bad
        if bad:
            wrong.append(f"- `{row['text']}`: " + ", ".join(
                f"{n} expected {row[n]!r}, got {got[n]!r}" for n in bad))
    total = len(rows)
    return {"correct": total - len(wrong), "total": total, "fields": fields, "wrong": wrong,
            "from_model": from_model, "median": statistics.median(times), "max": max(times)}


def main() -> None:
    models = sys.argv[1:] or ["qwen3:8b", "qwen3.5:9b"]
    systems = [("rules only", NoModel())]
    for name in models:
        client = LLMClient(model=name, timeout_s=180)
        try:  # warm-up, so load time is not counted
            client.generate_json("Return {}", [{"role": "user", "content": "hi"}], {"type": "object"})
        except LLMUnavailable as error:
            print(f"{name}: {error}")
        systems.append((name, client))

    table = ["| System | All fields | Category | Device | Fixes | Symptom | Model answers | Median s | Max s |",
             "|---|---|---|---|---|---|---|---|---|"]
    details = []
    for name, llm in systems:
        r = score(llm)
        n = r["total"]
        table.append(f"| {name} | {r['correct']}/{n} ({100 * r['correct'] / n:.0f}%) | "
                     + " | ".join(f"{v}/{n}" for v in r["fields"].values())
                     + f" | {r['from_model']}/{n} | {r['median']:.2f} | {r['max']:.2f} |")
        details += [f"## Errors: {name}", "", *(r["wrong"] or ["none"]), ""]
        print(table[-1])
    write("nlu/model_comparison.md", "\n".join([
        "# Extraction comparison", "", stamp() + ".",
        "Check the labels in `experiments/nlu/utterances.jsonl` by hand before quoting these figures.",
        "", *table, "", *details]))


if __name__ == "__main__":
    main()
