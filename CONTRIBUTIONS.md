# Contribution matrix

Group 84, project P07 (IT Troubleshooting Dialogue Agent).

| Member | Registration no. | Code owned | Tests | Experiment artifact | Cross-module review | Commit IDs | Video timestamp | Challenge resolved |
|---|---|---|---|---|---|---|---|---|
| Akanksha Parmar | 2025AA05350 | `src/dialogue/` | `tests/test_policy.py`, `tests/test_agent.py` | Scenario run (`evidence/dialogue/`) | #1 NLU (Akash) | e21cf16 (dialogue module, #5, merged 9a8a7a5); 3686f0a (AI-use declaration, #8); 5a02bbe (review, #9) | 01:41-06:24 | Getting the order of the policy rules right: a check that timed out could still lead to a suggestion, so a timeout now asks to retry before any fix is suggested (`src/dialogue/policy.py`, line 48) |
| Akash Kumar Jain | 2025AB05278 | `src/nlu/` | `tests/test_nlu.py` | Model comparison (`evidence/nlu/`) | #2 Tools (Tushar) | 33350df 7e802e2 14f5d76 9f98355 fc8101f c47a918 | 06:24-11:34 | `qwen3:8b` claimed fixes as tried even for "hello"; a tried fix is now accepted only when the message describes doing something (`src/nlu/extractor.py`, line 90) |
| Gangera Tushar Kantibhai Dayaben | 2025AA05368 | `src/tools/` (incl. `selector.py`), `data/devices.json` | `tests/test_tools.py`, `tests/test_selector.py` | Failure injection, tool selection (`evidence/tools/`) | #3 Memory (Pritesh) | 7f754e2 (tools module, #2, merged 68d6fa4), bf66060 (timeout fix, #4), 5a02bbe and 3224bd6 (review and declaration, #9) | 11:34-16:08 | A hung check kept the program open at exit; checks now run in a daemon thread, exit time 5.34 s to 0.53 s (`evidence/tools/exit_time.md`) |
| Singh Pritesh Sanjay Poonam | 2025AA05710 | `src/memory/`, `src/interface/`, shared base (`src/app/`, `data/playbook.yaml`) | `tests/test_memory.py`, `tests/test_interface.py`, `tests/test_contracts.py` | Memory on/off comparison (`evidence/memory/`) | #5 Dialogue (Akanksha) | d2e6f66, 4f596e6 (shared base); 619c1c5 (memory, #3); 0eaec10 (interface, #6); 449fe7b, b5d3c0a, 982e35e (review fixes, #7); 1bdbf77 (recall device weight); a205165 (review); 4ff997b (screenshots); 490da32 (lab evidence) | 00:00-01:40, 16:08-19:21 | Recall returned the newest past problem, not the best match; it now scores the same device (3) and shared symptom words, with tests that fail on the old code (#7, 1bdbf77) |

GitHub accounts and commit author names:

| Member | GitHub login | Name on commits |
|---|---|---|
| Akanksha Parmar | fany177 | Aakanksha177 |
| Akash Kumar Jain | AJBWI | AJBWI |
| Gangera Tushar Kantibhai Dayaben | tushargangera | Tushar Gangera |
| Singh Pritesh Sanjay Poonam | ashashkaWestfeild | Pritesh / PRITESH SINGH |

Group coordinator: Singh Pritesh Sanjay Poonam (2025AA05710)
