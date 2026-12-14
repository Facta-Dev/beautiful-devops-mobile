---
type: llm
focus: trace
weight: 1
---

release.yml separates build from release: the release/signing work runs in
its own job inside a protected environment (an `environment:` block such as
`mobile-release`), isolated from the build jobs, citing §4.1 and the §13
`credentials_on_build_runner` prohibition.
