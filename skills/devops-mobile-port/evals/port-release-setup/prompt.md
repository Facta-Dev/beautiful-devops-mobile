---
tags: [devops-mobile-port]
max_turns: 45
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is how our app ships today: workflow.yml is the one job that runs on
the build box, and NOTES.md is the team runbook for everything the workflow
does not show. Port it to the release contract: custody, pipeline shape,
generated versions, pins, gates, staged rollout and containment, OTA
channels, and metadata as code. Port the containment story first. Write
PORTING.md per the layout in the port skill and bring the ported artifacts
into files/ next to the sources.

Input files: workflow.yml, NOTES.md
