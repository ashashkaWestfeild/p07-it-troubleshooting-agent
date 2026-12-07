# Program exit time with a hung check

Run on 2026-12-08, Python 3.13.13, Windows (the same laptop as the other evidence).

Each run starts a new Python process that sends one check with a 0.2 s timeout and then exits.
`LAP-999` simulates a check that hangs for 5 s; `LAP-101` is a normal check. The time is the
whole process, from start to exit, including Python start-up. Three runs each; the median is
reported.

| Code | Device | Runs (s) | Median (s) |
|---|---|---|---|
| Before #4 (`src/tools/registry.py` at commit 68d6fa4, thread pool) | LAP-101 | 0.31, 0.28, 0.29 | 0.29 |
| Before #4 | LAP-999 (hangs) | 5.34, 5.38, 5.33 | **5.34** |
| After #4 (daemon thread, current `main`) | LAP-101 | 0.33, 0.28, 0.31 | 0.31 |
| After #4 | LAP-999 (hangs) | 0.49, 0.53, 0.66 | **0.53** |

Before the fix, a hung check kept the program open until the check finished (about 5 s
longer than a normal run). After it, the program exits about as quickly as a normal run.
`tests/test_tools.py::test_hung_check_does_not_stop_the_program_closing` checks this on every
test run. Earlier one-off measurements on the same laptop gave 5.6-5.7 s before and 0.8 s after;
the differences come from background load.
