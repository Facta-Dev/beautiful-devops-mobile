---
name: devops-mobile-port
description: >-
  Port an existing mobile release pipeline onto the facta mobile release
  contract: manual console releases into an isolated, approval-gated release
  job, hand-set build numbers into pipeline-generated version numbers,
  laptop-held signing keys into the secret manager, ad hoc store forms into
  metadata as code, 100% flips into staged rollouts with halting criteria,
  and unmanaged OTA into channels with runtime versions and rollback —
  porting tests and the containment drill first, then writing a PORTING.md.
  Use whenever the user asks to adopt the release contract, move a release
  pipeline into CI as code, or migrate a hand-rolled mobile release process,
  even if they don't say "port". Pairs with the devops-mobile-best-practices
  skill.
---

# Mobile release port

The goal is the release pipeline the play would have produced for the same
app: everything reproducible from Git, signing custody in the secret
manager, generated version numbers, staged rollout with halt criteria,
store forms as code — with the same observable behavior during the
migration, and the containment story ported first. The deliverable is a
working pipeline plus a `PORTING.md`, not a half-migrated one.

> Playbook set: start with
> [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> then
> [`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
> (mirrored verbatim at `playbooks/PLAYBOOK_DEVOPS_MOBILE.md`). `§N` cites
> the play section. Porting discipline (port behavior before convenience,
> tests first, record what changed) follows the same practice the other
> Beautiful port skills use.

## 1. Before the port

- **Inventory what exists.** List every release surface and its management
  state: CI-managed, console-clicked, laptop-held (keys, keystores),
  hand-edited store forms, ad hoc OTA. The inventory decides the port
  order; the manual-console anti-pattern (§14: manual console
  builds/submissions for releases) and the generated-version rule (§4.3)
  are the end state.
- **Order by risk.** Laptop-held signing keys and literal credentials come
  first (§2.3/§3 custody is the top review tier); then the submission gates
  (§5); then rollout containment (§7); then metadata as code (§8); then the
  rest. Never change what ships to users in the same step that changes how
  it is released.
- **Snap a baseline.** Before touching anything: the current
  version/build scheme, where symbols and mappings land, the last
  device-lab results, the current rollout shape, the last store-form diff,
  and the last drill dates. The containment story ports first (§7.3, §12):
  a migration that loses the halt-and-rollback path fails the port.

## 2. Port credentials and signing (§2, §3)

- **Custody before cut-over.** Move upload keys, distribution material and
  store API keys into the secret manager/HSM used by an isolated,
  approval-gated release job (§2.3, §3.1, §3.2). No key survives a port on
  a laptop, a repo file, or a build runner disk. Rotate everything the
  migration ever read; a port is assumed to leak what it touches.
- **Play App Signing** (§3.1): enable it, document the upload key
  fingerprint, and record the upload-key reset procedure (§12) before the
  first pipeline release.
- **Cloud-managed iOS signing** (§3.2): drive certificates and profiles
  through the App Store Connect API; retire laptop certificates; wire the
  30/14/7-day expiry alerts.
- **Separation of duties** (§2.2): the people who build are not the people
  who release; release-manager rotation lands during the port, not after.

## 3. Port to the release pipeline (§4)

- **Adopt the pipeline before the tools.** A release workflow in Git, the
  protected environment for the release job, build jobs without store
  credentials (§4.1; the engine's `signing-job-isolated` proves the shape).
- **Version numbers generated** (§4.3): marketing version from the tag,
  build number = pipeline counter; delete every hand-set `versionCode` and
  `CFBundleVersion` source; both values land in diagnostics. The engine's
  `build-number-generated` rule guards the regressions.
- **Pin the toolchain** (§4.1): runner labels, Xcode, JDK/Gradle/AGP,
  Node/pnpm with frozen lockfiles; the engine's `toolchain-pinned` rule
  guards the pins. Every pin records its registry source and resolution
  date so a later audit can re-verify.
- **Outputs retained** (§4.4): symbols/mappings/source maps upload before
  the submission; SBOM, size, permission/entitlement diffs, and provenance
  join the artifacts.
- **One reusable workflow** (§4.2) parameterized by variant and platform;
  per-variant app records, credentials and listings — never a shared
  record (§2.1, §14).

## 4. Port the gates (§5)

- **Device lab before submission.** Wire the Low/Mid/High pool runs and
  the store pre-checks; make the submission job depend on the gates job
  (§5; the engine's `submit-needs-gates` rule). Store pre-checks: Play
  pre-launch report, TestFlight processing, App Store validation.
- **Security scans** (§5, §11): MobSF-class scans, artifact secrets scans,
  binary hardening checks, network security config/ATS review, Play
  Integrity/App Attest configuration verification; upgrade tests N−1 → N.
- **Gates are blocking** (§5): failures block the release candidate;
  waivers carry owner and expiry — a waiver without them is a §14
  deadlines-ignored row in disguise.

## 5. Port rollout and containment (§7)

- **Staged entry, always** (§7.1/§7.2): replace 100% flips with the
  `userFraction` ladder (1% → 5% → 20% → 50% → 100%) and the phased iOS
  release; the engine's `rollout-staged` rule encodes the entry point.
- **Halting and containment** (§7.3, §7.4): halt criteria wired to the
  dashboards with on-call pause; kill switches/remote config for the risky
  features verified in the port, not presumed; the backend
  `upgrade-required` gate in place.
- **OTA into channels** (§7.5): staging/production channels, staged
  percentages, health gating, rollback by republish, runtime-version
  constraints, updates tied to commit/tag with evidence. Any ad hoc OTA
  path that could carry native changes dies in the port.

## 6. Port store metadata and privacy declarations (§8)

- Forms, privacy declarations, age ratings, review notes and permission
  justifications move into the `store/<variant>/{android,ios}/metadata/`
  tree; uploads switch to `deliver`/`supply` or the store APIs with the
  dry-run diff in PRs; CODEOWNERS gain privacy/legal on the protected
  files.
- **Rotate the store forms' provenance**: a form edited ad hoc in a store
  console is re-asserted from the repo in the same release that adopts
  metadata as code, so the diff is reviewable going forward (§8, §14).
- The privacy accuracy check lands during the port (§8): declared
  collection vs the SDK/dependency register, with a new SDK or permission
  requiring an updated declaration before the build ships.

## 7. Tests port first, then behavior

- Port the gates job, the halting drill, and the containment toolbox
  before the first pipeline submission: each is the test that proves the
  port works (§5, §7.3, §12).
- Validate ported workflows with this repo's engine and, where available,
  the platform's own tooling (fastlane dry-runs, `xcrun` validation). A
  reviewed dry-run diff in the PR is itself evidence (§8 requires a
  dry-run diff in PRs for store uploads).
- The parity gate compares ported behavior against **real legacy output** —
  the actual rollout logs, the real crash/vitals snapshots — never against
  a hand-written simulation. A number someone typed to stand in for the old
  pipeline's behavior proves nothing.
- A drill that cannot run is **not evidence**: if the halt/kill-switch/OTA
  rollback drill cannot execute yet, the containment checklist stays
  unmarked in PORTING.md with the reason, the owner, and a date. The same
  holds for the source side: no drill, no "tested containment" claim for
  the old path either.

## 8. PORTING.md

Every port ships one:

```markdown
# Porting <the release pipeline> to the contract

## Source state
- inventory of release surfaces and how each was managed
- baseline captured: version scheme, symbol landing, last device-lab
  results, rollout shape, last drill dates

## What changed
- custody moves: keys and store API credentials, rotations
- pipeline shape: release job isolation, generated versions, pins
- gates and rollout: needs graph, staged entry, halt criteria, channels
- metadata: forms as code, CODEOWNERS, privacy accuracy check

## What did not change
- what ships to users: bundle IDs, signatures' observable behavior,
  entitlements (verified how)

## Verification
- engine run: N rules fired on the source workflows, 0 on the ported ones
- containment drill in the new pipeline: halt, kill switch, OTA rollback —
  or, if it could not run, the unmarked claim with reason, owner, and date
- parity gate: compared against real legacy output (captured, not simulated)
- pin provenance: registry sources and resolution dates for toolchains

## Known gaps
- anything not yet under the contract, with an owner and a deadline
```

## 9. Rules of engagement

- Port behavior first, convenience never: the same observable SLIs, the
  same staged ladder, the same loss tolerance after the port.
- No parallel permanent pipelines: migrations use a staged cutover with
  abort criteria, planned like a store release.
- Agents may read, prepare and open PRs (§13); they never approve the
  submission, and they never hold the store credentials of either platform.
- The old management path is removed in the same release that the new one
  passes its drill; anything still released by hand is flagged for deletion
  with a date.
