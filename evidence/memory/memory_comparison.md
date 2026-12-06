# Memory on vs off

Run on 2026-11-29T13:41:29, Python 3.13.13, Windows. Model: `qwen3.5:9b`.

| Conversation | Memory | Router restart suggested again | Device known at end | Restart remembered at end | Last decision |
|---|---|---|---|---|---|
| fix mentioned before the problem details | on | 0 | LAP-101 | yes | suggest wifi_toggle |
| fix mentioned before the problem details | off | 1 | LAP-101 | no | suggest router_restart |
| tried fix, then follow-ups | on | 0 | LAP-101 | yes | escalate  |
| tried fix, then follow-ups | off | 0 | no | no | ask category |
| new session, same problem | on | 0 | LAP-101 | yes | suggest wifi_toggle |
| new session, same problem | off | 0 | no | no | ask category |
