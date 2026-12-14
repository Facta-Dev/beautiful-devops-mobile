# Store metadata, observability and distribution (play §8, §9, §10)

Digest of [`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
§8 (store metadata, privacy and compliance as code), §9 (observability and
health gates), and §10 (enterprise and alternative distribution): the
release layer's public surface and its eyes.

## Store metadata as code (§8)

Repository layout:

```text
store/<variant>/{android,ios}/metadata/<locale>/
├── title, subtitle, descriptions, keywords, release notes
├── screenshots/previews       # generated where feasible
├── privacy/                   # App Privacy answers, Data Safety form mapping
├── age-rating/
├── review-notes.md            # demo credentials in the secret store, not in Git
└── permissions-justifications.md
```

Upload through fastlane `deliver`/`supply` or the App Store Connect/Play
Developer APIs; **dry-run diff in PRs** with CODEOWNERS including
privacy/legal for the privacy/age/payment files. The privacy accuracy check
compares declared data collection with the SDK/dependency register and
permission manifests; any new SDK or permission requires an updated
declaration before the build can ship.

The policy checklists (`FRONTEND_MOBILE` §15.3): Sign in with Apple when
other social logins exist, the account deletion path, digital goods via
store billing, UGC/AI moderation and disclosure, age rating, loot-box odds
disclosure and regional restrictions, the background location justification
(Game), and the foreground-service types. Localization: strings, metadata
and per-locale/device-class screenshots go through a controlled workflow.

## Observability and health gates (§9)

| Signal | Source |
|---|---|
| Crash-free users/sessions, ANR, startup, jank, memory | Crashlytics/Sentry, Play vitals, App Store Connect metrics, MetricKit, Macrobenchmark/XCTest in CI |
| Device-class dimension | Low/Mid/High tier tagged on every event |
| Funnels | onboarding → registration → verification → first value; checkout; encounter; avatar session |
| Push | delivery/open rates, token churn, permission opt-in |
| IAP/payments | success/error rates by store and country |
| Network/API | error rates by app version, `upgrade-required` counts |
| Store reviews | rating trend and keyword alerts per version |
| Release markers | version/build/rollout stage on dashboards |

Dashboards are per variant and per platform; alerts route to the mobile
on-call, and every alert links to the halting runbook (§12).

## Enterprise and alternative distribution (§10)

| Channel | Use | Notes |
|---|---|---|
| Managed Google Play (private apps) | Android Enterprise fleets | publish privately to organizations; managed configuration; staged rollout still applies |
| Apple Business Manager custom apps/unlisted | B2B | per-organization availability; MDM deployment |
| TestFlight / Firebase App Distribution | internal and partner testers | time-limited; access lists audited |
| MDM (Intune/Jamf/Workspace ONE) | fleet policies, managed config, forced updates | config schema documented; privacy-aware |
| Alternative stores (Huawei AppGallery, EU marketplaces) | by ADR only | separate builds/signing/compliance, no shared credentials |
| Direct APK/sideload | internal QA only | never for customers; signed with a distinct internal key |
