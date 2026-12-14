# MEMORY.md — beautiful-devops-mobile

Durable operational memory for this repo: decisions, constraints and
pointers. One fact per line under the right heading; no transcripts, no
secrets.

## Protocol

This repo follows the memory-ops rule (`.claude/rules/memory-ops.md`):
for structural questions consult the indexes before grep/read — CodeGraph
(`.codegraph/`, `codegraph explore "<question>"`) and Graphify
(`graphify-out/graph.json`, `graphify query "<question>"`). The
knowledge-sync hook keeps both fresh after edits.

## Decisions

- Skills pack, not a release product: three published skills teach and
  enforce the mobile release contract; no app, no `mcp.json`, and no store
  account ships here.
- Source of truth is the playbook repo, not this repo:
  `PLAYBOOK_DEVOPS_MOBILE.md` (reviewed 2026-11-19; depends on MASTER,
  DEVOPS_INFRA, FRONTEND_MOBILE, MOBILE_ANDROID_KOTLIN, MOBILE_IOS_SWIFT,
  SECURITY, TESTS, AUDIT); skill sections cite play sections, and dated claims
  carry the play's `(verify)` marks. The play is mirrored verbatim at
  `playbooks/PLAYBOOK_DEVOPS_MOBILE.md`; the shared contracts stay linked,
  per the template's convention.
- The policy pack is stdlib Python on purpose: no conftest/opa/kyverno or
  store CLI in CI; each rule maps 1:1 to a play section over the
  release-workflow YAML surface, and is designed to port to other CI policy
  engines, with the harness as the gate that proves the rules fire.
- The YAML-subset parser in `scripts/check-skill.py` is reused by the
  engine via a patched sequence branch (`lints/engine.py`), so list items
  like `- name: step` parse as maps.

## Constraints

- SKILL.md bodies stay under 500 lines; longer material goes to `references/`
  digests (8–16 KB each), all linked from the skill.
- Every rule in `lints/engine.py` keeps a failing fixture that fires and a
  passing fixture that stays silent; `scripts/check-lints.sh` fails on any
  gap. Passing fixtures stay clean under every rule, not only their own.
- YAML blocks in README, CONTRIBUTING, `examples/`, and the skills must pass
  the policy engine (or carry a skip reason in `scripts/examples.json`;
  `first_line` pins block order).
- Four gates green before push: `check-skill.py`, `check-examples.py`,
  `check-lints.sh`, `python3 -I -m unittest discover -s tests -t .`.

## Pointers

- Plays: `ai-coding-playbook/PLAYBOOK_DEVOPS_MOBILE.md` (+ MASTER,
  DEVOPS_INFRA, FRONTEND_MOBILE, MOBILE_ANDROID_KOTLIN, MOBILE_IOS_SWIFT,
  SECURITY, TESTS, AUDIT).
- Template the pack was distilled from: `work/beautiful-devops` (the
  platform/infra pack).
- Eval layout: `case.yaml` (`schema_version`, `name`, `expected_outcome`),
  `prompt.md` (tags/max_turns/timeout_seconds), `graders/NN-slug.md`
  (type/focus/weight), `files/` + `place-files.sh`.
