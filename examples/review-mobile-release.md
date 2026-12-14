<!-- Example artifact. This is a full worked review produced with the
     devops-mobile-review skill on a deliberately flawed, plausible mobile
     release slice (one release workflow plus the store-form state file, the
     kind of input in skills/devops-mobile-review/evals/). It shows the
     report shape and the ranking, not a review of code that exists in this
     repo. The YAML blocks quote the reviewed files and are deliberately
     non-compliant; they carry skip reasons in scripts/examples.json. -->

# Review: `market` release slice (`release.yml`, `store-notes.yml`)

Scope: one release workflow (a build job that also submits) and one store
state file (metadata, Data Safety, privacy manifest). Reviewed against
[`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md) §2.3, §3, §4, §5, §7, §8;
`§N` cites its sections. The policy engine (`python3 lints/engine.py`) was
run on the workflow; every engine report appears as a finding below. No
files were modified.

Verdict: **not shippable in this state.** Finding 1 is credential leakage
already sitting in Git and on a build runner; 2–3 remove the containment
and gates that exist to cover the days after a store release. The
versioning findings (5, 6) are cheap to fix but rejectable at upload time.

## Must fix

### 1. A literal signing key rides the build job — `release.yml:6-15` (§2.3, §3, §13)

```yaml
name: market-release
on:
  push:
    tags: ["mobile-market/v*"]
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-latest
    env:
      ASC_KEY_P8: -----BEGIN PRIVATE KEY-----fa6ef00d-----END PRIVATE KEY-----
      BUILD_NUMBER: 841
    steps:
      - name: Build, sign, submit
        run: fastlane android upload_to_play_store track: production rollout: "1.0" release_status: completed
```

The `.p8` is committed as a literal env value on a build job — the
credential-leakage row of §14 and the §2.3 "no credentials in repositories"
rule in one line (the engine's `no-inline-secrets` and
`signing-job-isolated` rules both report this workflow). Fix: move the key
to the environment secrets of a protected environment, reference it
(`${{ secrets.ASC_KEY_P8 }}`) only in the isolated release job, and treat
the committed value as compromised — rotate it, then find every place it
was pasted.

### 2. Production goes out at 100% — `release.yml:15` (§7.1, §14)

The submit step carries `rollout: "1.0"`: a full flip with no staged
ladder, no bake time, and nothing that can pause it. §7.1 starts production
at 1% (→ 5% → 20% → 50% → 100%) with gates between stages, because stores
cannot be rolled back (§1). Fix: start the staged ladder (engine rule
`rollout-staged`), and on iOS add `phased_release: true` (§7.2).

### 3. Submission runs without a gates dependency — `release.yml:4-15` (§5, §14)

The same job builds and submits; nothing depends on a device-lab run, and
no Low/Mid/High pool evidence accompanies the slice. §14 rejects
"submitting without device-lab results on Low-tier devices"; Appendix C's
shape has the release job `needs:` the gate. Fix: split build from the
release job, wire `needs: [device-lab]`, and upload symbols/mappings before
the step (§4.4's symbols-before-rollout row).

## Should fix

### 4. Store forms edited in the console, Data Safety contradicted — `store-notes.yml` (§8)

```yaml
store:
  variant: market
  android:
    metadata:
      edited_in_console: true
      last_dry_run_diff: none
    data_safety:
      collected: []
      note: "SDK register not consulted; the analytics SDK sends device IDs."
  ios:
    privacy:
      PrivacyInfo.xcprivacy: missing
```

Three §8 rows in one file: metadata edited ad hoc with no dry-run diff in
PRs, a Data Safety declaration (`collected: []`) that contradicts the SDK
register (the analytics SDK's device IDs), and a missing iOS privacy
manifest. Fix: move the forms into the `store/<variant>/` metadata-as-code
tree, adopt the dry-run diff, and regenerate the declaration from the SDK
register before the next build ships (the privacy accuracy check, §8).

### 5. The build number is set by hand — `release.yml:7` (§4.3, D8, §14)

`BUILD_NUMBER: 841` is a hand-set value; §4.3 makes the build number the
pipeline counter, monotonic and never reused, and §14's row is "collisions
and rejected uploads". Fix: `BUILD_NUMBER: ${{ github.run_number }}`
(scaled per variant), embedded in diagnostics (the engine rule
`build-number-generated`).

### 6. A floating runner holds the release toolchain — `release.yml:10` (§4.1)

`runs-on: ubuntu-latest` is not a pin. §4.1 pins the runners and toolchains
(Appendix C: `ubuntu-24.04`, `macos-26`, pinned Xcode via select). Fix:
pin the runner labels and record the toolchain pins with their resolution
dates.

## Consider

### 7. The OTA path is undefined (§7.5)

No OTA channel, staged-percentage, or runtime-version story is visible in
the inputs. If this variant ships OTA updates, the §7.5 policy (channels,
staged rollout, rollback, JS-only scope) needs a home before the first hotfix
wants one; an OTA that carries a native or permission change is a §14
must-fix row, so decide the guardrail now rather than during the incident.

## What the pipeline already does well

- The release path is a tag-triggered workflow in Git — the manual
  console-release anti-pattern row of §14 does not apply.
- The job's `permissions: { contents: read }` is constrained rather than
  ambient.
- One variant, one pipeline (§2.1): the tag and names scope everything to
  `market` with no shared-record borrowing.

The fixed shape the findings point at (validated by the engine):

```yaml
name: market-release
on:
  push:
    tags: ["mobile-market/v*"]
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-24.04
    steps:
      - name: Build the AAB without store credentials
        run: scripts/release/build --no-signing
  device-lab:
    needs: [build]
    steps:
      - name: Gate on the real Low/Mid/High pool
        run: scripts/device-lab gate --tiers low,mid,high
  release:
    runs-on: ubuntu-24.04
    needs: [device-lab]
    environment: mobile-release
    env:
      ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}
      BUILD_NUMBER: ${{ github.run_number }}
    steps:
      - name: Submit the staged Android rollout
        run: fastlane android upload_to_play_store track: production rollout: "0.01" release_status: draft
      - name: Submit the phased iOS release
        run: fastlane ios deliver(submit_for_review: true, phased_release: true)
```
