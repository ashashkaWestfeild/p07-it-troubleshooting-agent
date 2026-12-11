 # Cross-module review: Memory
Reviewer: Gangera Tushar Kantibhai Dayaben. Author: Singh Pritesh Sanjay Poonam. Reviewed: pull request #3 (commit 619c1c5) and fixes in #7.

## What was checked
- Tests: 18 passed on #3 (23 on main now).
- Another user cannot see this user's past problems (0 records).
- "Same problem as last time" in a new session recalls the device and the fix tried.

## Works well
- `src/memory/store.py`: all SQL uses `?` placeholders, rows are kept per user, and "forget me" deletes everything with `secure_delete`.
- `src/memory/session.py`: facts are merged into a copy of the state; an unknown outcome never overwrites a known one.

## Problems
- `src/memory/episodic.py` `recall`: returned the newest past problem, not the best match. Fixed in #7.
- No login or encryption; two messages at once in one session can clash (listed as limits).

## Reviewer
I ran `pytest tests/test_memory.py` myself: 23 passed. I agree with the findings.
 