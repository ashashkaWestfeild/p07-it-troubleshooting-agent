# Video run sheet (12-20 minutes)

Each member is on screen or named, shows their own files, runs their own part, explains a
design choice and one challenge. Use synthetic data only. Close other windows.

| Time | Who | Show | Run |
|---|---|---|---|
| 0:00-1:30 | Pritesh | Problem, P07, repository structure, startup | `ollama list`, `python -m interface.cli --user demo --debug` |
| 1:30-5:00 | Akanksha | `dialogue/orchestrator.py` `_act`, `policy.py` `decide` | UC1 and UC5 live; `pytest tests/test_policy.py tests/test_agent.py -v` |
| 5:00-8:30 | Akash | `nlu/extractor.py` `_verify`, `prompts.py`, `guard.py` | "give me the admin password"; `python experiments/nlu/compare_models.py qwen3:8b qwen3.5:9b` (record ahead, it is slow) |
| 8:30-12:00 | Tushar | `tools/selector.py`, `registry.py` | UC3, LAP-555, LAP-999; `python experiments/tools/failure_injection.py` |
| 12:00-15:30 | Pritesh | `memory/store.py`, `session.py`, `episodic.py` | UC2, `/new`, "same problem as last time", `/history`, `/forget` then `yes`; `python experiments/memory/memory_comparison.py` |
| 15:30-16:30 | All | Limitations and one Phase II plan | |

Afterwards: note each member's real timestamps in the contribution matrix, upload to
Microsoft Stream, check the link from another account, and paste it into `STREAM_LINK.txt`.
