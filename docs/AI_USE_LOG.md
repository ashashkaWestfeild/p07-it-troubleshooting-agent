# AI-use log

| Date | Member | Tool | Purpose | Generated or adapted | What we changed and verified |
|---|---|---|---|---|---|
| 2026-11-29 | Group | Claude Code | Project-number check and Phase I planning | Plan: design, use cases, team split, schedule | |
| 2026-11-29 | Group | Claude Code | Project skeleton | Folder layout; `app/models.py`, `config.py`, `playbook.py`, `factory.py`, `api.py`, `cli.py`; stub signatures and docstrings; starter `playbook.yaml` and `devices.json`; tests; README and templates | |
| 2026-11-29 | Pritesh | Claude Code | Memory module implementation | Complete first version of `memory/session.py`, `store.py`, `episodic.py`, `app/api.py`, `app/cli.py`, `tests/test_memory.py`, `docs/memory_module.md`; README status lines | |
| 2026-11-29 | Akanksha | Claude Code | Dialogue module | Complete first version of `dialogue/`, `tests/test_policy.py`, `tests/test_agent.py`, scenario script, `docs/architecture.md`, `docs/dialogue_module.md` | |
| 2026-11-29 | Akash | Claude Code | NLU module | Complete first version of `nlu/`, `tests/test_nlu.py`, model comparison script, the 30 utterance labels, `docs/nlu_module.md` | |
| 2026-11-29 | Tushar | Claude Code | Tool module | Complete first version of `tools/`, `tests/test_tools.py`, failure injection script, `docs/tools_module.md` | |
| 2026-11-29 | Pritesh | Claude Code | Memory comparison and layout | Complete first version of Memory comparison script; `interface/` folder layout; README | |
| 2026-11-29 | Group | Claude Code | Report outline | `report/report_outline.md` | |
| 2026-11-29 | Tushar | Claude Code | Model function calling | `tools/selector.py`, client method, wiring, tests, selection experiment | |
| 2026-11-29 | Group | Claude Code | Submission material | Report draft and builder, diagrams, video run sheet, review form, ZIP script, team guide, recall wording fix | |
| 2026-11-29 | Pritesh | Claude Code | Changes to shared base, memory and interface | Forget confirmation, removed unused error handling, split memory and interface tests, README repository link, submission check, report results read from the run | |
| 2026-12-06 | Tushar | Claude Code | Tools timeout fix | Daemon-thread change in `tools/registry.py`, its test and notes | |
| 2026-12-06 | Group | Claude Code | Checks on pull requests #1-#6 | Test runs, probes and review comments on each merge, used as input to members' own reviews | |
| 2026-12-06 | Pritesh | Claude Code | Fixes from the reviews of #1 and #3 | Secret check, keyword override, symptom and topic-switch rules in `nlu/`; recall scoring, `updated_at`, unreadable-state handling in `memory/`; tests; notes; reran experiments | |
