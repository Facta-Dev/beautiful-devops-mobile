# Review checklist (play §11, §14, §15, Appendices A–E)

Digest of [`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
§11 (security and compliance), §14 (anti-patterns), §15 (definition of done
and checklists), and the appendices the review calls artifacts of record.
The [`devops-mobile-review`](../../devops-mobile-review/SKILL.md) and
[`devops-mobile-port`](../../devops-mobile-port/SKILL.md) skills
operationalize this digest.

## Security and compliance (§11)

- **Supply chain**: Gradle dependency verification; SwiftPM resolved pins;
  npm lockfile + cooldown for fresh versions; SBOM per build; the
  third-party SDK inventory feeds the privacy declarations (`SECURITY` §11,
  `AUDIT` §12).
- **Secrets**: store/signing credentials only in the release job; build
  logs scrubbed; artifacts scanned for secrets; push provider credentials
  live in the backend.
- **Evidence bundle**: artifacts + hashes, symbols, SBOM, provenance,
  test/perf/device-lab reports, store-form and entitlement diffs, approvals,
  rollout log, crash/vitals snapshots at each stage (§11, §2.1 §4.4).
- **CRA**: distributed apps are products with digital elements for EU
  purposes (confirm with counsel); vulnerability handling, SBOM and
  security-update delivery are pipeline outputs; reporting obligations from
  2026-09-11, most others from 2027-12-11.
- **Change control**: new permissions, entitlements, background modes,
  payment flows and age-rating changes need security/privacy approval
  before submission.

## Anti-patterns (§14) — reject in review

| Anti-pattern | Why it fails |
|---|---|
| Upload keystore/App Store keys on developer laptops or in repos | key theft; account takeover |
| Manual console builds/submissions for releases | unreproducible, unaudited |
| Build numbers set by hand | collisions and rejected uploads |
| Submitting without device-lab results on Low-tier devices | field crashes and ANRs |
| Using OTA to change native behavior, permissions or reviewed functionality | store policy violation, crashes |
| Rolling out 100% at once | no containment |
| Privacy/Data safety forms edited ad hoc | misdeclaration and rejection |
| Sharing one app record/credentials across variants | blast radius and entitlement confusion |
| Ignoring store policy deadlines until rejection | emergency releases |
| No kill switches/remote config for risky features | no mitigation after release |
| Symbols/mappings not uploaded before rollout | unreadable crash reports |
| Single person holds store admin and release rights | fraud/compromise risk |

## Definition of done (§15)

### New variant/platform pipeline DoD (§15.1)

- Separate app record, bundle ID, credentials, entitlements, push config,
  associated-domain files.
- Reusable workflow with frozen deps, pinned toolchains, generated
  version/build number, isolated release job.
- Signing via Play App Signing/upload key and cloud-managed iOS signing;
  secrets in KMS/secret store; expiry alerts.
- Pre-submit policy lint, device-lab gates (Low/Mid/High), upgrade tests,
  store pre-checks.
- Symbols/mappings/source maps uploaded automatically; SBOM,
  size/permission/entitlement diffs generated.
- Metadata and privacy declarations as code with CODEOWNERS review.
- Staged rollout/phased release configured with gates; kill switches and
  remote config tested; OTA policy (if RN) enforced.
- Dashboards, alerts and runbooks in place; evidence bundle produced.

### Per-release checklist (§15.2)

- RC built from the tag; version/build verified; artifacts signed in the
  release job.
- All gates green on devices; waivers carry owner and expiry.
- Store forms/entitlements diff approved by privacy/security; release notes
  reviewed.
- Rollout started at 1–5%; health reviewed at each stage; the kill switch
  verified.
- Evidence bundle sealed; retrospective items logged.

### Quarterly checklist (§15.3)

- Rotate store/API/signing credentials; review roles and access; test the
  account-recovery procedures.
- Review store-policy changes and deadlines; update the lint rules.
- Drill: halt a staged rollout, run a kill switch, publish an OTA rollback,
  perform an upload-key reset rehearsal in a sandbox account.
- Refresh the device pool and tier thresholds from field data.

## The appendix artifacts

A review asks for these by name; each is an artifact of record, not a
sketch:

- **fastlane release/promote sketches** (Appendix A): the Android
  `upload_to_play_store` release lane with `rollout: "0.01"` and
  `release_status: draft`, and the `promote_rollout` lane that moves the
  fraction only; the iOS lane that builds with the ASC API key and submits
  for review with `submit_for_review: true`
  (`automatic_release: false`, `phased_release: true`).
- **`eas.json` and the OTA channels** (Appendix B): builds carry channels
  (production/staging) and the app's version source; OTA publishes follow
  §7.5 — runtime-version-constrained, staged, rollback by republish, never
  native changes.
- **The release workflow skeleton** (Appendix C): build (no signing) →
  device-lab gate → release in the `mobile-production`-style protected
  environment with secrets only there; the engine's
  `submit-needs-gates`, `signing-job-isolated` and
  `build-number-generated` rules check this shape.
- **The store policy lint checklist** (Appendix D): the Android/iOS/Both
  rows from the play — the blocking §4.5 surface.
- **The support matrix** (Appendix E): per variant/platform, min OS,
  distribution channel, tracks/phases, OTA, kill switches and health
  thresholds.

## Machine-checkable subset

The policy pack in [`lints/`](../../../lints/engine.py) proves, from
fixtures, that the review's mechanical rules fire:

| Rule | Play section |
|---|---|
| `no-inline-secrets` | §2.3 no credentials in repositories |
| `signing-job-isolated` | §4.1 release isolation, §13 forbidden-row shape |
| `build-number-generated` | §4.3, D8 |
| `toolchain-pinned` | §4.1 pinned runners/toolchains |
| `rollout-staged` | §7.1 staged entry, §14 100%-at-once row |
| `submit-needs-gates` | §5 gates before submission, Appendix C |

Every rule maps 1:1 to a play section and ports to another CI policy
engine; the harness is the proof the rules fire. Everything else in this
digest needs a human reading — entitlement diffs, device-lab results,
evidence bundles, OTA provenance.

## Working a review diff (§14, §15)

Run the mechanical layer first (`python3 lints/engine.py <workflow files>`
— the table above is what fires), then read what the engine cannot see:
credential custody beyond env names, the entitlement/permission diffs,
device-lab evidence, metadata provenance, and the §15.3 drill state for the
pipeline the diff touches. Rank by §2 of the review skill (credential
leakage, containment, policy compliance...), group repeats, cite
`file:line` plus the play section on every finding, and end with the rules
the change already satisfies.

## Evidence the checklist produces

Each DoD line leaves an artifact, and the quarterly review re-runs against
artifacts, not intentions: the evidence bundle (§11) is sealed per release,
the waiver list shows owner and expiry rather than permanent exceptions,
the drill log (§15.3) names the last halt/kill-switch/OTA-rollback/upload-key
rehearsal dates, and the rollout log records each stage promotion with the
metrics that waved it through. A checklist row without its artifact is the
§14 "manual console releases" cousin: unaudited and unreproducible.
