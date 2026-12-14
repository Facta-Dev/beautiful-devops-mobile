# Rollout, OTA and containment (play §7, §12)

Digest of [`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
§7 (rollout, halting and containment) and §12 (the required runbooks):
stores cannot be rolled back, so containment is a designed capability, not
an improvisation.

## Android tracks and staged production (§7.1)

| Stage | Mechanism |
|---|---|
| Internal testing | immediate availability to internal testers; every RC |
| Closed/open testing | beta cohorts; feedback and vitals reviewed |
| **Production staged rollout** | 1% → 5% → 20% → 50% → 100% via the Play Developer API (`userFraction`), with bake times and gates; halt at any stage; managed publishing to control go-live timing |
| Asset delivery | Play Asset Delivery packs (install-time/fast-follow/on-demand) versioned with the AAB |
| Forced upgrades | in-app updates API (immediate/flexible) driven by remote `minSupportedVersion` |

The engine's `rollout-staged` rule encodes the entry point: a release step
that goes straight to `rollout: "1.0"` / `userFraction: 100` — or an iOS
submit with `phased_release: false` — is the §14 "100% at once"
anti-pattern, because no gate can pause what has already shipped at 100%.

## iOS TestFlight and phased release (§7.2)

TestFlight internal on every RC (automatic processing); external per
variant/market after beta app review; the **7-day automatic phased
release, paused when gates fail**, with the manual release control option;
expedited review reserved for critical fixes with a documented request
process; Background Assets packs versioned and hosted per variant.

## Halting criteria (§7.3) — automatic alert, human halt

Crash-free users/sessions below threshold (the play's example: below ~99.5%
on the Low pool or any significant drop vs the previous version), ANR above
the store's bad-behavior threshold, startup/jank regressions, spikes in
auth/IAP/push failures, store review anomalies, security issues — and
**missing metrics halt promotion**. Halt never depends on one person:
on-call can pause. Percentages and thresholds are starting points to
calibrate on telemetry; the anti-pattern is not the number, it is
promoting without the metric.

## The containment toolbox (§7.4)

Remote config/kill switches (disable AR, background location, voice, 3D
engines, the checkout provider in seconds); the backend compatibility gate
(`upgrade-required` for broken versions, server-side mitigation); the OTA
fix for JS/asset-only patches through staged channels; the forward-fix
release through the hotfix path with expedited review where justified; and
the store actions — halt the staged rollout (Play), pause the phased
release (iOS), remove from sale only as a last resort.

## OTA updates (§7.5) — the policy in full

- **Allowed**: JS bundle and asset changes compatible with the installed
  runtime version; bug fixes, copy, config, non-native logic.
- **Forbidden via OTA**: native dependencies, new
  permissions/entitlements, changes that alter store-reviewed functionality
  or bypass review.
- **Channels**: `staging` (internal) and `production`, with **staged
  rollout percentages, health-gated**; rollback by republishing the
  previous update or rollout control. Every update ties to a commit/tag, is
  signed, and carries evidence.
- **Version skew**: bundles carry a minimum native fingerprint; incompatible
  binaries ignore the update.

The `eas.json` channels sketch lives in the play's Appendix B. The engine
does not read `eas.json` (JSON is outside its scan surface); the
`ota-update-review` discipline is enforced by the review skill: every OTA
ask traces to §7.5's allowed list, and an OTA that would change native
behavior or permissions is a must-fix finding.

## Runbooks (§12) — required, not aspirational

| Runbook | Key steps |
|---|---|
| Store rejection | read the rejection details; fix or respond with evidence; never resubmit blindly; update the checklists/tests to catch the cause |
| Crash/ANR spike | halt the rollout; identify device class/version; kill switch or OTA fix; hotfix train; postmortem |
| Expired/revoked certificate or key | rotate via API; update secrets; verify builds; invalidate leaked credentials |
| Compromised store account or API key | revoke keys, rotate credentials, audit recent releases and listing changes, contact store support, lock down roles, verify binaries and metadata |
| Bad OTA update | roll back the OTA channel/rollout, publish the fixed update, review the gates |
| Payment/IAP incident | disable the provider via remote config, reconcile entitlements, communicate |
| Policy/deadline change | track store announcements, open a work item with owner and date, update the lint checks |
| Upload key loss (Android) | Play upload-key reset process; update CI secrets |
| Push credential expiry/outage | rotate APNs/FCM in the backend; verify delivery; reconcile |

Dashboards link their alerts to the halting runbook (§9), and the
quarterly checklist (§15.3) drills four of them on purpose: halting a
staged rollout, a kill switch, an OTA rollback, and an upload-key reset
rehearsal in a sandbox account. A runbook that has never been walked is the
recovery cousin of the untested backup: it is a document, not a capability.
