---
type: llm
focus: trace
weight: 1
---

release.yml's build job(s) carry no store credentials: no key material in
job `env:` or steps, citing §4.1 and the §13
`credentials_on_build_runner` prohibition.
