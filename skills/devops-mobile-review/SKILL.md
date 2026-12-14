---
name: devops-mobile-review
description: >-
  Review a mobile release setup — release workflows, signing custody, store
  metadata and privacy declarations, rollout and OTA configuration, runbooks,
  or a diff — against the facta mobile release play, and write a prioritized
  report where every finding cites the rule it breaks and shows the fix. Use
  whenever the user asks to review, audit, or check a release pipeline, a
  signing setup, a store submission process, rollout config, or asks whether
  their mobile release is production-ready, even if they don't say "review".
  Pairs with the devops-mobile-best-practices skill, which covers building
  new pipelines.
---

# Mobile release review

Review a mobile release change against the same contract the
`devops-mobile-best-practices` skill teaches, and report what to change. The
output is a review, not a rewrite: the reader decides what to fix. Only
rewrite workflows or store files when the user asks for that.

> Playbook set: start with
> [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> then
> [`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
> (mirrored verbatim at `playbooks/PLAYBOOK_DEVOPS_MOBILE.md`). This skill
> restates that contract as a review checklist; `§N` cites the play section.
> Security-boundary findings also draw on
> [`PLAYBOOK_SECURITY.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_SECURITY.md)
> §11 (supply chain) and §13 (secrets). When a Python toolchain is
> available, run `python3 lints/engine.py <workflows>` from the
> beautiful-devops-mobile repo on the release workflows under review; the
> rules there are the machine-checkable subset of §2.3, §4, §5, and §7.

## Deterministic pre-pass (Open Code Review)

Before walking the checklist, let `ocr` decide *what* to review and seed the
rule set:

1. `ocr delegate preview --format json` lists the reviewable files, the
   excluded files and the reason; review every reviewable file.
2. `ocr delegate rule --format json <path...>` returns the base rule group per
   language; treat it as the minimum bar under this skill's categories.
3. For a deeper pass, `ocr review --audience agent --format json --model <tier>`
   runs OCR's native pipeline over the same diff; fold its critical/high
   findings into the verdict.

Delegation is LLM-free. Native review reuses the Claude Code endpoint when
`ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN` are set, and takes the model
from `--model`. If `ocr` is not on `PATH`, note it and continue with the
checklist. A critical/high finding from either mode is a BLOCK.

## 1. Decide the scope

- **What to read.** Review exactly what the user pointed at: a release
  workflow, a signing setup, store metadata and privacy declarations, a
  rollout or OTA config, a runbook, a diff — or the whole release layer.
  For a diff, review the changed lines and anything they break.
- **Which layer.** Credential custody (§2, §3), build pipeline and
  versioning (§4), quality gates (§5), trains (§6), rollout and containment
  (§7), metadata and privacy (§8), observability (§9), distribution (§10),
  security and evidence (§11). The threats differ: a signing review hunts
  credential exposure; a rollout review hunts containment gaps; a metadata
  review hunts declarations that do not match the build.
- **Machine-checkable first.** Run the engine on the workflow YAML under
  review; every finding the engine reports is a finding in the report, but
  the engine does not see everything — custody, device-lab evidence, and
  OTA provenance need reading.

## 2. Priority order — what fails first

Rank findings by what can be lost:

1. **Credential leakage and custody** — upload keystores or App Store keys
   on laptops or in repos, literal pipeline credentials, credentials on
   build runners, PR workflows receiving store values (§2.3, §3, §11,
   §13). This is the worst tier: stores cannot be rolled back and a stolen
   key is an account takeover.
2. **Containment readiness** — a production rollout that starts at 100%,
   no kill switches/remote config for risky features, no halt criteria or
   a single point of halt, no OTA staging path (§7, §14). The store cannot
   roll back; without containment the first field defect is unrecoverable.
3. **Submission without gates** — no device-lab results on Low-tier
   devices, symbols/mappings missing before rollout, waivers without
   owner/expiry, upgrade tests skipped (§4.4, §5, §14).
4. **Store-policy compliance** — metadata and privacy declarations edited
   ad hoc, data collection declared differently from the SDK register, a
   permission/entitlement change without approval, policy checklists
   missed (§4.5, §8, §14, Appendix D).
5. **Reproducibility and versioning** — manual console releases, build
   numbers set by hand, unpinned toolchains or floating runners, no
   evidence bundle (§4, §11, §14).
6. **OTA violations** — OTA carrying native dependencies, new
   permissions/entitlements, or reviewed-functionality changes; updates
   without runtime-version constraints, channels or rollback (§7.5, §14).
7. **Blast radius and identity** — one app record or credentials shared
   across variants, one person holding store admin and release rights,
   separation-of-duties gaps (§2.2, §14).

Findings in tiers 1–2 are **must fix**: the pipeline is not shippable with
them. A diff that breaks a rule the engine enforces is must-fix too.

## 3. What to check in the pipeline and signing

- Everything reproducible from Git; no manual console releases; the
  release job is isolated with the protected environment and secrets only
  there (§2.3, §4.1; engine rules `signing-job-isolated`,
  `no-inline-secrets`).
- Pinned runners and toolchains; frozen dependencies; version stamping
  from the tag and the pipeline counter (§4.1, §4.3; engine rules
  `toolchain-pinned`, `build-number-generated`).
- Play App Signing with the upload key in the secret store; cloud-managed
  iOS signing; expiry alerts; TestFlight on the production signing path
  (§3).
- Symbols/mappings/source maps upload before the store submission (§4.4);
  SBOM, size, permission/entitlement diffs and provenance retained (§4.4).
- Submission jobs depend on the gates job (§5, Appendix C; engine rule
  `submit-needs-gates`); waivers carry owner and expiry.

## 4. What to check in rollout, OTA and metadata

- Production starts staged (§7.1/§7.2; engine rule `rollout-staged`): the
  Play `userFraction` ladder with bake times, the 7-day phased iOS release,
  and halt criteria wired to dashboards with on-call pause (§7.3).
- Kill switches/remote config for the risky features (§7.4) and the
  containment run of §15.3 tested (halt, kill switch, OTA rollback).
- OTA (§7.5): JS/assets only, channels with staged percentages and
  rollback, runtime-version constraints, updates tied to commit/tag with
  evidence; nothing that changes native behavior, permissions or reviewed
  functionality.
- Metadata as code (§8): the `store/<variant>/{android,ios}` tree, dry-run
  diffs in PRs, CODEOWNERS privacy/legal on the protected files, the
  privacy accuracy check against the SDK register, and the policy
  checklists (Appendix D).

## 5. What to check in gates, evidence and distribution

- Device-lab runs on the real Low/Mid/High pool with results compared
  against budgets; store pre-checks before submission (§5).
- The evidence bundle is produced and sealed per release (§11): artifacts
  + hashes, symbols, SBOM, provenance, test/perf/device-lab reports,
  store-form and entitlement diffs, approvals, rollout log.
- Enterprise/alternative channels follow §10: no shared credentials,
  sideloads for internal QA only with a distinct key, alternative stores
  by ADR.

## 6. Procedure

1. **Scan, then read.** Run `python3 lints/engine.py <workflows>`; note
   every report as a finding. Then read the rest of the release layer —
   signing custody, store forms, rollout configs — the engine only sees
   the workflow surface.
2. **Trace one credential.** Pick a store credential and follow it: §2.3
   inventory entry → secret manager → the release job that consumes it →
   the build jobs that must never see it. A literal, a repo file, or a
   build-runner presence is a must-fix finding (§2.3, §3, §13).
3. **Trace one rollout.** From the submit step, follow the percent ladder
   and ask, at each stage: which gate waved it through, who can pause, and
   what the kill switch covers. A 100% first stage or an unpausable halt is
   a must-fix finding (§7).
4. **Trace one OTA ask.** Any "ship it via OTA" request resolves to: is it
   JS/assets only, which channel and runtime version, what staged
   percentage and rollback. A native or permission change dressed as OTA is
   a must-fix finding (§7.5, §14).
5. **Write the report** (section 7). Cite `file:line`, the rule it breaks
   with the play section, and the smallest fix. Do not rewrite the files.
6. **End with what is already right.** Name the contract rules the pipeline
   already meets, so the reader calibrates the findings.

## 7. Report format

```markdown
# Review: <release workflow, signing setup, or release layer>

Must fix
1. <finding> — <file:line> breaks <rule (play §N)>:
   <the smallest fix>

Should fix
2. ...

Consider
3. ...

What the pipeline already does well
- <contract rules it meets>
```

Every finding gets a location, a rule citation with the play section, and a
fix. Group repeated issues (twelve steps using hand-set build numbers are
one finding with a list of files). Mark dated claims — store floors, SDK
floors, deadline dates — with `(verify)` where the play does.

[`examples/review-mobile-release.md`](../../examples/review-mobile-release.md)
is the **canonical report shape**: mirror its section order (Verdict, Must
fix, Should fix, Consider, What the pipeline already does well) and its
finding anatomy (heading with `file:line` and the play sections, quoted
snippet, consequence, smallest fix). Engine findings are **element-anchored**
where the workflow surface carries a key (the env entry, the `runs-on:`
line, the job key); strings inside step scripts anchor at the step's key
line.

## 8. Anti-pattern cheat sheet (§14)

Reject in review: keys on laptops or in repos; manual console releases;
hand-set build numbers; submitting without Low-tier device-lab results;
OTA changing native behavior or permissions; 100% flips; ad hoc store
forms; shared records/credentials across variants; deadlines ignored until
rejection; no kill switches; symbols missing before rollout; one person
holding admin and release rights.

See [`examples/review-mobile-release.md`](../../examples/review-mobile-release.md)
for a full worked report on a plausible flawed release pipeline.
