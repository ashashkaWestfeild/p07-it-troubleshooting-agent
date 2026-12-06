# NLU module notes (owner: Akash)

- `extractor.py`: shortcut rules, then the model, then `_verify` checks its answer.
- `fallback.py`: keyword rules, also used when the model is unavailable.
- `llm_client.py`, `prompts.py`: Ollama call with a JSON schema at temperature 0.
- `guard.py`: rejects secrets and long input; blocks repeated or unsupported replies.
- Not trusted from the model: device IDs, delete or recall commands, weak topic changes,
  fix claims with no past action or more than three at once.
- Challenge seen: `qwen3:8b` listed every fix as tried for "hello". Compare
  `evidence/nlu/model_comparison_before_fix.md` with `model_comparison.md`.
- Changes after review of #1: secrets with no "is" or ":" ("my password Synthetic123",
  "my wifi key is ...") are rejected; a clear keyword ("online", "wifi") overrides the
  model's problem type; with no problem type and no question asked, symptoms are dropped;
  a topic switch needs a reported problem ("my internet works fine" does not switch).

Be ready to answer: why a schema? What if the model returns bad JSON? Why is the
accuracy on the 30 utterances optimistic?
