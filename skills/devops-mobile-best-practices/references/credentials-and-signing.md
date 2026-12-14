# Credentials and signing (play §2, §3)

Digest of [`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
§2 (deliverables, accounts, credentials) and §3 (signing and provisioning):
custody of what lets releases happen, and the identity boundary around it.
These are the controls a release review verifies first — stores cannot be
rolled back (§1), so the credential story is the foundation everything else
stands on.

## One variant, one app record (§2.1)

Game, Market and Avatar are separate app records with separate bundle
IDs/packages, entitlements, push credentials, associated-domain files,
listings and dashboards, produced by one reusable workflow. Deliverables per
variant: AAB with Play Asset Delivery packs (Game, Avatar), the small AAB
(Market), IPAs with Background Assets packs, dSYMs, Android `mapping.txt` and
native symbols, source maps for RN, and an EAS Update channel if the variant
is RN. Sharing one app record or its credentials across variants is the
blast-radius anti-pattern row (§14).

## Organization-owned accounts and roles (§2.2)

The Apple Developer Program and the Google Play Console are owned by the
company, never by an individual; 2FA/passkeys are mandatory with hardware
keys for admins. Roles are least-privilege and split: Apple Account
Holder/Admin limited to 2–3 people, App Manager/Developer roles for release
automation, Play permissions split across release manager, store listing and
financial. **Separation of duties**: the people who build are not the people
who release. Recovery procedures, contacts and legal ownership are
documented, and the account-compromise runbook (§12) exists before it is
needed.

## The credential inventory (§2.3)

Every credential names its owner, its rotation and its surface. The machine
surface is the release pipeline (the engine's `no-inline-secrets` rule):
pipeline `env` blocks reference the environment secrets
(`${{ secrets.ASC_KEY_P8 }}`-shaped), never paste literals, and build jobs
never receive store credentials at all (the `signing-job-isolated` rule and
§13's forbidden `credentials_on_build_runner`).

- App Store Connect API key (`.p8`, key ID, issuer ID): team key with the
  minimum role, rotated, used only by the release job.
- Distribution certificates and profiles: cloud-managed via the API where
  possible, with 30/14/7-day expiry alerts.
- Play Developer API service account: role limited to release management,
  key rotated, never a console owner role.
- Android upload keystore: KMS/HSM or an encrypted secret store, password
  separate, documented reset procedure (§12's upload-key-loss runbook).
- EAS access token: robot user, scoped, rotated.
- Crash/symbol service tokens: scoped to upload.
- Third-party SDK keys: restricted by package/bundle ID and signing cert
  hashes.
- APNs/FCM: held by the notifications service, never the mobile pipeline.

**No credentials in repositories, build logs or artifacts.** Build logs
scrub secrets; PR workflows never receive them.

## Android signing (§3.1)

Play App Signing enabled; the pipeline signs the AAB with the upload key
from the secret store, in memory only, and uploads through the Play
Developer API. The upload key certificate fingerprint is documented; if the
key is lost or compromised the Play upload-key reset path applies, and the
app signing key never leaves Google. Per-variant Maps/OAuth/Firebase keys
restrict to the app signing certificate SHA-256 (and the upload cert for
internal builds).

## iOS signing (§3.2)

Prefer App Store Connect API–driven cloud-managed signing in CI; `match`
with an encrypted private repo only by ADR and only reachable by the release
job. Entitlement and Info diffs (capabilities, background modes, associated
domains, usage strings) are generated from the build and reviewed by
CODEOWNERS (security/privacy) on every release. Expiry monitoring covers
certificates, profiles, push keys and associated-domain files with alerts.
**TestFlight builds use the same signing path as production** — no separate
beta signing hacks.

## React Native / Expo signing and OTA custody (§3.3)

EAS credentials service or self-managed credentials by ADR; continuous
native generation keeps native projects reproducible; config plugins are
checked into Git. OTA bundles are signed where supported and constrained by
the runtime version — custody rules for updates are the §7.5 policy, and the
[`rollout-ota-and-containment`](rollout-ota-and-containment.md) digest
carries the channel and rollback shape.

## What this digest closes

A release review verifies custody before rollout mechanics: the §15.1 DoD
"signing via Play App Signing/upload key and cloud-managed iOS signing;
secrets in KMS/secret store; expiry alerts" is the line the review ticks
first, because every later finding is cheaper to fix than the credential
surface it sits on. A pipeline whose store credentials ride a build runner
or a repo file fails here before anything else is read.
