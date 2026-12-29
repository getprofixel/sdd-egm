<!--
 Copyright 2026 Google LLC

 Licensed under the Apache License, Version 2.0 (the "License");
 you may not use this file except in compliance with the License.
 You may obtain a copy of the License at

     https://www.apache.org/licenses/LICENSE-2.0

 Unless required by applicable law or agreed to in writing, software
 distributed under the License is distributed on an "AS IS" BASIS,
 WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 See the License for the specific language governing permissions and
 limitations under the License.
-->

# SDD-EGM for Codex

> **Disclaimer:** This is not an officially supported Google product. This project is an experimental prototype provided on an "as-is" basis without dedicated staffing or support.

This folder is the **SDD-EGM** plugin for **Codex**. SDD-EGM is a spec-driven development plugin that takes a project from initial scoping to tested, reviewed code, with design decisions written down and approved before any code is written.

For what SDD-EGM does and how to work with it, start at the [**main README**](https://github.com/google/sdd-egm/blob/main/README.md).

---

## Install & Setup

### 1. Check nested subagent capacity (`~/.codex/config.toml`)

Codex plugins cannot configure subagent concurrency limits themselves—you must set this in your own `~/.codex/config.toml` (then start a new Codex session). Current Codex clients normally enable plugins and subagents, and reviews need two levels: your session starts a synthesizer, which starts reviewers. For four parallel reviewers, add these settings to your existing `[agents]` section:

```toml
[agents]
max_concurrent_threads_per_session = 6
max_depth = 2  # V1 only; V2 ignores this setting
```

This `[agents]` limit counts spawned threads, not the main session. One synthesizer and four reviewers need five available slots. Six leaves room for one more thread. With Codex 0.180.0's [V2 default](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/core/src/config/mod.rs#L292-L293), four total threads include the main session: the synthesizer leaves room for two reviewers. Settings and client behavior can vary. Run `$sdd-egm-guide doctor` to check the live limit when exposed. The plugin warns before a constrained swarm and reports the observed peak and scheduling mode; it never changes your settings.

On current clients, `agents.enabled` defaults to true. Older clients may require `features.plugins = true`, `features.multi_agent = true` and the old `max_threads` spelling. `multi_agent` is deprecated; `max_threads` remains an alias. Do not set both spellings or force a backend. See [Codex subagents](https://developers.openai.com/codex/subagents/).

### 2. Install the Plugin

| Method | Command |
| :--- | :--- |
| **From GitHub** | `codex plugin marketplace add google/sdd-egm && codex plugin add sdd-egm@sdd-egm` |
| **From a local clone** | `codex plugin marketplace add /path/to/sdd-egm && codex plugin add sdd-egm@sdd-egm` |

Start a **new `codex` session** after installing so Codex discovers the plugin's 8 skills, then invoke `$sdd-egm-guide` (or run `/skills` to pick it from the skills menu) to confirm.

### How Fresh-Context Subagents Work in Codex

* **Bundled role personas (`agents/*.md`)**: All 37 specialist agents (4 synthesizers, 29 read-only goldfish reviewers, 2 document remediators, and 2 TDD implementers) live inside `agents/` in the installed plugin bundle.
* **Fresh-context `spawn_agent` dispatch**: When a skill or synthesizer launches a subagent, it calls `spawn_agent` with fresh-context isolation (`fork_context: false` or `fork_turns: "none"`, matching whichever parameter your Codex version exposes, plus a unique `task_name` per spawn on V2) so parent conversation history is never inherited, and instructs the spawned agent to read `<plugin_root>/agents/<role>.md` first before inspecting target files.
* **`AGENTS.md` caveat**: Setting `fork_context: false` or `fork_turns: "none"` excludes parent conversation turns, though some Codex CLI versions still load user or repository `AGENTS.md` files in child threads. Keep project-wide spoilers out of `AGENTS.md` when testing blind review isolation.
* **Completion**: Run up to four reviewers at once, queued in interleaved heavy/light order. Refill slots as individual results arrive, or use bounded batches when the host only delivers grouped results. Wake-ups and timeouts are not completed reviews. A mode requiring workers to send results explicitly and stop themselves is not supported.
* **Build repairs**: The main session can continue an idle Red or Green worker via `send_input` (V1) or `followup_task` (V2) within its repair loop. Where unavailable, a fresh worker receives the inputs and failure details. Release idle threads if needed for audits. Never overlap writers. Post-review repair rounds and audits start fresh.

### Subagent models

* **Architecture Review heavy reviewers (2: `sdd_egm_gb_algorithm` and `sdd_egm_gb_subsystem_dag`)** target **Astra High** under a confirmed Astra main session (independent of Astra's main effort), or the main session's model and effort on other main models.
* **Design, Code, and Test heavy reviewers (9), Red/Green implementers (2), and direct heavy critic rechecks (`sdd_egm_code_auditor_general`, `sdd_egm_code_auditor_test_rigor`, `sdd_egm_code_auditor_test_fidelity`)** target **Astra Medium** under a confirmed Astra main session (or inherit the main session's model and effort on other main models).
* **Lighter reviewers (18 — including `sdd_egm_code_auditor_security` and `sdd_egm_code_auditor_agentic_security`)** request **High** on a listed lighter coding model, preferring `gpt-6.2-sol` under Astra unless you choose another. The two document remediators request **Extra High** for edits and finalization, falling back to High where supported. If only the effort is unsupported, these roles can use the lighter model's default effort.
* **Synthesizers (4)** inherit unless Codex exposes the current main model ID and effort, the lighter model supports Extra High, and both pairs can be requested at the appropriate level. For example, under an Astra main session, a Sol Extra High synthesizer explicitly launches Design, Code, and Test heavy reviewers on that confirmed Astra ID at Medium, and Architecture Review heavy reviewers on that confirmed Astra ID at High. It never retries them on Sol. Rejected or visibly substituted heavy reviewer settings count as missing coverage.

A catalog lists choices and defaults, not your active settings. If the main pair is uncertain, the synthesizer and its heavy reviewers omit both overrides, so Codex applies its subagent defaults or inherits from the parent. This does not prevent lighter reviewers from using Sol. If model selection itself is unavailable, all roles inherit.

User choices and host rules take precedence. If explicit opt-in is required, try: `$sdd-egm-review payments — use GPT-6.2 Sol for lighter roles and synthesizers, and explicitly restore my current model and effort for heavy reviewers`. To opt out, say “inherit for all roles.” The plugin does not infer capabilities from your subscription or change global settings.

### Before Your First Run

* **Local execution required**: `.codex-plugin/plugin.json` sets `"requires_local_executor": true` because SDD-EGM executes local Python concordance/test-lock scripts, VCS commands, and project test runners.
* **Rules for code and tests (optional)**: Every `$sdd-egm-build` run follows SDD-EGM's [**default rules**](https://github.com/google/sdd-egm/blob/main/docs/repo-rules-starter.md) for names, doc comments, tests, and file layout. To change them, copy them into your repository as `AGENTS.md` and edit them: where your file and the defaults differ, your file wins.
* **Build history**: Builds make path-scoped local commits for each step with durable changes. Original Red tests, review reports, repaired tests, passing code and final status remain distinct. No automatic push. See [checkpoint rules](skills/sdd-egm-build/references/checkpoints.md).
* **Works with `git`, `hg`, `jj`, or plain folders**: `$sdd-egm-build`, `$sdd-egm-code-audit`, and `$sdd-egm-test-audit` detect `git`, Mercurial (`hg`), Jujutsu (`jj`), or non-VCS folders automatically.
* **Host tools**: `python3` and `rg` (`ripgrep`), plus your project's test runner (`pytest`, `go test`, `npm test`, `cargo test`). Container subsystems targeting a `Dockerfile`/`Containerfile` additionally check for `hadolint`, and infrastructure subsystems targeting `*.tf`/`*.tofu` check for `terraform` or `tofu` upfront before starting.

### Sandbox, Approvals & Tools

SDD-EGM maps its roles onto Codex's built-in tools:

| What runs | Who runs it | Tool |
| :--- | :--- | :--- |
| Optional model discovery (`list_agent_models` when exposed) | Main thread only | `list_agent_models` |
| Read-only file reads and plain-text searches (`cat`, `sed`, `rg`, `ls`) | Main thread and all subagents | `exec_command` |
| Plugin scripts (`python3 "<plugin_root>/scripts/..."`), VCS commands, and test/lint runners | Main thread, test writer, and coder (never goldfish reviewers or synthesizers) | `exec_command` |
| Creating and editing briefs, designs, reports, tests, and production code | Main thread, synthesizers (reports only), remediators, test writer, and coder | `apply_patch` |
| Checking current SDK, package, and model documentation | Main thread, web-enabled goldfish reviewers, test writer, and coder | `web_search` |
| Structured 2–3 choice trade-off prompts (falls back to a single plain-text question in chat when unavailable in the current mode) | Main thread | `request_user_input` |

* **Prompt-enforced subagent perimeters in `workspace-write`**: Because Codex general-purpose subagents inherit the parent session's sandbox and runtime toolset, per-role `tools:` lists in `agents/*.md` act as prompt-enforced allowlists during `workspace-write` sessions (backed by deterministic SHA-256 `.test_lock.json` checks on locked test files in `$sdd-egm-build`). Run pure standalone reviews (`$sdd-egm-review`) in `read-only` mode when you want OS-level write blocking until remediation, and use `workspace-write` (or interactive approval prompts) when writing designs, `.sdd_egm_audit/` reports, or code.
* **Optional structured trade-off prompts in Default mode**: `request_user_input` is available in Plan mode by default and in Default mode when `features.default_mode_request_user_input = true` is set in `~/.codex/config.toml`. When `request_user_input` is unavailable, skills automatically ask one plain-text question in chat and wait for your reply.

### Audit Reports

`$sdd-egm-code-audit` and `$sdd-egm-test-audit` save their reports in `.sdd_egm_audit/` at the root of your repository and edit no other file. Add `.sdd_egm_audit/` to your `.gitignore` to keep the reports out of version control.

---

## Commands

In Codex, invoke any skill by mentioning `$sdd-egm-<skill>` in your prompt (for example, `$sdd-egm-code-audit --diff`), or press `$` / run `/skills` to pick it from the skills menu:

| Phase | Command | Purpose |
| :--- | :--- | :--- |
| **1. Architecture (Once per Project)** | `$sdd-egm-architect "<idea>"` | One-at-a-time interview + 3 approved stages producing `docs/openspec/architecture_brief.md` (`DRAFT`) with scope boundaries and ordered subsystem cuts. |
| **1. Architecture (Once per Project)** | `$sdd-egm-architect-review` | 10 goldfish agents stress-test the architectural brief with rolling dispatch; after you triage findings in chat, the brief is marked `HARDENED`. |
| **2. Per Subsystem** | `$sdd-egm-draft-and-discuss [<subsystem> \| "<intent>"]` | Designs a planned subsystem from the hardened brief, adds a new one, or designs a standalone feature with no brief (`specs/<subsystem>/design.md`). |
| **2. Per Subsystem** | `$sdd-egm-review [<subsystem> \| <path/to/plan.md>]` | 8 goldfish agents stress-test `design.md` (or any standalone Markdown plan) before tests are written. |
| **2. Per Subsystem** | `$sdd-egm-build <subsystem>` | Writes failing tests first → 4 test goldfish → locks tests → writes passing code → 7 code goldfish → checks off `[x]` deliverables in the Deliverable Status table of `design.md`. |
| **Standalone (Zero Setup)** | `$sdd-egm-code-audit [path] [--diff] [--focus "<question>"]` | Runs the 7 code goldfish on the code and prompts of a repo, folder, or uncommitted `git`/`hg`/`jj` diff, and saves its reports in `.sdd_egm_audit/`. |
| **Standalone (Zero Setup)** | `$sdd-egm-test-audit [path] [--diff] [--focus "<question>"]` | Runs the 4 test goldfish on the unit tests and AI evals of a repo, folder, or uncommitted `git`/`hg`/`jj` diff, and saves its reports in `.sdd_egm_audit/`. |
| **Standalone (Zero Setup)** | `$sdd-egm-guide [query]` | Explains how the plugin and its skills work, shows a live per-subsystem progress table with the next command to run, looks up flags, or runs `doctor` link checks. |

The guides in the main folder write each command in its short form, such as `/sdd-egm-code-audit`. In Codex, type `$sdd-egm-code-audit`.

---

## Docs

| What You Need | Where |
| :--- | :--- |
| **Command lookup** | [**Command Cheatsheet**](docs/cheatsheet.md) |
| **Error recovery** | [**Troubleshooting**](docs/troubleshooting.md) |
| **Workflow guides** | [**Developer Workflows**](https://github.com/google/sdd-egm/blob/main/docs/developer-workflows.md) · [**Standalone Audit Guide**](https://github.com/google/sdd-egm/blob/main/docs/audit-guide.md) · [**Guided Builder Playbook**](https://github.com/google/sdd-egm/blob/main/docs/guided-builder.md) |
| **Rules for code and tests** | [**Default Rules and Your Rules File**](https://github.com/google/sdd-egm/blob/main/docs/repo-rules-starter.md) |
| **Schemas and the 29 goldfish** | [**Technical Reference**](https://github.com/google/sdd-egm/blob/main/docs/reference.md) |
| **Slide overview** | [**28-Slide Overview Deck**](https://github.com/google/sdd-egm/blob/main/docs/assets/sdd-egm-overview.pdf) |

---

## Security & License

Licensed under the [Apache License, Version 2.0](https://github.com/google/sdd-egm/blob/main/LICENSE). See [CONTRIBUTING.md](https://github.com/google/sdd-egm/blob/main/CONTRIBUTING.md) for contribution guidelines.

Eligibility for the [Google Open Source Software Vulnerability Rewards Program](https://bughunters.google.com/open-source-security) is determined by the [Google Open Source Software Vulnerability Reward Program Rules](https://bughunters.google.com/about/rules/open-source/google-open-source-software-vulnerability-reward-program-rules).
