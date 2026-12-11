# Video run sheet (recorded: 19 min 21 s)

Recording: https://wilpbitspilaniacin0-my.sharepoint.com/:v:/g/personal/2025aa05368_wilp_bits-pilani_ac_in/IQB8JDAnDxK3RqWEU-hacCn8Ad59KyQyzfYDDBkpUuRWVKI?e=kydLkB

Each member is on screen or named, shows their own files, runs their own part, explains a
design choice and one challenge. Use synthetic data only. Close other windows.

| Time | Who | Show | Run |
|---|---|---|---|
| 00:00-01:40 | Pritesh | Problem, P07, repository structure, startup | `ollama list`, `python -m interface.cli --user demo --debug` |
| 01:41-06:24 | Akanksha | `dialogue/orchestrator.py` `_act`, `policy.py` `decide` | UC1 and UC5 live; `pytest tests/test_policy.py tests/test_agent.py -v` |
| 06:24-11:34 | Akash | `nlu/extractor.py` `_verify`, `prompts.py`, `guard.py` | "give me the admin password"; `python experiments/nlu/compare_models.py qwen3:8b qwen3.5:9b` (record ahead, it is slow) |
| 11:34-16:08 | Tushar | `tools/selector.py`, `registry.py` | UC3, LAP-555, LAP-999; `python experiments/tools/failure_injection.py` |
| 16:08-19:21 | Pritesh | `memory/store.py`, `session.py`, `episodic.py`; limitations and one Phase II plan | UC2, `/new`, "same problem as last time", `/history`, `/forget` then `yes`; `python experiments/memory/memory_comparison.py` |
