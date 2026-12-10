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

> **Status (Experimental — Pending Live End-to-End Test):** Offline manifest, concordance, and packaging checks pass, while full live end-to-end session testing in Codex is still pending. If something does not work, please open an [issue](https://github.com/google/sdd-egm/issues).

---

## Install & Setup

### 1. Enable Plugins & Nested Subagents (`~/.codex/config.toml`)

Add the following settings to `~/.codex/config.toml` before installing and running SDD-EGM:

```toml
[features]
plugins = true
multi_agent = true

[agents]
max_threads = 6
max_depth = 2
```

* **`features.plugins = true`**: Enables `codex plugin` marketplace and plugin commands on Codex builds that gate plugins behind a feature flag.
* **`features.multi_agent = true`**: Enables Codex subagent orchestration (`spawn_agent`, `wait_agent`, and `close_agent` on V1). Frontier Codex models and builds configured with `multi_agent_v2 = true` are supported automatically.
* **`[agents] max_threads = 6`**: Frontier Codex models default to Multi-Agent V2, whose default concurrency cap permits only `3` spawned subagents per session (`4` threads including the root thread). Setting `max_threads = 6` configures `6` concurrent subagents in both V1 and V2 so `1` active synthesizer plus `4` parallel goldfish reviewers (`5 <= 6`) can run together in a single wave.
* **`[agents] max_depth = 2`**: Architecture reviews, design reviews, test audits, and code audits dispatch a synthesizer at depth `1`, which in turn spawns parallel fresh-context goldfish reviewers at depth `2`. Codex V1's default `max_depth = 1` blocks that second hop (V2 ignores `max_depth`).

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

### Subagent Models (Optional)

Every SDD-EGM subagent runs on the model of your Codex session unless you set a subagent default under `[agents]` in `~/.codex/config.toml`:

```toml
[agents]
default_subagent_model = "<model-name>"
default_subagent_reasoning_effort = "medium"
```

* **Applies to all 37 subagents**: Codex uses these defaults for every subagent that a skill or synthesizer spawns, including the synthesizers, the test writer, and the coder. SDD-EGM spawns each role as a general-purpose subagent, so Codex cannot give one role a different model from another.
* **No lighter tier on Codex**: The SDD-EGM plugins for other harnesses run 18 of the 37 agents on a lighter model and keep the other 19 on the model of your session. The Codex plugin has no such split. A lighter default here also moves the 19 reasoning-heavy agents to that model, so leave both keys unset unless you want that trade.

### Before Your First Run

* **Local execution required**: `.codex-plugin/plugin.json` sets `"requires_local_executor": true` because SDD-EGM executes local Python concordance/test-lock scripts, VCS commands, and project test runners.
* **Add a rules file to your repo (recommended)**: Copy the [**starter rules file**](https://github.com/google/sdd-egm/blob/main/docs/repo-rules-starter.md) into your repository as `AGENTS.md` and edit it to fit your project. `$sdd-egm-build` passes it to the test writer, the code writer, and every test and code goldfish, so names, doc comments, tests, and file layout follow it from the first draft. Nothing creates this file for you. Without it the build still runs, but two goldfish check names and doc comments only after the code is written, and the layout rules do not apply.
* **Works with `git`, `hg`, `jj`, or plain folders**: `$sdd-egm-build`, `$sdd-egm-code-audit`, and `$sdd-egm-test-audit` detect `git`, Mercurial (`hg`), Jujutsu (`jj`), or non-VCS folders automatically.
* **Host tools**: `python3` and `rg` (`ripgrep`), plus your project's test runner (`pytest`, `go test`, `npm test`, `cargo test`). Container subsystems targeting a `Dockerfile`/`Containerfile` additionally check for `hadolint`, and infrastructure subsystems targeting `*.tf`/`*.tofu` check for `terraform` or `tofu` upfront before starting.

### Sandbox, Approvals & Tools

SDD-EGM maps its roles onto Codex's built-in tools:

| What runs | Who runs it | Tool |
| :--- | :--- | :--- |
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
| **1. Architecture (Once per Project)** | `$sdd-egm-architect-review` | 10 goldfish agents stress-test the architectural brief in parallel waves; after you triage findings in chat, the brief is marked `HARDENED`. |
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
| **Rules file for your repo** | [**Repository Rules File Starter**](https://github.com/google/sdd-egm/blob/main/docs/repo-rules-starter.md) |
| **Schemas and the 29 goldfish** | [**Technical Reference**](https://github.com/google/sdd-egm/blob/main/docs/reference.md) |
| **Slide overview** | [**28-Slide Overview Deck**](https://github.com/google/sdd-egm/blob/main/docs/assets/sdd-egm-overview.pdf) |

---

## Security & License

Licensed under the [Apache License, Version 2.0](https://github.com/google/sdd-egm/blob/main/LICENSE). See [CONTRIBUTING.md](https://github.com/google/sdd-egm/blob/main/CONTRIBUTING.md) for contribution guidelines.

Eligibility for the [Google Open Source Software Vulnerability Rewards Program](https://bughunters.google.com/open-source-security) is determined by the [Google Open Source Software Vulnerability Reward Program Rules](https://bughunters.google.com/about/rules/open-source/google-open-source-software-vulnerability-reward-program-rules).
