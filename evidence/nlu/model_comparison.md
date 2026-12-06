# Extraction comparison

Run on 2026-12-06T22:39:18, Python 3.13.13, Windows.
Check the labels in `experiments/nlu/utterances.jsonl` by hand before quoting these figures.

| System | All fields | Category | Device | Fixes | Symptom | Model answers | Median s | Max s |
|---|---|---|---|---|---|---|---|---|
| rules only | 16/30 (53%) | 26/30 | 30/30 | 21/30 | 20/30 | 0/30 | 0.00 | 0.01 |
| qwen3:8b | 27/30 (90%) | 30/30 | 30/30 | 28/30 | 29/30 | 30/30 | 4.00 | 19.33 |
| qwen3.5:9b | 30/30 (100%) | 30/30 | 30/30 | 30/30 | 30/30 | 30/30 | 4.99 | 11.11 |

## Errors: rules only

- `wi-fi keeps dropping every few minutes`: symptom expected True, got False
- `no network on my laptop, I rebooted the router twice`: symptom expected True, got False
- `I switched the wireless off and on again but pages still do not load`: category expected 'wifi', got None, fixes expected ['wifi_toggle'], got [], symptom expected True, got False
- `removed the saved network and joined it again, no luck with the internet`: fixes expected ['forget_network'], got [], symptom expected True, got False
- `I closed the VPN app and opened it again, still fails`: fixes expected ['vpn_reconnect'], got []
- `I got a new certificate yesterday but the vpn still refuses`: fixes expected ['vpn_renew_certificate'], got [], symptom expected True, got False
- `PRN-01 has jobs stuck in the queue`: category expected 'printer', got None, symptom expected True, got False
- `I cancelled all the waiting print jobs and nothing comes out`: fixes expected ['printer_clear_queue'], got [], symptom expected True, got False
- `took the paper out and put it back, the printer still shows an error`: fixes expected ['printer_reload_paper'], got []
- `PRN-02 appears offline`: category expected 'printer', got None, symptom expected True, got False
- `computer hangs, I have already restarted it`: fixes expected ['perf_restart'], got []
- `everything lags even after I shut down the heavy programs`: fixes expected ['perf_close_apps'], got []
- `I emptied the recycle bin but the system is still sluggish`: fixes expected ['perf_free_disk'], got [], symptom expected True, got False
- `it takes ten minutes to boot my PC`: category expected 'performance', got None, symptom expected True, got False

## Errors: qwen3:8b

- `I closed the VPN app and opened it again, still fails`: symptom expected True, got False
- `I emptied the recycle bin but the system is still sluggish`: fixes expected ['perf_free_disk'], got ['perf_close_apps', 'perf_free_disk']
- `I have not restarted the router yet but the internet is down`: fixes expected [], got ['router_restart']

## Errors: qwen3.5:9b

none
