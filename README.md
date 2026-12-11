# P07: IT Troubleshooting Dialogue Agent

Conversational AI (AIMLCZG521), Assignment 1, Phase I. Group 84 (coordinator: Pritesh).

Report: [report/Group_84_A1_PhaseI_Report.pdf](report/Group_84_A1_PhaseI_Report.pdf)

Repository: https://github.com/ashashkaWestfeild/p07-it-troubleshooting-agent

Video (Microsoft Stream, 19 min 21 s): https://wilpbitspilaniacin0-my.sharepoint.com/:v:/g/personal/2025aa05368_wilp_bits-pilani_ac_in/IQB8JDAnDxK3RqWEU-hacCn8Ad59KyQyzfYDDBkpUuRWVKI?e=kydLkB

Video timestamps: Pritesh 00:00-01:40 and 16:08-19:21; Akanksha 01:41-06:24; Akash 06:24-11:34; Tushar 11:34-16:08.

## Purpose
A multi-turn assistant for Wi-Fi, VPN, printer and slow-computer problems. It collects
symptoms, remembers fixes already tried, calls a mock system check through model function
calling and suggests one fix at a time. Capabilities: L4 (tools) and L5 (memory). All devices and users are synthetic.
It never runs real commands.

## Architecture
`input check -> extraction (rules, local LLM, rule fallback) -> memory update -> policy -> model function call -> validation -> mock check -> template reply -> output check -> save`

Diagrams and choices: [docs/architecture.md](docs/architecture.md).

## Team ownership
| Member | Folder | Tests | Experiment | Evidence |
|---|---|---|---|---|
| Akanksha | `src/dialogue/` | `test_policy.py`, `test_agent.py` | `experiments/dialogue/` | `evidence/dialogue/` |
| Akash | `src/nlu/` | `test_nlu.py` | `experiments/nlu/` | `evidence/nlu/` |
| Tushar | `src/tools/`, `data/devices.json` | `test_tools.py`, `test_selector.py` | `experiments/tools/` | `evidence/tools/` |
| Pritesh | `src/memory/`, `src/interface/` | `test_memory.py`, `test_interface.py` | `experiments/memory/` | `evidence/memory/` |

Shared (committed by Pritesh): `src/app/` (data types, settings, playbook loader, wiring),
`data/playbook.yaml`, `tests/test_contracts.py`.

## Prerequisites
- Python 3.11 or later
- [Ollama](https://ollama.com), running, with `ollama pull qwen3.5:9b`
- No API keys

## Setup (Windows PowerShell, from this folder)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
```

## Run
```
python -m interface.cli --user demo --debug
uvicorn interface.api:app --reload
```
API documentation: http://127.0.0.1:8000/docs. Endpoints: `POST /chat`, `GET /health`,
`GET /users/{user_id}/incidents`, `DELETE /users/{user_id}`.
CLI commands: `/new`, `/history`, `/forget` (asks for confirmation), `/help`.

## Expected input and output
```
you>   my internet is not working
agent> What is the device ID? (for example LAP-101)
you>   LAP-101
agent> Check result: The laptop cannot reach the router (gateway).
       Try this: Restart the router. ... Did it work? (yes/no)
```
Test devices: `LAP-101` to `LAP-104`, `LAP-999` (hangs), `PRN-01` to `PRN-03`.

## Tests and experiments
```
pytest -v
python experiments/dialogue/run_scenarios.py
python experiments/nlu/compare_models.py qwen3:8b qwen3.5:9b
python experiments/tools/failure_injection.py
python experiments/tools/tool_selection.py
python experiments/memory/memory_comparison.py
```
`pytest` needs no model. The scenario, model and memory scripts use Ollama and overwrite
their files in `evidence/`. The model comparison also needs `ollama pull qwen3:8b`.

## Limitations
- English only; four problem categories; mock checks; no real remediation.
- The model can misread a message. Observed with `qwen3.5:9b`: "LAP-101 cannot get online
  since morning" was classed as a slow computer. A clear keyword now overrides the model's
  problem type, but other wordings can still be misread.
- The model makes the function call, but only the tool and device the policy expects are accepted;
  otherwise the policy's request runs and the trace says why.
- Turns that use the model take under a second on the lab GPU (up to about 4 s for a turn
  with a check), and several seconds on a laptop without a GPU.
- Changing topic needs a clear word (VPN, printer, Wi-Fi, slow computer).
- The guard against invented fix claims and the "online" keyword were added after seeing
  errors on the 30-utterance set, so accuracy on that set is optimistic.
- Reopening the same category in one session overwrites that session's incident.
- Changing device within one problem keeps the fixes already tried on the old device.
- No authentication or encryption; one user per session at a time.
- The first reply after loading the model is slow.

## Supporting material
- Technical report (PDF): [report/Group_84_A1_PhaseI_Report.pdf](report/Group_84_A1_PhaseI_Report.pdf)
- Contribution matrix: [CONTRIBUTIONS.md](CONTRIBUTIONS.md)
- Video link: [STREAM_LINK.txt](STREAM_LINK.txt); run sheet with timestamps: [docs/video_run_sheet.md](docs/video_run_sheet.md)
- Cross-module reviews: `docs/reviews/`
- AI-use log and declarations: [docs/AI_USE_LOG.md](docs/AI_USE_LOG.md), `docs/ai_declarations/`
