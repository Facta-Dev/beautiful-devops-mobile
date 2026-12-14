---
name: devops-mobile-best-practices
description: >-
  Build and run the mobile release layer for a product: signing custody
  (Play App Signing, App Store Connect API signing, upload keys in a secret
  manager), CI runners and release pipelines, one variant = one app record =
  one pipeline (Game, Market, Avatar), generated monotonic version numbers,
  pre-submit policy lint, device-lab gates on the real Low/Mid/High pool,
  store metadata and privacy declarations as code, staged rollout with halt
  criteria, remote kill switches, OTA for JS-only fixes with channels and
  runtime versions, and an evidence bundle per release. Use this skill
  whenever you add or change a release workflow, a signing setup, store
  metadata or privacy declarations, a rollout config, an OTA channel, or a
  runbook, or when someone asks whether a mobile release pipeline is
  production-ready. Synthesized from the facta mobile release play.
---

# Mobile release best practices

> Playbook set: start with
> [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> the catalog, precedence and cross-playbook invariants — then
> [`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md),
> which this skill restates (mirrored verbatim in this repo at
> `playbooks/PLAYBOOK_DEVOPS_MOBILE.md`). It specializes
> [`PLAYBOOK_DEVOPS_INFRA.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_INFRA.md)
> (build once, sign, promote, evidence) and implements the release sections
> of the store requirement playbooks: `PLAYBOOK_FRONTEND_MOBILE.md` §18,
> `PLAYBOOK_MOBILE_ANDROID_KOTLIN.md` §18, `PLAYBOOK_MOBILE_IOS_SWIFT.md`
> §18. `§N` cites a play section. Dated claims the play marks carry that
> mark: store floors and deadlines (`targetSdk`, the 16 KB page-size
> enforcement, the Xcode floor) are pinned and verified at adoption, not
> memorized.

This skill teaches the contract a mobile release layer must satisfy before
its first store submission. Deeper digests live in `references/`:

- [`credentials-and-signing.md`](references/credentials-and-signing.md) —
  accounts, roles, the credential inventory, signing and provisioning (§2,
  §3).
- [`build-pipeline-and-gates.md`](references/build-pipeline-and-gates.md) —
  runners, the variant matrix, version stamping, build outputs, pre-submit
  lint, quality gates, release trains (§4–§6).
- [`rollout-ota-and-containment.md`](references/rollout-ota-and-containment.md) —
  staged rollout, halting criteria, the containment toolbox, OTA policy, and
  the release runbooks (§7, §12).
- [`metadata-observability-distribution.md`](references/metadata-observability-distribution.md) —
  store metadata as code, privacy accuracy, observability, enterprise and
  alternative distribution (§8–§10).
- [`review-checklist.md`](references/review-checklist.md) — security and
  compliance, anti-patterns, the DoD and checklists, and the appendices the
  review calls artifacts of record (§11, §14, §15, Appendices A–E).

## 1. The nine rules that carry the play (preamble)

1. **Stores cannot be rolled back, so prevention and containment are the
   strategy** (§1): rigorous pre-submit gates, staged rollout with halt
   criteria, remote kill switches, OTA for JS-only fixes, and a fast
   forward-fix path.
2. **One variant = one app record = one pipeline** (§1, §2.1): Game, Market
   and Avatar have separate bundle IDs, credentials, entitlements, listings
   and dashboards, produced by one reusable workflow.
3. **Signing keys never touch developer machines or build runners' disks**
   (§1, §2.3, §3): upload keys and store API keys live in a secret
   manager/HSM and are used by an isolated, approval-gated release job.
4. **Version numbers are generated, monotonic and traceable** (§1, §4.3,
   D8): marketing version from the tag, build number from the pipeline
   counter, both embedded in diagnostics.
5. **Test on real devices, including the Low pool, before any store
   submission** (§1, §5): performance and crash gates are release criteria,
   not afterthoughts.
6. **Store metadata, privacy declarations and entitlements are code** (§1,
   §8), reviewed by privacy/legal owners and diffed in every release.
7. **OTA is for JS/assets only** (§1, §7.5): within store policy, behind
   channels, runtime versions and staged rollout; never native code,
   permissions or entitlements.
8. **Humans own submissions and escalations** (§1, §13): new permissions,
   background location, payments, age ratings; agents prepare and verify.
9. **Every release produces an evidence bundle** (§1, §11): builds, symbols,
   SBOM, test/perf results, store-form diffs, approvals, rollout log.

## 2. Decisions up front (§1)

The play resolves twelve decisions as ADRs (§1, D1–D12). A new pipeline
inherits them rather than re-deriving them: GitHub Actions with reusable
workflows per platform (D1); fastlane or direct store APIs, EAS for Expo (D2);
Play App Signing with the upload key in a locked secret store (D3);
cloud-managed iOS signing via the App Store Connect API (D4); Android's
internal → closed → open → production tracks, iOS TestFlight internal →
external → phased release (D5); EAS Update channels + runtime versions (D6);
metadata as code via `deliver`/`supply` or direct API (D7); marketing version
from the tag and build number from the pipeline (D8); a real Low/Mid/High
device pool plus a cloud farm (D9); health gates from vitals and metrics
(D10); enterprise channels by managed stores and MDM (D11); release trains
every ~2 weeks with a hotfix path outside the train (D12).

## 3. Deliverables, accounts and credentials (§2)

- One variant, one app record (§2.1): package/bundle ID, credentials,
  entitlements, push config, associated-domain files, store listing and
  dashboards are per variant — Game additionally ships Play Asset Delivery
  packs, Avatar too, Market builds small; every variant keeps dSYMs and
  Android `mapping.txt` plus native symbols, and an EAS Update channel if RN.
- Organization-owned store accounts (§2.2): Apple Developer Program and
  Google Play Console owned by the company; 2FA/passkeys mandatory,
  hardware keys for admins; least-privilege roles (2–3 admins; App
  Manager/Developer for automation; Play permissions split); separation of
  duties between building and releasing; account-recovery procedures and a
  compromise runbook.
- The credential inventory (§2.3) names each credential, its owner and its
  rotation: the App Store Connect API key with the minimum role, the
  distribution certificate/profiles with 30/14/7-day expiry alerts, the Play
  Developer API service account limited to release management, the upload
  keystore in KMS/HSM with a documented reset, the EAS robot token, crash
  and symbol upload tokens, SDK keys restricted by package/bundle ID and
  signing cert hashes. Push credentials (APNs/FCM) live in the backend, not
  the mobile pipeline. **No credentials in repositories, build logs or
  artifacts**; build logs scrub secrets and PR workflows never receive them.
  The engine's `no-inline-secrets` rule is the Git surface of this.

## 4. Signing and provisioning (§3)

- **Android** (§3.1): Play App Signing enabled; the pipeline signs the AAB
  with the upload key held in the secret store (in memory only) and uploads
  through the Play Developer API; the upload key's certificate fingerprint
  is documented with the upload-key reset procedure; per-variant
  Maps/OAuth/Firebase keys are restricted to the app signing certificate
  SHA-256.
- **iOS** (§3.2): cloud-managed signing driven by the App Store Connect API
  (or fastlane `match` against an encrypted repo only the release job reads);
  no certificates on developer laptops for releases; entitlement and Info
  diffs are generated from the build and reviewed by CODEOWNERS
  (security/privacy) every release; expiry monitoring for certificates,
  profiles, push keys and associated-domain files; TestFlight uses the same
  signing path as production.
- **React Native / Expo** (§3.3): EAS credentials service or self-managed
  by ADR; config plugins in Git; **OTA bundles are signed and constrained by
  runtime version**.

## 5. The build pipeline (§4)

- Runners and toolchains are pinned (§4.1): ephemeral Apple-silicon macOS
  runners with a pinned Xcode, Linux runners with pinned JDK/Gradle/AGP and
  dependency verification, RN/Expo with pinned Node/pnpm, `expo-doctor`,
  frozen lockfiles and prebuilds in CI. Release/signing jobs run on
  separate, restricted runners; **build jobs have no store credentials**.
- One reusable workflow, parameterized by variant and platform (§4.2):
  checkout → toolchain → frozen dependency install → lint/tests → version
  stamping → build → sign (release job only) → symbols → SBOM → artifacts.
- Versioning (§4.3): marketing version from the tag (`mobile-market/v2.4.0`),
  build number = pipeline counter for `versionCode` and `CFBundleVersion`,
  monotonic and never reused, both embedded in diagnostics; RN/Expo
  `runtimeVersion` ties OTA bundles to the native fingerprint.
- Outputs retained per build (§4.4): AAB/IPA, dSYMs, `mapping.txt` and
  native symbols, source maps, SBOM, size report, permission/entitlement
  diff, 16 KB alignment report, privacy-manifest report, build provenance
  attestation; symbols land at the crash service **before** the store
  submission.
- Pre-submit policy lint, blocking (§4.5 and Appendix D): store floors
  (`targetSdk`, the accepted Xcode/SDK), 16 KB alignment for every `.so`,
  billing library/StoreKit config, merged-manifest and entitlement diffs
  with foreground-service types declared, specific usage strings and minimal
  background modes, privacy declarations matched against the SDK register
  (Data Safety, privacy manifests, required-reason APIs), account deletion
  and Sign in with Apple paths, review readiness (demo account, test
  instructions, location simulation steps for Game), and size budgets. The
  engine codifies the pipeline half: see [`lints/`](../../lints/engine.py)
  (rules `no-inline-secrets`, `signing-job-isolated`,
  `build-number-generated`, `toolchain-pinned`, `rollout-staged`,
  `submit-needs-gates`), each mapping 1:1 to a section above.

## 6. Quality gates before any store (§5)

Automated checks (unit, contract, UI, architecture, SAST/SCA/secrets, SBOM,
accessibility) run with the device lab: nightly and release-candidate runs
on the real **Low/Mid/High pool** plus a cloud farm, covering cold/warm
start, scroll jank, memory, battery and thermal (Game), scene frame time
(3D), push delivery, deep links, offline/slow network, location simulation,
and audio route changes, compared against budgets. Store pre-checks run
before submission: Play's pre-launch report, TestFlight processing, App
Store validation. MobSF-class scans, artifact secrets scans, binary
hardening checks, network security config/ATS review, and Play
Integrity/App Attest configuration verification close the security slice.
Upgrade tests install N−1 → update to N preserving data and tokens.
Failures block the release candidate; waivers have owner and expiry.

## 7. Trunk, trains and hotfixes (§6)

Trunk-based development with flags on; release-candidate tags
`mobile-<variant>/vX.Y.Z-rc.N` move internal testing → beta → staged
production; trains (e.g., every 2 weeks) freeze risky changes behind flags
default off, with release-manager rotation and a go/no-go checklist. Store
lead times are planned in (review durations vary); features needing new
permissions, entitlements or declarations submit early. Release notes are
generated from the changelog and reviewed for accuracy and localization.
Hotfixes patch-tag and take expedited gates; JS-only fixes also route
through OTA when policy-compliant.

## 8. Rollout, halting and containment (§7)

- Android (§7.1): internal testing on every RC → closed/open cohorts →
  **staged production 1% → 5% → 20% → 50% → 100%** through the Play
  Developer API (`userFraction`) with bake times, halting at any stage and
  managed publishing for go-live control; Play Asset Delivery packs version
  with the AAB; in-app updates driven by remote `minSupportedVersion`.
- iOS (§7.2): TestFlight internal on every RC → external per variant/market
  → **7-day phased release, paused when gates fail**, with manual release
  control and expedited review reserved for critical fixes.
- Halting criteria (§7.3): crash-free users/sessions below threshold, ANR
  rates, startup/jank regressions, auth/IAP/push failure spikes, store
  review anomalies, security issues — **missing metrics halt promotion**,
  and halting never depends on one person: on-call can pause.
- Containment (§7.4): remote config/kill switches for risky features;
  backend `upgrade-required` gates; OTA fixes for JS-only patches; the
  forward-fix release through the hotfix path; store actions (halt, pause,
  remove from sale as last resort).
- OTA policy (§7.5): allowed for JS bundle and asset changes compatible
  with the installed runtime version; **forbidden: native dependencies, new
  permissions/entitlements, changes that alter reviewed functionality**;
  channels `staging`/`production` with staged percentages, health gating and
  rollback by republishing; every update tied to a commit/tag, signed, with
  evidence; incompatible binaries ignore the update.

## 9. Store metadata, privacy and compliance as code (§8)

Store forms live in the repo at
`store/<variant>/{android,ios}/metadata/<locale>/` with title, descriptions,
release notes, screenshots, and the `privacy/` (Data Safety, App Privacy
answers), `age-rating/`, `review-notes.md` (demo credentials in the secret
store, not in Git) and `permissions-justifications.md` surfaces. Upload
through fastlane `deliver`/`supply` or the store APIs with a **dry-run diff
in PRs**; CODEOWNERS include privacy/legal for the privacy/age/payment
files. The privacy accuracy check compares declared collection with the
SDK/dependency register and permission manifests — a new SDK or permission
needs an updated declaration before the build ships. Policy checklists
(Sign in with Apple, account deletion, digital-goods billing, UGC/AI
moderation, age rating, loot-box odds, background location justification,
foreground-service types) are checked per release; strings, metadata and
screenshots localize through a controlled workflow.

## 10. Observability and health gates (§9)

Every signal the play lists lands per variant and per platform, labeled
with the device tier: crash-free users/sessions, ANR, startup, jank, memory
(Crashlytics/Sentry/Play vitals/App Store metrics/MetricKit/Macrobenchmark
in CI); funnels (onboarding → registration → verification → first value;
checkout); push delivery/open rates and token churn; IAP success by store
and country; API error rates by app version with `upgrade-required`
counts; store review trends per version; and the release marker (version,
build, rollout stage) on every dashboard. Alerts route to the mobile
on-call, and every alert links to the halting runbook.

## 11. Enterprise and alternative distribution (§10)

Managed Google Play private apps for Android Enterprise fleets, Apple
Business Manager custom apps/unlisted for B2B, TestFlight and Firebase App
Distribution for internal and partner testers with audited access lists,
MDM-managed configuration with a documented schema, alternative stores only
by ADR and never with shared credentials, and direct APK sideloads for
internal QA only, signed with a distinct internal key. Staged rollout still
applies to managed channels.

## 12. Security, compliance, evidence (§11)

Gradle dependency verification, SwiftPM resolved pins, npm lockfile with a
cooldown for fresh versions, SBOM per build, and the SDK inventory feeding
the privacy declarations. Store/signing credentials only in the release
job; build logs scrubbed; artifacts scanned. The evidence bundle (§11,
§2.1): artifacts + hashes, symbols, SBOM, provenance, test/perf/device-lab
reports, store-form and entitlement diffs, approvals, rollout log, plus
crash/vitals snapshots at each rollout stage. CRA: vulnerability handling,
SBOM and security-update delivery are pipeline outputs (reporting from
2026-09-11, most other duties 2027-12-11 — confirm scope with counsel).
New permissions, entitlements, background modes, payment flows and
age-rating changes need security/privacy approval before submission.

## 13. Anti-patterns (§14)

Reject in review: upload keystores or App Store keys on developer laptops
or in repos; manual console releases; hand-set build numbers; submitting
without device-lab results on Low-tier devices; OTA that changes native
behavior, permissions or reviewed functionality; rolling out 100% at once;
store forms edited ad hoc; one app record or credentials shared across
variants; store-policy deadlines ignored until rejection; no kill switches
for risky features; symbols/mappings missing before rollout; one person
holding store admin and release rights.

## 14. Definition of done (§15)

A new variant/platform pipeline is done when (§15.1): app record, bundle ID,
credentials, entitlements, push config and associated-domain files are
separate; the reusable workflow pins toolchains with frozen deps and a
generated version/build number; signing runs via Play App Signing/upload key
and cloud-managed iOS signing with secrets in KMS/secret store and expiry
alerts; the pre-submit lint, device-lab gates, upgrade tests and store
pre-checks are wired; symbols/SBOM/size/permission/entitlement diffs generate
automatically; metadata and privacy declarations are code with CODEOWNERS
review; staged rollout/phased release have gates and kill switches tested
(with the OTA policy enforced if RN); dashboards, alerts, runbooks and the
evidence bundle exist. Per release (§15.2): RC from the tag, gates green
with owned waivers, forms/entitlements approved by privacy/security, rollout
started at 1–5% with health reviewed per stage and the kill switch verified,
evidence sealed. Quarterly (§15.3): rotate store/API/signing credentials and
test recovery, review store-policy changes, drill halting a rollout and a
kill switch and an OTA rollback and an upload-key reset rehearsal, refresh
device tier thresholds. The full checklists and the appendix artifacts live
in [`review-checklist.md`](references/review-checklist.md); run
[`devops-mobile-review`](../devops-mobile-review/SKILL.md) against them.

## 15. Worked example

A compliant release workflow skeleton (the play's Appendix C shape,
validated by this repo's policy engine):

```yaml
name: mobile-release
on:
  push:
    tags: ["mobile-market/v*"]
permissions:
  contents: read
jobs:
  build-android:
    runs-on: ubuntu-24.04
    steps:
      - name: Build the AAB without store credentials
        run: scripts/release/build --no-signing
  build-ios:
    runs-on: macos-26
    steps:
      - name: Archive without upload
        run: scripts/release/archive --no-upload
  device-lab:
    needs: [build-android, build-ios]
    steps:
      - name: Gate on the real Low/Mid/High pool
        run: scripts/device-lab gate --tiers low,mid,high
  release:
    runs-on: ubuntu-24.04
    needs: [device-lab]
    environment: mobile-release
    env:
      ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}
      PLAY_SERVICE_ACCOUNT_JSON: ${{ secrets.PLAY_SERVICE_ACCOUNT_JSON }}
      BUILD_NUMBER: ${{ github.run_number }}
    steps:
      - name: Submit the staged Android rollout
        run: fastlane android upload_to_play_store track: production rollout: "0.01" release_status: draft
      - name: Submit the phased iOS release
        run: fastlane ios deliver(submit_for_review: true, phased_release: true)
```

The secret references, the credential-free build jobs, the protected
`mobile-release` environment, the pipeline-driven `BUILD_NUMBER`, the pinned
runners, the `device-lab` gate between build and submission, and the staged
1% / phased first steps are §2.3, §4.1, §4.3, §5, and §7 requirements the
engine enforces — not style preferences. The staged fractions grow only
through the halting criteria of §7.3: no gate, no promotion.
