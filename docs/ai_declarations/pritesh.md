# AI-use declaration: Singh Pritesh Sanjay Poonam (2025AA05710)

I used Claude Code (Anthropic) to generate the first version of the memory module (`src/memory/`), the interface (`src/interface/`), their tests, the memory comparison script, the shared base files, the review fixes in #7, and the checks in my review of #5. Details are in `docs/AI_USE_LOG.md`.

What I did myself: I set up and managed the GitHub repository, pushed my base, memory, interface and fix parts through branches and pull requests, and checked each member's merge before the next part started. I changed recall so the same device counts 3 instead of 2, because device IDs are exact while shared words are loose, and added a test that fails on the old weight (commit 1bdbf77). I ran the full test suite (125 passed) and ran every use case, negative test and the API on my own laptop with the local model to capture the screenshots in `evidence/screenshots/`.
