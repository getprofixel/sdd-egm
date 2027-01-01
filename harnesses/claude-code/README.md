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

# SDD-EGM for Claude Code

> **Disclaimer:** This is not an officially supported Google product. This project is an experimental prototype provided on an "as-is" basis without dedicated staffing or support.

This folder is the **SDD-EGM** plugin for **Claude Code**. SDD-EGM is a spec-driven development plugin that takes a project from initial scoping to tested, reviewed code, with design decisions written down and approved before any code is written.

For what SDD-EGM does and how to work with it, start at the [**main README**](https://github.com/google/sdd-egm/blob/main/README.md).

---

## Install & Setup

| Method | Command |
| :--- | :--- |
| **From GitHub** | `claude plugin marketplace add google/sdd-egm && claude plugin install sdd-egm@sdd-egm` |
| **From a local clone** | `claude --plugin-dir /path/to/sdd-egm/harnesses/claude-code` |

Validate a local clone with `claude plugin validate /path/to/sdd-egm/harnesses/claude-code/.claude-plugin/plugin.json`, then run `/sdd-egm:guide` to confirm.

### Requirements

* **Claude Code 2.1.271 or later**: Every agent except the test writer sets `omitClaudeMd`, which older versions do not support.
* **Nested subagents**: Reviews and audits run two levels of subagents below your conversation. The default limit allows this (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` is 3). A value of `1` turns nesting off, and reviews and audits then cannot run.
* **Claude Cowork is not supported**: Its subagents cannot start other subagents.

### Before Your First Run

* **Rules for code and tests (optional)**: Every `/sdd-egm:build` run follows SDD-EGM's [**default rules**](https://github.com/google/sdd-egm/blob/main/docs/repo-rules-starter.md) for names, doc comments, tests, and file layout. To change them, copy them into your repository as `CLAUDE.md` (the build also accepts `AGENTS.md`) and edit them: where your file and the defaults differ, your file wins.
* **Build history**: Builds make path-scoped local commits for each step with durable changes. Original Red tests, review reports, repaired tests, passing code and final status remain distinct. No automatic push. See [checkpoint rules](skills/build/references/checkpoints.md).
* **Works with `git`, `hg`, `jj`, or plain folders**: `/sdd-egm:build`, `/sdd-egm:code-audit`, and `/sdd-egm:test-audit` detect `git`, Mercurial (`hg`), Jujutsu (`jj`), or non-VCS folders automatically.
* **Host tools**: `python3` for the plugin's own scripts, plus your project's test runner (`pytest`, `go test`, `npm test`, `cargo test`). Container subsystems targeting a `Dockerfile`/`Containerfile` additionally check for `hadolint`, and infrastructure subsystems targeting `*.tf`/`*.tofu` check for `terraform` or `tofu` upfront before starting.

### Subagent models and effort

You choose the main conversation's model and effort. SDD-EGM never changes them. With per-launch overrides available, the plugin requests:

| Role | Fable session | Opus session | Sonnet, lighter or unknown session |
| --- | --- | --- | --- |
| Architecture Review heavy reviewers (2: Algorithm & Subsystem DAG) and Red implementer (1) | Opus High | Selected Opus model and effort | Inherit |
| Design, Code, and Test heavy reviewers (11) | Opus Medium | Selected Opus model and effort | Inherit |
| Synthesizers (4) | Sonnet Extra High | Sonnet Extra High | Inherit |
| Design and architecture remediators (2) | Sonnet Extra High | Sonnet Extra High | Sonnet Extra High |
| Lighter reviewers (17) | Sonnet High | Sonnet High | Sonnet High |

For example, selecting Fable Max does not request Max for the reviewers. The Architecture Review synthesizer requests `model: opus` and `effort: high` for its 2 heavy reviewers, the Design, Code, and Test synthesizers request `model: opus` and `effort: medium` for their 11 heavy reviewers, and the build skill requests `model: opus` with `effort: high` for new Red implementers. In Opus sessions where `Agent` only accepts short model aliases (`opus`/`sonnet`/`haiku`), synthesizers still run on Sonnet Extra High and restore heavy reviewers via `model: opus` at the session's active effort (inheriting instead if you pinned a non-default Opus version that differs from the `opus` alias). A resumed worker keeps its existing session.

These are defaults, not guarantees. The `opus` and `sonnet` aliases follow your provider. User preferences and managed settings take precedence. If the intended heavy model and effort cannot be set for nested reviewers, both synthesizer and heavy reviewers inherit instead; that can use Fable. If a heavy override fails **after** launching a lighter synthesizer, the review is marked incomplete instead of retrying on Sonnet. Remediators can fall back to High. Check `/tasks` for the actual model and effort.

### Background work and reviewer scheduling

Up to four reviewers run at once, queued in interleaved heavy/light order so both model tiers start immediately. Each completed review frees a slot for the next one. The synthesizer passes `run_in_background: true` on nested `Agent` calls where supported so results return individually as each reviewer finishes. If Claude Code only returns nested results in groups, the plugin waits for that group. Each swarm reports its observed peak and scheduling mode. Run `/sdd-egm:guide doctor` to check nesting and concurrency settings. Check `/tasks` before restarting work; a pending background task is not a failed review.

During a build, the orchestrator uses `SendMessage` to continue an idle Red worker on a related test repair when available (while implementing production code directly under SHA-256 test locks). If continuation is unavailable, a fresh Red worker receives the inputs and failure details. Step 5 additive test updates and audits start fresh.

### Permissions

Claude Code asks before it runs a tool that you have not allowed. SDD-EGM uses these tools:

| What runs | Who runs it | Tool |
| :--- | :--- | :--- |
| Test, lint, and build commands | Your main conversation and the test writer in `/sdd-egm:build` | `Bash` |
| Plugin scripts (`python3 <plugin folder>/scripts/...`) and version control commands | Your main conversation | `Bash` |
| Web searches and page fetches | Your main conversation, review and audit agents, and the test writer | `WebSearch`, `WebFetch` |
| Reads of the plugin's own reference files and docs | Your main conversation | `Read` |
| Reports, documents, tests, and code in your project | Your main conversation, synthesizers, remediators, and the test writer | `Write`, `Edit` |

You can answer each prompt as it comes, or allow the tools ahead of time. To change your settings, add rules to `permissions.allow` in `.claude/settings.json` for one project, or in `~/.claude/settings.json` for all your projects:

```json
{
  "permissions": {
    "allow": [
      "Bash(pytest:*)",
      "WebSearch",
      "WebFetch(domain:python.org)",
      "WebFetch(domain:pypa.io)",
      "WebFetch(domain:pypi.org)",
      "WebFetch(domain:pytest.org)",
      "WebFetch(domain:npmjs.com)",
      "WebFetch(domain:nodejs.org)",
      "WebFetch(domain:typescriptlang.org)",
      "WebFetch(domain:developer.mozilla.org)",
      "WebFetch(domain:go.dev)",
      "WebFetch(domain:rust-lang.org)",
      "WebFetch(domain:crates.io)",
      "WebFetch(domain:docs.rs)",
      "WebFetch(domain:endoflife.date)",
      "WebFetch(domain:osv.dev)",
      "WebFetch(domain:nist.gov)",
      "WebFetch(domain:ai.google.dev)",
      "WebFetch(domain:cloud.google.com)",
      "WebFetch(domain:platform.openai.com)",
      "WebFetch(domain:platform.claude.com)",
      "WebFetch(domain:docs.aws.amazon.com)",
      "WebFetch(domain:learn.microsoft.com)",
      "WebFetch(domain:arxiv.org)",
      "WebFetch(domain:rfc-editor.org)",
      "WebFetch(domain:ietf.org)",
      "Read(//absolute/path/to/the/plugin/skills/**)",
      "Read(//absolute/path/to/the/plugin/docs/**)"
    ]
  }
}
```

* Replace `pytest` with your project's own test, lint, and build commands.
* The domains are the documentation and package-registry sites the agents prefer. An agent stops fetching after the first fetch you deny.
* Replace the two `Read` paths with the folder Claude Code installed the plugin in.
* The sample does not cover the plugin's scripts, your version control commands, or the plugin's `README.md`. Add rules for those too, or answer those prompts as they come.
* Allow specific commands and sites, not everything. Claude Code's permissions documentation describes the rule syntax.

### Audit Reports

`/sdd-egm:code-audit` and `/sdd-egm:test-audit` save their reports in `.sdd_egm_audit/` at the root of your repository and edit no other file. Add `.sdd_egm_audit/` to your `.gitignore` to keep the reports out of version control.

---

## Commands

Claude Code puts the plugin name in front of each skill name, so every command starts with `/sdd-egm:`.

| Phase | Command | Purpose |
| :--- | :--- | :--- |
| **1. Architecture (Once per Project)** | `/sdd-egm:architect "<idea>"` | One-at-a-time interview + 3 approved stages producing `docs/openspec/architecture_brief.md` (`DRAFT`) with scope boundaries and ordered subsystem cuts. |
| **1. Architecture (Once per Project)** | `/sdd-egm:architect-review` | 10 goldfish agents stress-test the architectural brief in parallel; after you triage findings in chat, the brief is marked `HARDENED`. |
| **2. Per Subsystem** | `/sdd-egm:design [<subsystem> \| "<intent>"]` | Designs a planned subsystem from the hardened brief, adds a new one, or designs a standalone feature with no brief (`specs/<subsystem>/design.md`). |
| **2. Per Subsystem** | `/sdd-egm:review [<subsystem> \| <path/to/plan.md>]` | 8 goldfish agents stress-test `design.md` (or any standalone Markdown plan) before tests are written. |
| **2. Per Subsystem** | `/sdd-egm:build <subsystem>` | Sketches build plan → Red writes failing tests → 5 test goldfish → locks tests → Elephant implements & tries the real software → 7 code goldfish → checks off `[x]` deliverables in `design.md`. |
| **Standalone (Zero Setup)** | `/sdd-egm:code-audit [path] [--diff] [--focus "<question>"]` | Runs the 7 code goldfish on the code and prompts of a repo, folder, or uncommitted `git`/`hg`/`jj` diff, and saves its reports in `.sdd_egm_audit/`. |
| **Standalone (Zero Setup)** | `/sdd-egm:test-audit [path] [--diff] [--focus "<question>"]` | Runs the 5 test goldfish on the unit tests, verification strategy, and AI evals of a repo, folder, or uncommitted `git`/`hg`/`jj` diff, and saves its reports in `.sdd_egm_audit/`. |
| **Standalone (Zero Setup)** | `/sdd-egm:guide [query]` | Explains how the plugin and its skills work, shows a live per-subsystem progress table with the next command to run, looks up flags, or runs `doctor` link checks. |

The guides in the main folder write each command as `/sdd-egm-<skill>`, such as `/sdd-egm-code-audit`. In Claude Code, type `/sdd-egm:<skill>`, such as `/sdd-egm:code-audit`.

---

## Docs

| What You Need | Where |
| :--- | :--- |
| **Command lookup** | [**Command Cheatsheet**](docs/cheatsheet.md) |
| **Error recovery** | [**Troubleshooting**](docs/troubleshooting.md) |
| **Workflow guides** | [**Developer Workflows**](https://github.com/google/sdd-egm/blob/main/docs/developer-workflows.md) · [**Standalone Audit Guide**](https://github.com/google/sdd-egm/blob/main/docs/audit-guide.md) · [**Guided Builder Playbook**](https://github.com/google/sdd-egm/blob/main/docs/guided-builder.md) |
| **Rules for code and tests** | [**Default Rules and Your Rules File**](https://github.com/google/sdd-egm/blob/main/docs/repo-rules-starter.md) |
| **Schemas and the 30 goldfish** | [**Technical Reference**](https://github.com/google/sdd-egm/blob/main/docs/reference.md) |
| **Slide overview** | [**28-Slide Overview Deck**](https://github.com/google/sdd-egm/blob/main/docs/assets/sdd-egm-overview.pdf) |

---

## Security & License

Licensed under the [Apache License, Version 2.0](https://github.com/google/sdd-egm/blob/main/LICENSE). See [CONTRIBUTING.md](https://github.com/google/sdd-egm/blob/main/CONTRIBUTING.md) for contribution guidelines.

Eligibility for the [Google Open Source Software Vulnerability Rewards Program](https://bughunters.google.com/open-source-security) is determined by the [Google Open Source Software Vulnerability Reward Program Rules](https://bughunters.google.com/about/rules/open-source/google-open-source-software-vulnerability-reward-program-rules).
