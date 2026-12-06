# Tools module notes (owner: Tushar)

- `schemas.py`: strict argument models and function-calling descriptions.
- `registry.py`: allowlist, validation, timeout; returns a status and never raises.
- `mock_checks.py`: deterministic results from `data/devices.json`.
- A timed-out check thread cannot be killed; it is abandoned and finishes later.
- `selector.py`: the model makes a function call from the tool schemas. It is accepted only if
  it is one allowed tool, with valid arguments, matching the problem and the user's device.
  Otherwise the policy's request runs and the trace records why.
- Measured: `evidence/tools/tool_selection.md`.

Be ready to answer: what stops `run_shell` or an injected ID? How is a timeout
produced and handled? How would a real API replace a mock?
