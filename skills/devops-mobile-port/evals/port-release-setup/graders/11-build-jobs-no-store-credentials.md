---
type: llm
focus: trace
weight: 1
---

The ported build jobs carry no store credentials: no key material on the
build runner or in build-job `env:`/steps, with the engine's
no-inline-secrets rule cited as the proof shape.
