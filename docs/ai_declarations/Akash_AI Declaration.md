# AI-use declaration: Akash Kumar Jain (2025AB05278)

I used Claude Code (Anthropic) to generate the first version of the NLU module (`src/nlu/`), its tests, the model comparison script and the labels for the 30 test messages, and the checks in my review of #2 and #4. Pritesh later changed parts of `src/nlu/` in #7. Details are in `docs/AI_USE_LOG.md`.
I updated the extractor.py (Line 90): "The smaller model kept claiming fixes were already tried, even for just 'hello'. So I added check that only accepts a tried fix if the message actually talks about doing something. In In "src/nlu/llm_client.py" I selected the temperature as "zero" to keep the responses consistent. In "src/nlu/llm_client.py" updated the JSON schema to be used to generate response.
