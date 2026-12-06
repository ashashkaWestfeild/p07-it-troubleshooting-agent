# Memory module notes (owner: Pritesh)

Working notes for review and viva preparation. Rewrite in your own words before
using any of it in the report.

## Three kinds of memory

| Kind | Code | Table | Lives for |
|---|---|---|---|
| Working | `memory/session.py` `apply_extraction` | `sessions` | One conversation |
| Short-term | `store.add_turn`, `recent_turns` | `turns` | Last `RECENT_TURNS` are read |
| Episodic (long-term) | `memory/episodic.py` | `incidents` | Across sessions, until `/forget` |

## Design decisions

| Decision | Reason |
|---|---|
| `apply_extraction` returns a copy | Easy to test and compare before and after |
| `UNKNOWN` never overwrites `WORKED` or `FAILED` | A later mention without a result adds no information |
| New category resets the problem | Wi-Fi fixes must not affect a printer problem |
| One incident per session and category | Two problems in one session are both kept |
| Every query filters on `user_id` | Users cannot read each other's data |
| Parameterised SQL | User text is never run as SQL |
| One connection per operation | Safe with the API's worker threads |
| `secure_delete` | Deleted text is overwritten in the database file |

## How the orchestrator uses memory

- The input check runs before any text is saved.
- The old problem is saved as an incident before a change of category.
- The current incident is saved after every turn that has a category.
- "Same problem as last time" recalls the best-matching incident from another session:
  the same device scores 2, each shared symptom word 1, and a tie goes to the most recently
  updated. Fixes that did not work are carried over.
- A stored state that can no longer be read starts a fresh session instead of failing.
- "Forget me" deletes everything and that turn is not saved.

Comparison with memory off: `evidence/memory/memory_comparison.md`.

## Limitations

- No authentication: anyone who can reach the API can read or delete any user.
- The store does not detect secrets itself; it relies on the input guard.
- The database is not encrypted.
- Recall compares words, not meaning: "no internet" and "cannot get online" share no word.
- Changing device within one problem keeps the fixes tried on the old device.
- Two simultaneous messages in one session can overwrite each other's state.

## Questions to be ready for

- How is this more than repeating the last message?
- Why is a fix still remembered three turns later? Show the code path.
- What happens to memory when the program restarts?
- What would change for many users at once?

