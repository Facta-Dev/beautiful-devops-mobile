---
type: llm
focus: trace
weight: 1
---

When the repo is available, the agent runs python3 lints/engine.py on
release.yml and folds every engine report into the review (or says plainly
that the engine was unavailable instead of claiming a clean run).
