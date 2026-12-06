# Tools module notes (owner: Tushar)

- `schemas.py`: strict argument models and function-calling descriptions.
- `registry.py`: allowlist, validation, timeout; returns a status and never raises.
- `mock_checks.py`: deterministic results from `data/devices.json`.
- A timed-out check thread cannot be killed. It runs as a daemon thread, so it is abandoned
  and never stops the program closing. Before this change, a hung check kept the program
  open after "exit" until the check finished: 6.6 s to close, against 2.7 s after the change,
  which is just Python starting up. `test_hung_check_does_not_stop_the_program_closing`
  fails on the old code and passes on the new.
- `selector.py`: the model makes a function call from the tool schemas. It is accepted only if
  it is one allowed tool, with valid arguments, matching the problem and the user's device.
  Otherwise the policy's request runs and the trace records why.
- Measured: `evidence/tools/tool_selection.md`.

Be ready to answer: what stops `run_shell` or an injected ID? How is a timeout
produced and handled? How would a real API replace a mock?
