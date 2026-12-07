# Cross-module review: Tools and function calling

Reviewer: Akash Kumar Jain. Author: Gangera Tushar Kantibhai Dayaben. Reviewed: pull request #2 (commit 7f754e2) and #4 (commit bf66060).

## What was checked
- Tests: 16 passed on #2 (28 on main).
- `experiments/tools/failure_injection.py`: 12 of 12 bad or failing requests handled.
- Real model: 26 of 26 function calls accepted.

## Works well
- `src/tools/schemas.py` and `registry.py`: only four allowed tools and strict ID checks, so `run_shell` or `LAP-101; rm -rf /` never runs.
- #4: a hung check no longer delays exit (5.7 s before, 0.8 s after), with a test that proves it.

## Problems
- `src/tools/selector.py` `validate_call`: the model's call is accepted only if it matches the policy's tool and device, so the model has little real choice.
- `src/tools/mock_checks.py` re-reads `devices.json` on every check (fine for a mock).

## Reviewer

I ran `pytest tests/test_tools.py tests/test_selector.py` myself: 28 passed. I agree with the findings.
