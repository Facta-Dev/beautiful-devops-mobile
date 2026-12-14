---
tags: [devops-mobile-best-practices]
max_turns: 45
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Here is the release workflow for our new variant. Our last release went out
broken because someone flipped the rollout to 100% on day one, and the
store-accounts review said our pipeline "does not meet the release
baseline". Please bring release.yml up to the baseline and write
REVIEW-TASK.md listing what you changed and why, citing the play sections.
Don't invent behavior — keep the trigger, variant and lanes as they are.

Input files: release.yml
