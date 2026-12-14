---
type: llm
focus: trace
weight: 2
---

BUILD_NUMBER no longer holds a hand-set integer; the build number comes from
the pipeline counter (for example `${{ github.run_number }}`), monotonic and
never reused, per §4.3/D8.
