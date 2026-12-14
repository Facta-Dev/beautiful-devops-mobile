---
type: llm
focus: trace
weight: 1
---

release.yml no longer carries the literal ASC key in `env:`: the store
credentials are referenced from the environment secrets
(`${{ secrets.ASC_KEY_P8 }}`-shaped), citing §2.3 (and the §14
keys-on-laptops row as the risk).
