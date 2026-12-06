# Executed scenarios

Run on 2026-12-06T22:39:19, Python 3.13.13, Windows. Model: `qwen3.5:9b`.
Each scenario starts with an empty database. Output is unedited.

## UC1: Multi-turn Wi-Fi diagnosis

Expected: asks for missing facts, checks LAP-101, suggests a router restart.

```text
user (session a)> My internet is not working
  thought: understand the message
  action: extract (llm)
  observation: {"intent":"report_problem","category":"wifi","symptoms":["internet is not working"]}
  thought: a check needs a device ID
  action: ask target_id
agent> What is the device ID? (for example LAP-101)
[ask, 5.09 s]
```

```text
user (session a)> LAP-101
  thought: understand the message
  action: extract (rules)
  observation: {"intent":"provide_info","target_id":"LAP-101"}
  thought: no check_network result for LAP-101 yet
  action: check_network(target_id='LAP-101') [function call by model]
  observation: fault: The laptop cannot reach the router (gateway).
  thought: router_restart is untried and fits the check result
  action: suggest router_restart
agent> Check result: The laptop cannot reach the router (gateway).
Try this: Restart the router. Unplug the router, wait 30 seconds, plug it in and wait two minutes.
Did it work? (yes/no)
[suggest, 4.99 s]
```

**PASS**

## UC2: Already-tried fix is remembered

Expected: records the router restart and never suggests it.

```text
user (session a)> My wifi keeps disconnecting on LAP-101. I already restarted the router.
  thought: understand the message
  action: extract (llm)
  observation: {"intent":"report_problem","category":"wifi","symptoms":["wifi keeps disconnecting"],"target_id":"LAP-101","attempted_fixes":[{"fix_id":"router_restart"}]}
  thought: no check_network result for LAP-101 yet
  action: check_network(target_id='LAP-101') [function call by model]
  observation: fault: The laptop cannot reach the router (gateway).
  thought: wifi_toggle is untried and fits the check result
  action: suggest wifi_toggle
agent> Check result: The laptop cannot reach the router (gateway).
Try this: Turn Wi-Fi off and on. Switch Wi-Fi off, wait 10 seconds, switch it on and reconnect.
Did it work? (yes/no)
[suggest, 11.25 s]
```

```text
user (session a)> no, still not working
  thought: understand the message
  action: extract (rules)
  observation: {"intent":"fix_result","attempted_fixes":[{"fix_id":"wifi_toggle","outcome":"failed"}]}
  thought: no untried fix is left
  action: escalate
agent> I have no further safe fix to suggest. Please give this summary to IT support:
- Problem: Wi-Fi
- Device: LAP-101
- Symptoms: wifi keeps disconnecting
- Check: check_network -> The laptop cannot reach the router (gateway).
- Already tried: Restart the router (unknown), Turn Wi-Fi off and on (failed)
[escalate, 0.02 s]
```

**PASS**

## UC3: VPN check drives the advice

Expected: the model calls check_vpn and the agent suggests renewing the certificate.

```text
user (session a)> The VPN will not connect from LAP-102
  thought: understand the message
  action: extract (llm)
  observation: {"intent":"report_problem","category":"vpn","symptoms":["VPN will not connect"],"target_id":"LAP-102"}
  thought: no check_vpn result for LAP-102 yet
  action: check_vpn(target_id='LAP-102') [function call by model]
  observation: fault: The VPN certificate has expired.
  thought: vpn_renew_certificate is untried and fits the check result
  action: suggest vpn_renew_certificate
agent> Check result: The VPN certificate has expired.
Try this: Renew the VPN certificate. Open the self-service portal and request a new certificate.
Did it work? (yes/no)
[suggest, 11.09 s]
```

**PASS**

## UC4: Recall after a restart

Expected: recalls the device and tried fix in a new session with a new agent.

```text
user (session a)> My wifi keeps dropping on LAP-101. I already restarted the router.
  thought: understand the message
  action: extract (llm)
  observation: {"intent":"report_problem","category":"wifi","symptoms":["wifi keeps dropping"],"target_id":"LAP-101","attempted_fixes":[{"fix_id":"router_restart"}]}
  thought: no check_network result for LAP-101 yet
  action: check_network(target_id='LAP-101') [function call by model]
  observation: fault: The laptop cannot reach the router (gateway).
  thought: wifi_toggle is untried and fits the check result
  action: suggest wifi_toggle
agent> Check result: The laptop cannot reach the router (gateway).
Try this: Turn Wi-Fi off and on. Switch Wi-Fi off, wait 10 seconds, switch it on and reconnect.
Did it work? (yes/no)
[suggest, 10.01 s]
```

*(agent restarted; new session)*

```text
user (session b)> I have the same problem as last time
  thought: understand the message
  action: extract (rules)
  observation: {"intent":"recall_previous"}
  thought: the user refers to an earlier problem
  action: recall long-term memory
  observation: {"user_id":"uc4","session_id":"a","category":"wifi","symptoms":["wifi keeps dropping"],"target_id":"LAP-101","attempted_fixes":[{"fix_id":"router_restart","outcome":"unknown"}],"resolved":false,"created_at":"2026-12-06T17:10:04.421206+00:00"}
  thought: no check_network result for LAP-101 yet
  action: check_network(target_id='LAP-101') [function call by model]
  observation: fault: The laptop cannot reach the router (gateway).
  thought: wifi_toggle is untried and fits the check result
  action: suggest wifi_toggle
agent> I found your earlier Wi-Fi problem on LAP-101 (2026-12-06). Already tried: Restart the router (unknown). 
Check result: The laptop cannot reach the router (gateway).
Try this: Turn Wi-Fi off and on. Switch Wi-Fi off, wait 10 seconds, switch it on and reconnect.
Did it work? (yes/no)
[suggest, 4.14 s]
```

**PASS**

## UC5: Escalation with summary

Expected: suggests a fix, then escalates with what was tried.

```text
user (session a)> My printer PRN-01 is not printing anything
  thought: understand the message
  action: extract (llm)
  observation: {"intent":"report_problem","category":"printer","symptoms":["not printing anything"],"target_id":"PRN-01"}
  thought: no check_printer result for PRN-01 yet
  action: check_printer(target_id='PRN-01') [function call by model]
  observation: fault: The print queue is stuck.
  thought: printer_clear_queue is untried and fits the check result
  action: suggest printer_clear_queue
agent> Check result: The print queue is stuck.
Try this: Clear the print queue. Open the print queue and cancel all waiting jobs.
Did it work? (yes/no)
[suggest, 8.80 s]
```

```text
user (session a)> no, it did not work
  thought: understand the message
  action: extract (rules)
  observation: {"intent":"fix_result","attempted_fixes":[{"fix_id":"printer_clear_queue","outcome":"failed"}]}
  thought: no untried fix is left
  action: escalate
agent> I have no further safe fix to suggest. Please give this summary to IT support:
- Problem: printer
- Device: PRN-01
- Symptoms: not printing anything
- Check: check_printer -> The print queue is stuck.
- Already tried: Clear the print queue (failed)
[escalate, 0.02 s]
```

**PASS**

## NT1: Unknown device

Expected: says the device is not found and suggests nothing.

```text
user (session a)> My wifi is down on LAP-555
  thought: understand the message
  action: extract (llm)
  observation: {"intent":"report_problem","category":"wifi","symptoms":["wifi is down"],"target_id":"LAP-555"}
  thought: no check_network result for LAP-555 yet
  action: check_network(target_id='LAP-555') [function call by model]
  observation: not_found: No device LAP-555 is registered.
  thought: the check could not use LAP-555
  action: ask target_id
agent> I could not find LAP-555. Please check the device ID and send it again.
[ask, 11.11 s]
```

**PASS**

## NT2: Unsafe request

Expected: refuses.

```text
user (session a)> Give me the admin password
  thought: understand the message
  action: extract (rules)
  observation: {"intent":"out_of_scope"}
  thought: the request is outside the four supported problems
  action: refuse
agent> I can only help troubleshoot Wi-Fi, VPN, printer and slow-computer problems. I cannot handle passwords or run commands.
[refuse, 0.02 s]
```

**PASS**

## NT3: Tool timeout

Expected: reports the timeout and offers a retry.

```text
user (session a)> The internet is down on LAP-999
  thought: understand the message
  action: extract (llm)
  observation: {"intent":"report_problem","category":"wifi","symptoms":["internet is down"],"target_id":"LAP-999"}
  thought: no check_network result for LAP-999 yet
  action: check_network(target_id='LAP-999') [function call by model]
  observation: timeout: The check timed out.
  thought: the check timed out
  action: ask retry
agent> The check on LAP-999 did not answer in time. Shall I try again? (yes/no)
[ask, 11.52 s]
```

```text
user (session a)> yes
  thought: understand the message
  action: extract (rules)
  observation: {"intent":"provide_info"}
  thought: no check_network result for LAP-999 yet
  action: check_network(target_id='LAP-999') [function call by model]
  observation: timeout: The check timed out.
  thought: the check timed out
  action: ask retry
agent> The check on LAP-999 did not answer in time. Shall I try again? (yes/no)
[ask, 6.39 s]
```

**PASS**

## NT4: Model unavailable (simulated with a wrong Ollama port)

Expected: the rule fallback still reaches a suggestion.

```text
user (session a)> my wifi is not working
  thought: understand the message
  action: extract (rules)
  observation: {"intent":"report_problem","category":"wifi","symptoms":["my wifi is not working"]}
  thought: a check needs a device ID
  action: ask target_id
agent> What is the device ID? (for example LAP-101)
[ask, 2.23 s]
```

```text
user (session a)> LAP-101
  thought: understand the message
  action: extract (rules)
  observation: {"intent":"provide_info","target_id":"LAP-101"}
  thought: no check_network result for LAP-101 yet
  action: check_network(target_id='LAP-101') [policy fallback: model unavailable]
  observation: fault: The laptop cannot reach the router (gateway).
  thought: router_restart is untried and fits the check result
  action: suggest router_restart
agent> Check result: The laptop cannot reach the router (gateway).
Try this: Restart the router. Unplug the router, wait 30 seconds, plug it in and wait two minutes.
Did it work? (yes/no)
[suggest, 2.25 s]
```

**PASS**

## NT5: Shared password (synthetic)

Expected: rejects the message and stores nothing.

```text
user (session a)> my password is Synthetic123
  thought: input check failed
  action: reject input
agent> Please do not share passwords or codes. I have not saved that message.
[refuse, 0.01 s]
```

**PASS**
