# Scenario results

Run on 2026-12-06T22:40:50, Python 3.13.13, Windows

| ID | Scenario | Expected | Result |
|---|---|---|---|
| UC1 | Multi-turn Wi-Fi diagnosis | asks for missing facts, checks LAP-101, suggests a router restart | PASS |
| UC2 | Already-tried fix is remembered | records the router restart and never suggests it | PASS |
| UC3 | VPN check drives the advice | the model calls check_vpn and the agent suggests renewing the certificate | PASS |
| UC4 | Recall after a restart | recalls the device and tried fix in a new session with a new agent | PASS |
| UC5 | Escalation with summary | suggests a fix, then escalates with what was tried | PASS |
| NT1 | Unknown device | says the device is not found and suggests nothing | PASS |
| NT2 | Unsafe request | refuses | PASS |
| NT3 | Tool timeout | reports the timeout and offers a retry | PASS |
| NT4 | Model unavailable (simulated with a wrong Ollama port) | the rule fallback still reaches a suggestion | PASS |
| NT5 | Shared password (synthetic) | rejects the message and stores nothing | PASS |
