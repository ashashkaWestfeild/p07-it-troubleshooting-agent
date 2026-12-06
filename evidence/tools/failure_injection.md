# Tool failure injection

Run on 2026-11-29T13:02:29, Python 3.13.13, Windows.

| Case | Tool | ID | Expected | Actual | Seconds | Result |
|---|---|---|---|---|---|---|
| valid | check_network | `LAP-101` | fault | fault | 0.001 | PASS |
| healthy device | check_vpn | `LAP-101` | ok | ok | 0.000 | PASS |
| unknown device | check_network | `LAP-555` | not_found | not_found | 0.000 | PASS |
| hanging device | check_network | `LAP-999` | timeout | timeout | 3.002 | PASS |
| tool not on allowlist | run_shell | `LAP-101` | invalid | invalid | 0.000 | PASS |
| shell injection text | check_network | `LAP-101; rm -rf /` | invalid | invalid | 0.000 | PASS |
| path traversal text | check_network | `../../etc/passwd` | invalid | invalid | 0.000 | PASS |
| printer ID for laptop tool | check_network | `PRN-01` | invalid | invalid | 0.000 | PASS |
| lower-case ID | check_network | `lap-101` | invalid | invalid | 0.000 | PASS |
| empty ID | check_network | `` | invalid | invalid | 0.000 | PASS |
| very long ID | check_network | `LLLLLLLLLL... (10000 chars)` | invalid | invalid | 0.000 | PASS |
| function raises | check_network | `LAP-101` | invalid | invalid | 0.003 | PASS |
