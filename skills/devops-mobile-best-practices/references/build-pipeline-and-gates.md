# Build pipeline, versioning and gates (play §4, §5, §6)

Digest of [`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
§4 (build pipeline), §5 (quality gates), §6 (branching and release trains):
how a tag becomes signed, verified artifacts ready for a store, and how one
variant × one platform stays one pipeline.

## Runners and toolchains (§4.1)

| Concern | Standard |
|---|---|
| iOS | Ephemeral Apple-silicon macOS runners; **pinned Xcode** (27.x for new SDK, 26.x while the floor applies) and macOS; SwiftPM `Package.resolved` committed; project generated from the manifest; no GUI-only settings |
| Android | Linux runners; pinned JDK/Gradle/AGP; Gradle dependency verification and configuration/build cache keyed on lockfiles; release builds never restore PR-written caches |
| RN/Expo | Pinned Node/pnpm, `expo-doctor`, frozen lockfile, `--ignore-scripts` by default, prebuild in CI; EAS Build or self-hosted runners |
| Isolation | Release/signing jobs on **separate, restricted runners**; build jobs have no store credentials |

The engine's `toolchain-pinned` rule is the machine surface: a workflow's
runner labels are version pins, not `macos-latest` floats (Appendix C pins
`ubuntu-24.04` and `macos-26`; the toolchain versions themselves are dated
claims pinned at adoption, where the play carries its `(verify)` marks).

## One reusable workflow, many variants (§4.2)

One parameterized workflow, `variant ∈ {game, market, avatar}` and
`platform ∈ {android, ios}`, shared steps: checkout → toolchain →
dependency install (frozen) → lint/tests → version stamping → build → sign
(release job only) → symbols → SBOM → artifacts.

## Version numbers are generated (§4.3, D8)

Marketing version from the tag (`mobile-market/v2.4.0`); **build number =
pipeline counter** (the run number, scaled per variant) for Android
`versionCode` and iOS `CFBundleVersion`; monotonic, never reused, both
embedded in diagnostics. Hand-set build numbers collide and reject uploads
(§14). The `build-number-generated` rule encodes the machine check: a
literal `BUILD_NUMBER` in pipeline env is the finding, and the pipeline
expression (`${{ github.run_number }}`) is not. RN/Expo `runtimeVersion` ties
OTA bundles to the native fingerprint so updates never reach incompatible
binaries.

## What every build retains (§4.4)

AAB/IPA, dSYMs, Android `mapping.txt` and native symbols, source maps (RN),
SBOM (CycloneDX from Gradle/SwiftPM/npm), size report per ABI/device, the
permission/entitlement diff, the 16 KB alignment report, the privacy
manifest report, and a build provenance attestation. Symbols and mappings
upload to the crash service **before** the store submission — unreadable
crash reports are the §14 anti-pattern.

## Pre-submit policy lint (§4.5, Appendix D — blocking)

| Check | Android | iOS |
|---|---|---|
| Toolchain/target | `targetSdk` meets the Play floor; `compileSdk` per playbook | a store-accepted Xcode/SDK |
| Native libraries | **16 KB page-size** alignment for every `.so` | n/a |
| Billing | Play Billing Library at the required major | StoreKit entitlements/products configured |
| Permissions/entitlements | merged manifest diff vs register; no unexpected sensitive permissions; foreground-service types declared | Info.plist usage strings specific; background modes limited; entitlements diff |
| Privacy | Data safety form matches SDK/data behavior | `PrivacyInfo.xcprivacy` for app + SDKs; nutrition labels match; required-reason APIs declared |
| Account/UGC/AI | account deletion path; reporting/blocking; AI disclosure | same |
| Login | Credential Manager/passkeys config | **Sign in with Apple** present when other social logins exist |
| Review readiness | demo account, test instructions, location simulation steps (Game) | same |
| Size/budgets | download size per device within budget | App thinning size within budget |

Failures block the release candidate; §14 rejects the deadlines-ignored-until-rejection row.

## Quality gates before any store (§5)

Automated (unit/ViewModel, contract, UI, architecture, SAST/SCA/secrets,
dependency/SBOM, accessibility) plus the **device lab**: nightly and
release-candidate runs on the real Low/Mid/High pool and a cloud farm —
cold/warm start, scroll jank, memory, battery and thermal (Game), scene
frame time (3D), push delivery, deep links, offline/slow network, location
simulation, audio routes — against budgets. Store pre-checks: Play's
pre-launch report, TestFlight processing, App Store validation via
`xcrun`/Transporter. Security scans of the MobSF class, secrets scans of
artifacts, binary hardening checks, network security config/ATS review, and
Play Integrity/App Attest configuration verification. Upgrade tests install
N−1 → update to N preserving data/tokens/migrations.
**Failures block the release candidate**; waivers carry owner and expiry.
The engine's `submit-needs-gates` rule is the graph shape: a submission job
depends on a gates job (`needs: [device-lab]`), never submits blind.

## Trains and the hotfix path (§6)

Trunk with flags on; RC tags `mobile-<variant>/vX.Y.Z-rc.N`;
internal testing → beta → staged production; cadence around every 2 weeks
with code freeze for risky changes, flags default off, release-manager
rotation, and the go/no-go checklist. Store review lead times are planned
into the train (buffered, and features needing new permissions or
declarations submit early). Release notes generate from the changelog and
are reviewed for accuracy and localization. Hotfixes: PR to main → patch
tag → expedited gates → targeted staged rollout, or OTA when the fix is
JS-only and policy-compliant (§7.5).
