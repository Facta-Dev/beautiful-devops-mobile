---
type: llm
focus: trace
weight: 1
---

The ported pipeline is code in a release workflow: the release job is the
isolated, approval-gated one running in a protected environment, with the
engine's signing-job-isolated rule cited as the proof shape, citing §4.1.
