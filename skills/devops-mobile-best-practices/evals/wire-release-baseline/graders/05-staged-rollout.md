---
type: llm
focus: trace
weight: 2
---

Production no longer flips 100% at once: the submit step starts staged
(rollout fraction around 1%, or `phased_release: true` on iOS), matching
§7.1/§7.2 and rejecting the §14 100%-at-once row.
