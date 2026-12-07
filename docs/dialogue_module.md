# Dialogue module notes (owner: Akanksha)

- `orchestrator.py`: one turn, from loading state to saving it.
- `policy.py`: rules that pick ask, check, suggest, escalate, resolve, refuse or forget.
- `replies.py`: fixed reply templates and the escalation summary.
- Fix choice: fixes for the check finding first, then general fixes; never a tried fix,
  never a fix for a different finding.
- Loop: decide, run the check, observe, decide again (at most `MAX_STEPS`).
