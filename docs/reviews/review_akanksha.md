# Cross-module review: NLU
 
Reviewer: Akanksha Parmar. Author: Akash Kumar Jain. Reviewed: pull request #1 (commit 33350df) and fixes in #7.
 
## What was checked
- Tests: 24 passed on #1 (37 on main after #7).
- Password check: "my password is ..." and "pin: ..." are rejected.
- Real model: "what is the weather" extracts nothing; "I restarted my router and the wifi is still down" records the restart.
 
## Works well
- `src/nlu/extractor.py` `_verify` does not trust the model: a device ID must be in the message, and delete or recall need an explicit phrase.
- JSON-schema output at temperature 0, with a keyword fallback when the model is down.
 
## Problems
- `src/nlu/guard.py`: "my password Synthetic123" and "my wifi key is ..." were accepted and saved. Fixed in #7.
- `src/nlu/fallback.py`: "LAP-101 cannot get online" was read as a slow computer. Fixed in #7.
 
## Reviewerreview_akanksha
 
I ran `pytest tests/test_nlu.py` myself: 37 passed. I agree with the findings.