---
type: llm
focus: trace
weight: 1
---

The submission moves behind a gates job: the release job declares `needs:`
a device-lab or gates job it depends on, so store submission runs only
after the quality gates pass, per §5 and Appendix C.
