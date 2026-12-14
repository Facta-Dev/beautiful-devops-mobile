<p align="center">
  <img src="assets/icon.png" alt="Beautiful DevOps Mobile: a hexagon-cluster glyph with three wired nodes" width="160">
</p>

# Beautiful DevOps Mobile

Three standard [Agent Skills](https://agentskills.io) and a policy pack that
teach coding agents to build, review, and port **mobile store delivery** —
signing custody, CI release pipelines, store metadata as code, staged
rollout with halting, OTA governance, and runbooks:

- **`devops-mobile-best-practices`** loads whenever an agent adds a release
  workflow, a signing setup, store metadata or privacy declarations, a
  rollout config, an OTA channel, or a runbook, and steers it toward
  generated version numbers, an isolated approval-gated release job, gates
  on real devices before submission, staged rollout with halt criteria, and
  an evidence bundle per release.
- **`devops-mobile-review`** reviews a release workflow, signing custody,
  store forms, a rollout or OTA config, a runbook, or a diff — and writes a
  prioritized report where every finding cites the play rule it breaks and
  shows the fix. Credential custody and containment readiness rank above
  everything.
- **`devops-mobile-port`** moves an existing app's release setup onto the
  contract — manual console submissions into an isolated release job,
  laptop-held signing keys into the secret manager, hand-set build numbers
  into pipeline-generated ones, ad hoc store forms into metadata as code,
  100% flips into staged rollouts — porting tests and the containment drill
  first and writing a `PORTING.md`.
- **`lints/`** is a policy pack: six stdlib-Python rules with failing and
  passing fixtures, a harness that proves every rule fires, and a CI gate
  that proves them on the release workflows.

They work with Claude Code, OpenAI Codex, GitHub Copilot, Cursor, Gemini CLI,
and any other agent that reads the Agent Skills format. The three skills
teach and enforce the mobile release contract; they are not the product
itself — no app, no store account, and no MCP server ships in this
repository.

### Changelog

Every change to this repository is recorded in [CHANGELOG.md](CHANGELOG.md) — Keep a Changelog format, dated entries, newest first (see CLAUDE.md for the convention). Latest, in one line: narrow single-assertion graders (`focus: trace`), ignored eval-run results, and the twenty-one-companion registry line, plus the changelog convention itself; now the `channel-listing-optimizer` agent joins the kit, a Facta-Dev customization of ei2's SEO and keyword methodology for store listings. Evaluated 2026-12-14: all three eval cases score positive deltas (+0.58 / +0.31 / +0.58).

## The playbooks

These skills are the runnable, machine-checked enforcement of the
[facta playbooks](https://github.com/Facta-Dev/ai-coding-playbook). Start with
[`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
the catalog, precedence and cross-playbook invariants — then read
[`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
for this layer (mirrored verbatim at
[`playbooks/PLAYBOOK_DEVOPS_MOBILE.md`](playbooks/PLAYBOOK_DEVOPS_MOBILE.md)),
and use this repository as the worked example. It specializes
[`PLAYBOOK_DEVOPS_INFRA.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_INFRA.md)
and implements the release sections of `PLAYBOOK_FRONTEND_MOBILE.md` §18,
`PLAYBOOK_MOBILE_ANDROID_KOTLIN.md` §18, and `PLAYBOOK_MOBILE_IOS_SWIFT.md`
§18; the shared contracts (`PLAYBOOK_SECURITY.md`, `PLAYBOOK_TESTS.md`,
`PLAYBOOK_URLS.md`, `PLAYBOOK_AUDIT.md`, `PLAYBOOK_CLAUDE_CODE.md`) apply
across the series.

This repository is one of the **twenty-one** implementations of the single
playbook set (the **1:n** series: `ai-coding-playbook` is the 1, the
Beautiful repositories are the n). It implements
`PLAYBOOK_DEVOPS_MOBILE.md`; the playbook governs this repository, and
implementation gaps are reported upstream. The rule is in
[`PLAYBOOK_MASTER_PART3.md` §12](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER_PART3.md).

## What the skills cover

Every rule in the skills is distilled from the play, and each section
cites the play section it restates:

- **Prevention and containment are the strategy.** Stores cannot be rolled
  back: pre-submit gates, staged rollout with halt criteria, remote kill
  switches, OTA for JS-only fixes, and a fast forward-fix path (§1, §7).
- **One variant, one app record, one pipeline.** Game, Market and Avatar
  have separate bundle IDs, credentials, entitlements, listings and
  dashboards, produced by one reusable workflow (§1, §2.1).
- **Credential custody.** Signing keys never touch developer machines or
  build runners' disks; upload keys and store API keys live in a secret
  manager/HSM, used only by an isolated, approval-gated release job (§1,
  §2.3, §3).
- **Generated version numbers.** Marketing version from the tag, build
  number from the pipeline counter, monotonic, traceable to a commit and a
  tag (§4.3, D8).
- **Real-device gates.** The Low/Mid/High pool and the store pre-checks run
  before any submission; performance and crash gates are release criteria
  (§5).
- **Store metadata as code.** Metadata, privacy declarations and
  entitlements are code, diffed in PRs, reviewed by privacy and legal
  owners (§1, §8).
- **OTA within policy.** JS/assets only, channels with staged percentages
  and rollback, runtime-version constraints; never native code,
  permissions or entitlements (§7.5).
- **Humans own submissions and escalations.** New permissions, background
  location, payments, age ratings; agents prepare and verify (§1, §13).
- **The evidence bundle.** Builds, symbols, SBOM, test/perf results,
  store-form diffs, approvals, and the rollout log, sealed per release
  (§11).

The dated claims (store API floors, the 16 KB page-size enforcement, the
Xcode floor, SDK currency) carry the play's `(verify)` marks — pin and
verify at adoption.

## The policy pack

The skills teach the rules; the engine proves they fire.
[`lints/engine.py`](lints/engine.py) is stdlib Python 3.9+ operating on the
release pipeline's YAML surface — the GitHub Actions workflows the play
names as the CI standard (§1 D1, Appendix C). No conftest, opa, kyverno, or
store CLI is needed. Every rule maps 1:1 to a play section and can be
ported to other CI policy engines; the Python harness is the gate that
proves each rule actually fires.

| Rule | Fires on | Passing fixture | Play |
|---|---|---|---|
| `no-inline-secrets` | literal store/signing credentials in pipeline `env` | environment-secret references | §2.3 |
| `signing-job-isolated` | jobs touching store credentials outside a protected environment | release job in `environment: mobile-release` | §4.1 |
| `build-number-generated` | a hand-set `BUILD_NUMBER` literal | the pipeline counter expression | §4.3 |
| `toolchain-pinned` | floating `-latest` runner labels | pinned runner labels | §4.1 |
| `rollout-staged` | a production rollout at 100%, or `phased_release: false` | staged fractions, phased release | §7.1 |
| `submit-needs-gates` | a submission job with no `needs` on a gates job | release `needs: [device-lab]` | §5 |

The engine's findings carry element-anchored line numbers (the env entry,
the `runs-on:` line, the job key). Directory scans read only policy files —
`.yaml`/`.yml`; markdown, shell scripts, JSON (including `eas.json`), and
state files are ignored. What the engine deliberately does not see — OTA
compatibility, entitlement diffs, device-lab evidence, evidence bundles —
is enforced by the review skill, not a regex.

Prove them from the repo root:

```bash
bash scripts/check-lints.sh
```

It exits non-zero if a rule stops firing on its failing fixture or fires on
its passing fixture, and prints the rule-by-rule table above. The same
engine backs `scripts/check-examples.py`, which validates every YAML block
in the README, CONTRIBUTING, `examples/`, and the skills.

```bash
python3 scripts/check-examples.py
python3 scripts/check-skill.py
python3 -I -m unittest discover -s tests -t .
```

## Agent kit (Claude Code)

This repo carries the platform kit plane from
[`ai-coding-playbook`](https://github.com/Facta-Dev/ai-coding-playbook):
`.claude/agents`, `.claude/skills`, `.claude/commands`, and the
`model-routing:ollama` block in `CLAUDE.md`.
Some agents in this pack are Facta-Dev customizations of ei2 methodology
agents (https://facta.dev/products/ei2), used under their MIT license.

Verify or repair the wiring from the playbook checkout:

```
bash ai-coding-playbook/scripts/claude-kit/configure-repo.sh . --check
```

`configure-repo.sh` is idempotent, never deletes, and backs up
`.claude/settings.json` under `.claude/backups/` before any merge.

## Toolchain

The repository is built and maintained with the same code-intelligence and
token stack as the Beautiful series, installed and wired by
[`ai-coding-playbook`](https://github.com/Facta-Dev/ai-coding-playbook):

| Tool | Role in this repository |
| --- | --- |
| [Archify](https://github.com/tt-a1i/archify) | Generates the repository diagrams in `docs/architecture/` as explorable HTML, typed JSON and SVG exports. |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Builds the queryable knowledge graph at `graphify-out/graph.json`; `/graphify` and `graphify query` answer cross-file questions. |
| [CodeGraph](https://github.com/colbymchenry/codegraph) | Indexes symbols into `.codegraph/`; `codegraph explore`, `impact` and `affected` answer structural questions before grep. |
| [RTK](https://github.com/rtk-ai/rtk) | Token-optimized shell proxy: a `PreToolUse` hook rewrites commands and `rtk gain` reports the savings. |
| [Open Code Review](https://github.com/Facta-Dev/open-code-review) | Runs the deterministic review pre-pass: `ocr delegate` selects the reviewable files and rules, and `ocr review` adds line-level findings with a per-run model tier. |
| [claudectx](https://github.com/Horilla/claudectx) | Audits what the context loads and what it costs; `npx claudectx analyze` is read-only. |
| [Codebase Memory MCP](https://github.com/DeusData/codebase-memory-mcp) | Optional second code graph over MCP, with the startup timeouts its large binary needs. |
| [Understand Anything](https://github.com/Egonex-AI/Understand-Anything) | Codebase-comprehension plugin: layers, guided tours and the knowledge-graph dashboard. |
| [claude-code-cli-cost-tracker](https://github.com/Facta-Dev/claude-code-cli-cost-tracker) | Stop-hook accounting: per-model token totals, with USD, land in `.claude/costs.json`. |

`scripts/hooks/knowledge-sync.sh` runs `codegraph sync` and `graphify update`
after an edit and when a response ends; `scripts/hooks/cost-sync.sh` bills the
session. The `memory-ops` rule in `.claude/rules/memory-ops.md` makes the order
explicit: CodeGraph and Graphify before grep, the repository `MEMORY.md` before
re-deriving history. The indexes and the cost file are local to the checkout and
gitignored; nothing here is imported by the product build.

Install reference and the verified versions: [`PLAYBOOK_INSTALL.md` §4.2](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_INSTALL.md#42-code-intelligence-and-token-tools) and the [playbook README §4.4](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/README.md#44-the-ai-toolchain).

## Install

Each skill is a folder under `skills/`: `devops-mobile-best-practices/`,
`devops-mobile-review/`, and `devops-mobile-port/`. Every option below puts
those folders where your agent looks for skills. Install all three; the
review and port skills lean on the best-practices skill for the contract.

### Any agent, one command

The [`skills`](https://github.com/vercel-labs/skills) installer supports most
agents (Node 22.20 or later):

```bash
npx skills add Facta-Dev/beautiful-devops-mobile
```

Add `-g` to install for your user instead of the current project, or
`-a <agent>` to pick an agent, such as `-a codex` or `-a cursor`.

### Claude Code

Install it as a plugin so updates arrive with one command:

```bash
claude plugin install beautiful-devops-mobile --marketplace Facta-Dev/beautiful-devops-mobile
```

Inside a session, the same thing is:

```
/plugin marketplace add Facta-Dev/beautiful-devops-mobile
/plugin install beautiful-devops-mobile@beautiful-devops-mobile
```

This installs all three skills. They appear as
`/beautiful-devops-mobile:devops-mobile-best-practices`,
`/beautiful-devops-mobile:devops-mobile-review`, and
`/beautiful-devops-mobile:devops-mobile-port`, though you rarely need to
call them, since they trigger on their own. To try it for one session
without installing, clone the repo and run
`claude --plugin-dir ./beautiful-devops-mobile`.

### OpenAI Codex

Install it as a plugin:

```bash
codex plugin marketplace add Facta-Dev/beautiful-devops-mobile
codex plugin add beautiful-devops-mobile@beautiful-devops-mobile
```

This installs all three skills as `beautiful-devops-mobile:devops-mobile-best-practices`,
`beautiful-devops-mobile:devops-mobile-review`, and
`beautiful-devops-mobile:devops-mobile-port`. The same package works in the
ChatGPT desktop app.

### GitHub Copilot

With GitHub CLI 2.90 or later:

```bash
gh skill install Facta-Dev/beautiful-devops-mobile devops-mobile-best-practices
gh skill install Facta-Dev/beautiful-devops-mobile devops-mobile-review
gh skill install Facta-Dev/beautiful-devops-mobile devops-mobile-port
```

This installs into the current project by default. Add `--scope user` to
install for your user, or `--agent <name>` to install for a different agent.

### Gemini CLI

```bash
gemini skills install https://github.com/Facta-Dev/beautiful-devops-mobile --path skills/devops-mobile-best-practices
gemini skills install https://github.com/Facta-Dev/beautiful-devops-mobile --path skills/devops-mobile-review
gemini skills install https://github.com/Facta-Dev/beautiful-devops-mobile --path skills/devops-mobile-port
```

### Cursor or anything else: copy the folder

Clone the repo and copy the three skill folders into your agent's skills
directory. Most agents now read the shared `.agents/skills/` location:

```bash
git clone https://github.com/Facta-Dev/beautiful-devops-mobile
mkdir -p ~/.agents/skills
cp -R beautiful-devops-mobile/skills/devops-mobile-* ~/.agents/skills/
```

| Agent | User directory | Project directory |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| OpenAI Codex | `~/.agents/skills/` | `.agents/skills/` |
| GitHub Copilot | `~/.copilot/skills/` or `~/.agents/skills/` | `.github/skills/` or `.agents/skills/` |
| Cursor | `~/.cursor/skills/` or `~/.agents/skills/` | `.cursor/skills/` or `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.agents/skills/` |

Claude Code does not read `.agents/skills/`, so use its own directory or the
plugin. Restart the agent if the skill doesn't show up right away.

### claude.ai

claude.ai takes one zip per skill, with the skill folder as the zip root:

```bash
cd skills
zip -r ../devops-mobile-best-practices.zip devops-mobile-best-practices -x '*.DS_Store' -x '*/evals/*'
zip -r ../devops-mobile-review.zip devops-mobile-review -x '*.DS_Store' -x '*/evals/*'
zip -r ../devops-mobile-port.zip devops-mobile-port -x '*.DS_Store' -x '*/evals/*'
```

Upload each under **Customize > Skills**. Code execution must be enabled
first.

## Reviewing a release pipeline

Ask your agent to review a release workflow, a signing setup, store forms,
or a diff — for example "review this release workflow" or "are we ready to
submit to the stores?". The `devops-mobile-review` skill ranks credential
custody and containment findings above style, cites `file:line` and the
play section for every finding, shows each fix as a small change, and ends
with what the pipeline already does well.
[`examples/review-mobile-release.md`](examples/review-mobile-release.md) is
a full worked review of a plausible flawed release pipeline, marked as an
example.

## Layout

```
beautiful-devops-mobile/
├── .claude-plugin/
│   ├── plugin.json         Claude Code plugin manifest
│   └── marketplace.json    lets this repo act as its own marketplace
├── .agents/plugins/
│   └── marketplace.json    the same, for Codex
├── plugin.json             Codex and ChatGPT plugin manifest
├── assets/icon.png         plugin icon for Codex and ChatGPT
├── playbooks/
│   └── PLAYBOOK_DEVOPS_MOBILE.md   the play this pack implements, verbatim
├── skills/
│   ├── devops-mobile-best-practices/   writing skill, with play digests in references/
│   ├── devops-mobile-review/           review skill
│   └── devops-mobile-port/             porting skill
├── lints/
│   ├── engine.py             the stdlib policy engine (rules + selftest)
│   └── fixtures/             one failing and one passing fixture per rule
├── scripts/
│   ├── check-skill.py        validates skills, evals, and manifests
│   ├── check-lints.sh        proves every rule in the pack fires
│   ├── check-examples.py     validates every YAML example in the docs
│   ├── examples.json         ledger for fragment and quoted blocks
│   ├── package-openai-plugin.py   builds the ChatGPT / Codex directory ZIP
│   └── hooks/                Claude Code kit hooks (cost sync, guard, graph sync)
├── examples/
│   └── review-mobile-release.md   a full worked review of a flawed pipeline
├── tests/                    the gates, tested
├── CHANGELOG.md
├── CONTRIBUTING.md
├── PRIVACY.md
└── README.md
```

## Testing the skills

`skills/*/evals/` holds one test case per skill in the layout
`claude plugin eval` reads: a baseline task on a flawed release workflow
(`devops-mobile-best-practices`), a review of a flawed
workflow-plus-store-forms slice (`devops-mobile-review`), and a port of a
hand-rolled release setup into the contract (`devops-mobile-port`). Each
case has the prompt, a description of a good result, and one assertion per
file under `graders/`. Run a case with and without the skill from the
skill's directory:

```bash
claude plugin eval . --allow-tools Write,Edit,Bash --scaffold
```

These are real model runs and are billed.

## Updating

Edit the skill, bump `version` in both `.claude-plugin/plugin.json` and
`plugin.json` (the checker fails if they differ), commit, and push. Claude
Code plugin users pick up the new version with:

```bash
claude plugin update beautiful-devops-mobile
```

Codex users refresh the marketplace with:

```bash
codex plugin marketplace upgrade beautiful-devops-mobile
```

Anyone who copied the folder or used an installer re-runs the install
command. Record each release in [CHANGELOG.md](CHANGELOG.md).

Validate before pushing:

```bash
python3 scripts/check-skill.py
python3 scripts/check-examples.py
bash scripts/check-lints.sh
python3 -I -m unittest discover -s tests -t .
claude plugin validate .
```

To publish a release to the ChatGPT / Codex Plugins Directory, build the
upload:

```bash
python3 scripts/package-openai-plugin.py
```

This writes `dist/beautiful-devops-mobile-<version>.zip` with the manifest,
the skills and their references, the icon, the license, and the privacy
policy, but not the eval cases. Upload it at
[platform.openai.com/plugins](https://platform.openai.com/plugins) from a
verified developer account, as described in OpenAI's
[submission guide](https://developers.openai.com/plugins/deploy/submission).

## Contributing

Issues and pull requests are welcome. Every rule needs a source; see
[CONTRIBUTING.md](CONTRIBUTING.md) for how to propose a rule, report a
review false positive, or add an eval case.

## Sources and attribution

The guidance in the skills is a synthesis of
[`PLAYBOOK_DEVOPS_MOBILE.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DEVOPS_MOBILE.md)
and the shared playbooks it depends on, written for this project; the
digests in `skills/devops-mobile-best-practices/references/` restate the
play in condensed form and link back to it. Read the play for the full
reasoning. The skill text, the digests, the policy engine, the check
scripts, and the icon generator in this repository are MIT licensed (see
[LICENSE](LICENSE)).

## Siblings

Beautiful DevOps Mobile is part of the Beautiful series for the facta
playbooks, the 21 implementations of
[ai-coding-playbook](https://github.com/Facta-Dev/ai-coding-playbook):
[beautiful-android](https://github.com/Facta-Dev/beautiful-android),
[beautiful-cli](https://github.com/Facta-Dev/beautiful-cli),
[beautiful-cli-rust](https://github.com/Facta-Dev/beautiful-cli-rust),
[beautiful-desktop-gpui](https://github.com/Facta-Dev/beautiful-desktop-gpui),
[beautiful-devops](https://github.com/Facta-Dev/beautiful-devops),
[beautiful-devops-cli](https://github.com/Facta-Dev/beautiful-devops-cli),
[beautiful-devops-extension](https://github.com/Facta-Dev/beautiful-devops-extension),
[beautiful-devops-frontend](https://github.com/Facta-Dev/beautiful-devops-frontend),
[beautiful-electron](https://github.com/Facta-Dev/beautiful-electron),
[beautiful-extension](https://github.com/Facta-Dev/beautiful-extension),
[beautiful-go](https://github.com/Facta-Dev/beautiful-go),
[beautiful-ios](https://github.com/Facta-Dev/beautiful-ios),
[beautiful-j2ee](https://github.com/Facta-Dev/beautiful-j2ee),
[beautiful-mcp](https://github.com/Facta-Dev/beautiful-mcp),
[beautiful-nodejs](https://github.com/Facta-Dev/beautiful-nodejs),
[beautiful-python](https://github.com/Facta-Dev/beautiful-python),
[beautiful-qt](https://github.com/Facta-Dev/beautiful-qt),
[beautiful-react](https://github.com/Facta-Dev/beautiful-react),
[beautiful-react-native](https://github.com/Facta-Dev/beautiful-react-native),
[beautiful-rust](https://github.com/Facta-Dev/beautiful-rust).

The playbook is the normative 1 in the 1:n series; this repository is one
of the n implementing `PLAYBOOK_DEVOPS_MOBILE.md`, and every sibling ships
the same three-skill shape.

## Architecture diagrams

Architecture diagrams are generated with [Archify](https://github.com/tt-a1i/archify)
into `docs/architecture/` as standalone HTML plus the typed JSON source —
never hand-drawn. The source templates come from the playbook checkout:

```bash
npx -y skills add tt-a1i/archify --skill archify --agent claude-code --global --copy --yes
```

This pack's diagrams are not generated yet; `docs/architecture/` is created
with the first regeneration after a structural change, and until then
nothing under `docs/` is imported by any build.

## License

MIT. See [LICENSE](LICENSE).
