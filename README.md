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

# Elephant-Goldfish Spec-Driven Development (SDD-EGM)

<img align="right" src="harnesses/antigravity/assets/icon.png" width="140" alt="SDD-EGM retro robot mascot holding a goldfish bowl">

> **Disclaimer:** This is not an officially supported Google product. This project is an experimental prototype provided on an "as-is" basis without dedicated staffing or support.

**SDD-EGM** is a spec-driven development plugin for AI coding agents, available for **Google Antigravity**, **Claude Code**, and **Codex**. It is built for **Forward Deployed Engineers (FDEs)**, **solo engineers**, and **small teams** shipping **0-to-1 software and AI projects**. When you are starting from a rough problem or empty repo—without an existing platform architecture, test harness, or a bench of human reviewers—SDD-EGM takes your project from initial scoping to tested, reviewed code while keeping design decisions, tests, and implementation separated so a single chat session never grades its own work.

---

## Why SDD-EGM?

AI coding agents optimize heavily for **completing the goal in front of them**. When you give a single session one broad goal—*"build this feature"*—it will often resolve ambiguous requirements with silent assumptions, take risky workarounds to get past blockers, rationalize its own shortcuts when asked to self-review, or bend tests to match whatever it happened to build.

SDD-EGM counters this by breaking development into a **sequence of narrow goals**—and pairing every authoring step with **separate AI conversations whose sole goal is to find fault** in what is being built:

* 🐘 **The elephant (surface decisions, don't rush to code)**: Your main conversation's goal is to interview you one question at a time, expose trade-offs upfront, and write agreed decisions into files on disk (`architecture_brief.md` and each subsystem's `design.md`) before any code exists.
* 🐟 **The goldfish (goal: find fault, not ship)**: Isolated critic subagents start in fresh conversations with only the written documents or code—never the drafting chat—and are tasked strictly with hunting down hidden assumptions, dangerous workarounds, security gaps, and weak tests.
* 🔴🟢 **Red, then green (separate the test author from the code author)**: One agent writes failing tests from the approved requirements, and test-auditor goldfish verify those tests would catch broken code. Once you approve, the tests are locked against edits and a separate coding agent must make the implementation pass them—after which **code-auditor goldfish inspect the implementation to make sure the coder didn't take shortcuts just to satisfy the tests** (catching hardcoded returns, hollow stubs, ignored inputs, swallowed errors, or security gaps).

![Red, Green, and Review workflow in /sdd-egm-build](docs/assets/diagrams/build-red-green.png)

## Design Philosophy

[Dave Rensin's original Elephant & Goldfish essay](https://drensin.medium.com/elephants-goldfish-and-the-new-golden-age-of-software-engineering-c33641a48874) highlighted the value of using independent, short-session auditors in separate conversations (the **Goldfish**) to stress-test ideas and overcome the sycophancy of a long-running chat.

The view that motivated **SDD-EGM** is that while many developers using AI tools were already doing a manual version of that with a second chat tab, spinning up half a dozen narrow reviewers by hand and reconciling their feedback is too tedious to do regularly. What stood out in [`google/elephant-goldfish-model` (EGM)](https://github.com/google/elephant-goldfish-model) was its **synthesizer**—making it easy to run many independent, single-lens goldfish in parallel and address their combined findings in one place without bloating the main conversation's context window.

**SDD-EGM** extends that synthesizer pattern from design review to the **entire 0-to-1 build lifecycle**—the workflow FDEs, solo engineers, and small teams run when taking a project from an ambiguous idea to tested code. Instead of stopping once a design doc is reviewed, it pairs every stage of the build with its own synthesizer-coordinated critic swarm.

Because many 0-to-1 builds today are **AI agents and LLM-powered apps**, SDD-EGM also includes four goldfish for AI-specific mistakes (skipped automatically on non-AI projects):

* **Agentic Safety** *(architecture)*: Checks that agents have loop limits, don't feed untrusted content (like emails or web pages) straight into powerful tools, and enforce approvals in code instead of just telling the prompt to *"ask first."*
* **Eval Rigor** *(tests)*: Checks that AI evals actually run your real prompt and model—catching tests that mock out the LLM, paste a copy of the prompt into the test file, or only test friendly inputs.
* **Agentic Security** *(code & skills)*: Checks prompts, skills, and helper scripts for command injection, read-only agents given write or shell tools, and safety rules promised in a prompt that the code never actually enforces.
* **Prompt Governance** *(prompts & configs)*: Checks for leaked API keys or personal data in examples, declared tools the agent never uses, open-ended goals with no stop condition, overly verbose prompts that waste tokens, and deprecated or shut-down models.

### Choosing Between [`google/elephant-goldfish-model` (EGM)](https://github.com/google/elephant-goldfish-model) and SDD-EGM

* **Use [`google/elephant-goldfish-model` (EGM)](https://github.com/google/elephant-goldfish-model)** when you want a **lighter-weight, multi-harness design and document workflow**—running across Claude Code, Codex, Cursor, Copilot, and Antigravity, designing feature slices in established codebases (or critiquing non-software proposals with configurable document standards), bootstrapping repo documentation (`/egm-bootstrap`), or checking doc-to-code drift (`/egm-drift-report`).
* **Use `SDD-EGM`** when you are building **0-to-1 software or AI projects in Antigravity, Claude Code, or Codex** and want an end-to-end build pipeline that decomposes a rough idea into ordered, independently testable **subsystems** (called **cuts** in `architecture_brief.md`) and carries each subsystem through numbered requirements, failing-first tests, locked-test coding, AI evaluations, and code/security audits—or when you want standalone software plan reviews (`/sdd-egm-review <plan.md>`) and code or test audits (`/sdd-egm-code-audit`, `/sdd-egm-test-audit`). *(If you are coming from EGM: EGM's single-feature `/egm-brainstorm` + `/egm-draft` maps to `/sdd-egm-draft-and-discuss` here, while `/sdd-egm-architect` is reserved for multi-subsystem architecture decomposition.)*

---

## Start Here: Choose Your Guide

| Who You Are / What You Need | Recommended Starting Point |
| :--- | :--- |
| **Developers, FDEs & Solo Engineers** building 0-to-1 projects or configuring tests, VCS & AI evals | [**Developer Workflows (`docs/developer-workflows.md`)**](docs/developer-workflows.md) — entry-point matrix, archetypes, `git`/`hg`/`jj` & `.gitignore`, language test layouts, and AI evals |
| **Auditing an existing repo or PR diff** with zero setup (no briefs or designs required) | [**Standalone Audit Guide (`docs/audit-guide.md`)**](docs/audit-guide.md) — `/sdd-egm-code-audit`, `/sdd-egm-test-audit`, `--diff`, `--focus`, what the 11 goldfish check, and how to read audit verdicts |
| **Less-technical builders** (PMs, analysts, researchers, or anyone wanting a plain-English walkthrough without dev jargon) | [**Guided Builder Playbook (`docs/guided-builder.md`)**](docs/guided-builder.md) — plain-English glossary, step-by-step walkthrough, and how stage approvals & review triage work |
| **Setting your repo's coding rules** (names, doc comments, tests, file layout) | [**Repository Rules File Starter (`docs/repo-rules-starter.md`)**](docs/repo-rules-starter.md) — a starter `AGENTS.md` to copy into your repo, and how `/sdd-egm-build` passes it to every writer and goldfish |
| **Visual / Slide Overview** | [**28-Slide Overview Deck (`docs/assets/sdd-egm-overview.pdf`)**](docs/assets/sdd-egm-overview.pdf) |
| **Lookup & Error Recovery** | [**Schemas & 29-Goldfish Reference (`docs/reference.md`)**](docs/reference.md) · **Command Cheatsheet** ([Antigravity](harnesses/antigravity/docs/cheatsheet.md) · [Claude Code](harnesses/claude-code/docs/cheatsheet.md) · [Codex](harnesses/codex/docs/cheatsheet.md)) · **Troubleshooting** ([Antigravity](harnesses/antigravity/docs/troubleshooting.md) · [Claude Code](harnesses/claude-code/docs/troubleshooting.md) · [Codex](harnesses/codex/docs/troubleshooting.md)) |

---

## Quick Overview: The 8 Skills

> **Start at `/sdd-egm-draft-and-discuss` for smaller projects:** For self-contained builds—like creating an email bot or a dashboard to display key metrics—starting directly at `/sdd-egm-draft-and-discuss "<idea>"` (followed by `review` → `build`) is likely enough. Reserve `/sdd-egm-architect` for larger, ambiguous projects with multiple subsystems and lots of undetermined parameters.

> **Typing the commands:** This page and the guides write each command in its short form, such as `/sdd-egm-code-audit`. Antigravity takes it as written. Claude Code puts the plugin name in front: `/sdd-egm:sdd-egm-code-audit`. Codex invokes it with `$sdd-egm-code-audit` (or run `/skills` to pick it from the skills menu).

Pick the entry point that matches your starting state—`/sdd-egm-architect` for a large multi-subsystem build (decomposing the system into ordered, independently testable **subsystems**, called **cuts** in `architecture_brief.md`), `/sdd-egm-draft-and-discuss` for a single project or feature, `/sdd-egm-review <plan.md>` for an existing design doc, or `/sdd-egm-code-audit` and `/sdd-egm-test-audit` on existing code:

* **1. Architecture Phase (Once per Project)**: `/sdd-egm-architect` → `/sdd-egm-architect-review`
* **2. Subsystem Loop (Repeat for Each Subsystem)**: `/sdd-egm-draft-and-discuss` → `/sdd-egm-review` → `/sdd-egm-build`
* **Standalone (Run Any Time, Zero Setup)**: `/sdd-egm-code-audit`, `/sdd-egm-test-audit`, `/sdd-egm-guide`

![SDD-EGM full pipeline: architecture phase, per-cut design-to-code loop, and the standalone code and test audits](docs/assets/diagrams/pipeline-overview.png)

| Phase | Command | Purpose |
| :--- | :--- | :--- |
| **1. Architecture (Once per Project)** | `/sdd-egm-architect "<idea>"` | One-at-a-time interview + 3 approved stages producing `docs/openspec/architecture_brief.md` (`DRAFT`) with scope boundaries and ordered subsystem cuts. |
| **1. Architecture (Once per Project)** | `/sdd-egm-architect-review` | 10 goldfish agents stress-test the architectural brief in parallel; after you triage findings in chat, the brief is marked `HARDENED`. |
| **2. Per Subsystem** | `/sdd-egm-draft-and-discuss [<subsystem> \| "<intent>"]` | Designs a planned subsystem from the hardened brief, adds a new one, or designs a standalone feature with no brief (`specs/<subsystem>/design.md`). |
| **2. Per Subsystem** | `/sdd-egm-review [<subsystem> \| <path/to/plan.md>]` | 8 goldfish agents stress-test `design.md` (or any standalone Markdown plan) before tests are written. |
| **2. Per Subsystem** | `/sdd-egm-build <subsystem>` | Writes failing tests first → 4 test goldfish → locks tests → writes passing code → 7 code goldfish → checks off `[x]` deliverables in the Deliverable Status table of `design.md`. |
| **Standalone (Zero Setup)** | `/sdd-egm-code-audit [path] [--diff] [--focus "<question>"]` | Runs the 7 code goldfish on the code and prompts of a repo, folder, or uncommitted `git`/`hg`/`jj` diff without editing your files ([Audit Guide](docs/audit-guide.md)). |
| **Standalone (Zero Setup)** | `/sdd-egm-test-audit [path] [--diff] [--focus "<question>"]` | Runs the 4 test goldfish on the unit tests and AI evals of a repo, folder, or uncommitted `git`/`hg`/`jj` diff without editing your files ([Audit Guide](docs/audit-guide.md)). |
| **Standalone (Zero Setup)** | `/sdd-egm-guide [query]` | Explains how the plugin and its skills work, shows a live per-subsystem progress table with the next command to run, looks up flags, or runs `doctor` link checks. |

---

## Install & Setup

SDD-EGM ships as one plugin per harness. Each plugin folder is complete on its own, and all three provide the same 8 skills and 37 agents.

| Harness | Install | Setup Guide |
| :--- | :--- | :--- |
| **Google Antigravity** | `agy plugin install https://github.com/google/sdd-egm/tree/main/harnesses/antigravity` | [**`harnesses/antigravity/`**](harnesses/antigravity/README.md) |
| **Claude Code** | `claude plugin marketplace add google/sdd-egm && claude plugin install sdd-egm@sdd-egm` | [**`harnesses/claude-code/`**](harnesses/claude-code/README.md) |
| **Codex** *(experimental)* | `codex plugin marketplace add google/sdd-egm && codex plugin add sdd-egm@sdd-egm` | [**`harnesses/codex/`**](harnesses/codex/README.md) |

Each plugin's README covers local installs, requirements, permissions, and where audit reports are saved. For Codex, set `features.plugins = true`, `features.multi_agent = true`, `[agents] max_threads = 6`, and `[agents] max_depth = 2` in `~/.codex/config.toml` before running reviews or audits (see [`harnesses/codex/README.md`](harnesses/codex/README.md)). The Codex plugin is marked experimental while live end-to-end testing completes. If something does not work, please open an [issue](https://github.com/google/sdd-egm/issues).

```text
sdd-egm/
├── harnesses/
│   ├── antigravity/    # the plugin for Google Antigravity
│   ├── claude-code/    # the plugin for Claude Code
│   └── codex/          # the plugin for Codex (experimental)
├── docs/               # guides and diagrams shared across all three plugins
└── tests/              # unit tests for the scripts of all three plugins
```

---

## Security & License

Licensed under the [Apache License, Version 2.0](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

Eligibility for the [Google Open Source Software Vulnerability Rewards Program](https://bughunters.google.com/open-source-security) is determined by the [Google Open Source Software Vulnerability Reward Program Rules](https://bughunters.google.com/about/rules/open-source/google-open-source-software-vulnerability-reward-program-rules).
