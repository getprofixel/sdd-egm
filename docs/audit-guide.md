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

# Standalone Codebase & Diff Audits (`/sdd-egm-code-audit`, `/sdd-egm-test-audit`)

Run SDD-EGM's **7 code goldfish** (`/sdd-egm-code-audit`) or **5 test goldfish** (`/sdd-egm-test-audit`) on any existing repository, folder, or uncommitted diff (`git`, `hg`, or `jj`) with **zero setup**—no `architecture_brief.md` or `design.md` required, and **none of your files are ever edited**.

* **0-to-1 Build Workflows**: [**Developer Workflows**](developer-workflows.md) · **Flag Matrix**: **Command Cheatsheet** ([Antigravity](../harnesses/antigravity/docs/cheatsheet.md) · [Claude Code](../harnesses/claude-code/docs/cheatsheet.md) · [Codex](../harnesses/codex/docs/cheatsheet.md)) · **30 Goldfish Rubrics**: [**Technical Reference (`reference.md`)**](reference.md) · **Errors**: **Troubleshooting** ([Antigravity](../harnesses/antigravity/docs/troubleshooting.md) · [Claude Code](../harnesses/claude-code/docs/troubleshooting.md) · [Codex](../harnesses/codex/docs/troubleshooting.md))

> **Typing the commands:** This guide writes each command as `/sdd-egm-<skill>`, such as `/sdd-egm-code-audit`. Antigravity takes it as written. Claude Code uses `/sdd-egm:<skill>`, such as `/sdd-egm:code-audit`. Codex invokes it with `$sdd-egm-code-audit` (or run `/skills` to pick it from the skills menu).

---

## 1. Common Commands

You can pass structured flags or write what you want in plain English:

| Goal | Command |
| :--- | :--- |
| **Audit the code and prompts of a repository or subdirectory** | `/sdd-egm-code-audit` or `/sdd-egm-code-audit src/auth` |
| **Audit test & AI eval quality** | `/sdd-egm-test-audit` or `/sdd-egm-test-audit tests/` |
| **Pre-PR check on uncommitted changes** (`git`, `hg`, or `jj`, including untracked files) | `/sdd-egm-code-audit --diff` *(or `/sdd-egm-code-audit "check my uncommitted changes"`)*; add `/sdd-egm-test-audit --diff` for the changed tests |
| **Audit an early prototype that has no tests yet** | `/sdd-egm-code-audit` *(the zero-test blocker belongs to `/sdd-egm-test-audit`)* |
| **Check a specific risk or contract claim (`--focus`)** | `/sdd-egm-code-audit src/api --focus "verify retry backoff matches the API spec"` |

* **Large repositories (`>150` candidate files)**: The skill prints file counts per top-level directory and asks you to narrow `target_path` or confirm before launching subagents.
* **Ignored & vendored paths**: Automatically respects `.gitignore` / `hg` / `jj` ignore rules and skips `vendor/`, `third_party/`, `node_modules/`, lockfiles, build outputs, and `docs/openspec/specs/**`.

---

## 2. What the 12 Goldfish Critics Check

Both commands partition your target files into **production code**, **unit/integration tests**, **live LLM/agent evals**, and **prompt/agent files**. Each command runs one audit:

1. **Test Rigor Audit (`/sdd-egm-test-audit`, 5 goldfish)**:
   * **Test Rigor**: Flags tautological assertions, missing boundary or error-path coverage, and tests that still pass when logic breaks.
   * **Test Fidelity**: Verifies tests invoke real production modules (no SUT bypass), checks fake/stub contract fidelity against real dependencies, catches shared state leaks, and flags brittle change-detector expectations.
   * **Test Maintainability**: Flags hand-rolled regex/lexer DSL parsers or brittle prose stdout scrapers inside tests and duplicated inline eval validators, and holds the tests to the rules for test shape, names, and doc comments (SDD-EGM's defaults plus your rules file; `🟡 Major` ceiling).
   * **Eval Rigor** *(runs automatically when test files call real LLM/agent SDKs)*: Checks live evaluation rubrics, thresholds, and mock masquerading.
   * **Practical Verification**: Bidirectional audit checking whether human-facing cuts have proportionate real-environment trials while catching fake-environment simulators and brittle prose automation.
   * *Note*: Executable code with zero test files triggers a `NO_TEST_FILES_GENERATED` blocker—run `/sdd-egm-code-audit` instead when auditing intentionally untested spikes.
2. **Code Critic Audit (`/sdd-egm-code-audit`, 7 goldfish)**:
   * **Authenticity**: Hunts hardcoded returns, hollow stubs, ignored parameters, weakened tests in `TestDiff` (`--diff`), and mismatches between code and `README.md` / doc promises.
   * **Security**: Injection flaws, auth/input validation gaps, path traversal, and hardcoded secrets.
   * **Agentic Security**: Inspects both code and agent/prompt blueprints (`SKILL.md`, `agents/*.md`, `rules/*.md`, `.prompt`, `plugin.json`) for prompt injection, unsafe tool/shell execution, and missing guardrails.
   * **Runtime Resilience**: Missing timeouts, unbounded retries or queues, swallowed exceptions, and resource leaks.
   * **General Defects**: Reads code and executable prompt/skill files as a whole without a narrow checklist and flags concrete inputs, prior states, or call sequences where actual behavior diverges from intended behavior.
   * **Prompt Governance**: Inspects prompts and LLM SDK calls for unpinned models, brittle output parsing, and contradictory instructions.
   * **Contract & Readability**: Holds the code to the rules for names, doc comments, and layout (SDD-EGM's defaults plus your rules file), and flags hand-rolled parsers, dead code, and output a reader could not use (`🟡 Major` ceiling).

---

## 3. Reading the Report

* **Where the reports are saved**: The report (`sdd_egm_code_audit_report.md` or `sdd_egm_test_audit_report.md`) and its sub-report are saved as files, and a short briefing is shown in chat. On Antigravity the files go to artifact folders outside your repository, so nothing is written into it. On Claude Code and Codex they go to `.sdd_egm_audit/` at the root of your repository; add that folder to your `.gitignore`.
* **Spot-checked provenance**: Before presenting the report, the main agent re-reads cited lines for Blocker and Major findings and labels each one **`Confirmed in code (<file>:<lines>)`** vs. **`Reported by auditor`**.
* **Focus answers**: When `--focus "<question>"` is supplied, Section 1 (`Scope & Executive Summary`) includes a dedicated **`Audit Focus Resolution`** answering your question with code citations.
* **What `🟢 APPROVED` means without a design**: Because standalone mode has no `design.md` defining intended behavior, `APPROVED` means no blocker was found in the existing code or tests—*not* that the code implements every product requirement you had in mind.
