---
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
name: sdd-egm-audit
disable-model-invocation: true
description: >-
  Audits source files, packages, directories, repositories, uncommitted diffs,
  unit tests, AI evaluations, and prompt, skill, agent, or multi-agent plugin
  definitions by dispatching the Test Rigor and Code Critic Goldfish swarms. Use
  whenever the user asks to audit (or run a code, test, guardrail, spec
  conformance, or prompt/plugin audit on) a file, folder, package, codebase, or
  diff instead of auditing files ad-hoc in the main thread. Don't use for
  reviewing architecture_brief.md ($sdd-egm-architect-review), reviewing
  design.md ($sdd-egm-review), or inside an active $sdd-egm-spec-apply run.
---

# $sdd-egm-audit: Standalone Code, Test, Prompt & Diff Audit Engine

**Codex invocation & subagent dispatch**: Invoke this skill via `$sdd-egm-audit` (or run `/skills` to pick it from the skills menu). Resolve `<plugin_root>` as the absolute directory 3 levels above this `SKILL.md` (`<plugin_root>/skills/sdd-egm-audit/SKILL.md`). Launch each subagent this skill names via `spawn_agent` as a general-purpose subagent with fresh-context isolation: inspect the active `spawn_agent` schema and pass `fork_context: false` when `fork_context` is present or `fork_turns: "none"` when `fork_turns` is present (never inherit parent conversation turns), and when `task_name` is present pass a unique lowercase `task_name` on every spawn (for example `<agent_name>_1`, `<agent_name>_2`—never reuse a `task_name` in the same session). Begin every subagent prompt with: `"Read and follow your role persona in <plugin_root>/agents/<agent_name>.md (for example <plugin_root>/agents/sdd_egm_synthesizer_test_audit.md; PluginRoot: <plugin_root>) before inspecting any target files."` Call `wait_agent` matching its active schema (`targets` in V1, or `{timeout_ms}` only in V2 where final replies arrive via `<inter_agent_message>`), read the subagent\'s final reply, and close it via `close_agent` when exposed.

**Usage:**

* Structured CLI: `$sdd-egm-audit [target_path] [--diff] [--scope {all,tests,code}] [--focus "<question>"]`
*   Conversational Intent: `$sdd-egm-audit "<natural_language_query>"` (e.g.
    `"audit code in src/auth"`, `"audit src/guard/hook.py"`,
    `"audit the plugin definitions in agents/"`, `"check diff tests"`,
    `"audit src/api and verify whether retry backoff matches the spec"`)

---

## Overview

The `$sdd-egm-audit` skill runs the Test Rigor and Code Critic Swarms as a
first-class, standalone inspection tool. It enables developers to audit
individual files, directories, packages, prompt/skill/plugin definitions, whole
codebases, or uncommitted changes (git, Mercurial, or Jujutsu) outside of full
Spec-Driven Development runs.

It performs dynamic natural language scope extraction, verifies filesystem jail
boundaries, discovers and partitions candidate files while pruning caches and
reports, runs the Test Rigor and Code Critic audits in sequence, saves the full
audit report to `.sdd_egm_audit/` in the repository, and presents a concise
executive briefing in chat. Maintain a clinical, matter-of-fact engineering tone
with no flattery or polite apologies.

---

## 1. Natural Language & Parameter Scope Extraction

The orchestrator dynamically parses CLI flags and natural language queries to resolve audit parameters:

1. **Parameter Resolution**:
   * `target_path`: Resolves to explicit directory or file path; defaults to workspace repository root (`.`) when omitted.
   * `mode`: Evaluates to `pending_changes` when `--diff` is passed or when phrases indicating uncommitted changes (such as `"diff"`, `"staged"`, `"uncommitted"`, `"working tree"`) are present; otherwise defaults to `whole_codebase`.
   * `critic_scope`: Evaluates across `{all, tests, code}` (defaulting to `all`).
     * Normalizes legacy or shorthand flags (`--tests` -> `tests`, `--code` -> `code`).
     * When intent requests both domains (e.g. `"tests and code"` or both flags present), safely resolves to `all` without boolean deadlock.
   * `audit_focus`: Optional string passed via `--focus "<question>"` or extracted from `<natural_language_query>` when the user states a specific engineering question, hypothesis, risk area, or contract claim to verify beyond target path, mode, and scope selection (e.g. `"verify whether retry backoff and timeout handling match the API spec"`). Omit when the query only specifies path, diff mode, or scope (e.g. `"audit code in src/auth"`, `"check diff tests"`).

2. **Workspace Boundary Check**:
   * Verify that the canonicalized `target_path` resides within the workspace root, resolving intermediate symlinks on both `target_path` and `workspace_root` to physical paths (`Path.resolve()`).
   * If `target_path` escapes the repository root, immediately halt execution with an `OUT_OF_BOUNDS_TARGET` exception prior to file scanning or critic dispatch.

3. **Output Location**:
   * The audit writes only its own reports, all inside `.sdd_egm_audit/` at the repository root, and edits no other file in the target repository. Each synthesizer saves its report at the `TargetArtifact` path it is given and returns that path as `ReportPath`; link it with an `/abs/path` Markdown link in the dashboard.

---

## 2. File Discovery & Dependency Pruning

Discovery is project-agnostic: it follows the target repository's own ignore rules and conventions, never SDD-EGM's layout.

### Mode A: Whole Codebase Mode

* **Listing**: Detect VCS by checking `.jj` before `.git` (so colocated Jujutsu repos use `jj`), then `.hg`: in Jujutsu, list `jj file list <target_path>`; in git, list `git ls-files --cached --others --exclude-standard -- <target_path>`; in Mercurial, list `hg files <target_path>` plus `hg status --unknown --no-status <target_path>`. Either way the project's ignore rules remove generated and build output; then drop paths missing on disk. Outside version control, walk `target_path`, skipping hidden directories and dependency, build, and cache directories (e.g. `node_modules/`, `.venv/`, `venv/`, `build/`, `dist/`, `target/`, `out/`, `coverage/`, `__pycache__/`).
* **Exclusions**:
    * Vendored third-party code, even when committed: `vendor/`, `third_party/`, `node_modules/`.
    * Lockfiles, minified or generated bundles, binaries, images, and other non-text assets.
    * SDD-EGM metadata: `.sdd_egm_audit/`, `.test_lock.json`, `.test_lock.json.backup/`, `.test_lock_quarantine/`, `*ledger.json`.
    *   Normative specification documentation: `docs/openspec/specs/**` and
        `**/docs/openspec/specs/**` (exclude from `TargetProductionFiles`, and
        pass any discovered or user-referenced `spec.md` / `design.md` files
        under `target_path` in `ContextDocuments`).
    * Review and audit report artifacts: `{*sdd_egm_*_report.md, *goldfish_review_report.md, *code_critic_report.md}`.
* **Inclusions**:
  * Source files in any programming or scripting language, plus build, infrastructure, and config files (e.g. `Dockerfile`, `Makefile`, `*.tf`, YAML, TOML, and JSON config).
  * Every markdown and plain-text file (`.md`, `.mdx`, `.txt`, `.prompt`) as a prompt candidate. The Code Critic audit decides by content which ones are prompts.
* **Size Guard**: If more than about 150 candidate files remain, show counts per top-level directory and ask the user to narrow `target_path` or confirm before dispatch.

### Mode B: Pending Changes Mode (`--diff`)

* Restricts discovery to uncommitted changes, checking `.jj` before `.git`:
  * Jujutsu: `jj diff --name-only`.
  * git: `git diff -z --diff-filter=d --name-only HEAD` (staged and unstaged) plus `git ls-files --others --exclude-standard` (untracked). In a repository with no commits yet, use `git ls-files --cached --others --exclude-standard`.
  * Mercurial: `hg status --modified --added --unknown --no-status`.
  * Anything else: halt with `UNSUPPORTED_VCS` and suggest whole-codebase mode on a narrower `target_path`.
* Verifies physical existence on disk (`path.exists()`), filtering out deleted files.
* Applies the Mode A exclusions and inclusions.
* Scopes results to `target_path` if specified.
* **Empty Changeset Handling**: If zero matching pending changes are found, halt execution and exit cleanly with status message `NO_CHANGES_DETECTED`.

---

## 3. Roster Partitioning & Sequential Audit Execution

Partition discovered files using the target project's own conventions:

* **Test Files (`TargetTestFiles`)**: Files under a test or eval directory (any path segment named `test`, `tests`, `__tests__`, `spec`, `e2e`, `eval`, or `evals`), files named like tests (`test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, `*_spec.*`, `*Test.*`, `*Tests.*`, `conftest.py`), and any other locations the project's test configuration declares (e.g. pytest `testpaths`, Jest `testMatch`). If `TargetTestFiles` is empty and a file in `TargetProductionFiles` embeds inline self-tests (`def test_*`, `def run_*self_test*`, `unittest.TestCase`), include that file in `TargetTestFiles` as well so the Test Rigor audit checks it.
* **Eval Files (`TargetEvalFiles`)**: The test files that run a real model or agent (an LLM SDK or API client, an LLM judge, an eval framework, or an agent harness) instead of a mock. Find candidates by searching the test files for model SDK imports and calls (e.g. `google.genai`, `openai`, `anthropic`, `langchain`, `@google/genai`), then read each match to rule out mocked clients.
* **Production Files (`TargetProductionFiles`)**: All remaining candidate files, including markdown and text prompt candidates.
* **File Status (`FileStatus`)**: In a git, Mercurial, or Jujutsu repository, record each target file as `new`, `modified`, or `unchanged` relative to the parent revision (from `git status --porcelain`, `hg status`, or `jj status`) and pass it to both audits, so reviewers never need to read `.git/`, `.hg/`, or `.jj/`.

Run the Test Rigor audit and Code Critic audit in sequence:

### Phase 1: Test Audit Swarm Synthesizer

* Executed when `critic_scope` in `{all, tests}` and either `TargetTestFiles` is non-empty or `TargetProductionFiles` contains executable code (activating the Zero-Test Guardrail in `sdd_egm_synthesizer_test_audit` when executable production code has zero tests).
* Dispatches `sdd_egm_synthesizer_test_audit` via fresh-context `spawn_agent` (prepending `<plugin_root>/agents/sdd_egm_synthesizer_test_audit.md`) with payload:
  
  ```json
  {
    "PluginRoot": "<plugin_root>",
    "TargetProductionFiles": ["<discovered_source_file_path>", "..."],
    "TargetTestFiles": ["<discovered_test_file_path>", "..."],
    "TargetEvalFiles": ["<detected_eval_file_path>", "..."],
    "FileStatus": {"<target_file_path>": "new | modified | unchanged"},
    "AuditFocus": "<optional_audit_focus_question_or_hypothesis>",
    "TargetArtifact": ".sdd_egm_audit/sdd_egm_test_audit_report.md"
  }
  ```
* Coordinates the 4 test auditors (Test Rigor, Test Fidelity, Test Maintainability, Eval Rigor) to evaluate assertion soundness, mutation insensitivity, SUT grounding, test-double fidelity, isolation, and structural test maintainability.
* Saves the report at `TargetArtifact` and returns the path as `ReportPath`.
* Awaits the Test Audit completion envelope before starting Phase 2.

### Phase 2: Code Critic Swarm Synthesizer

* **Diff Capture** (pending-changes mode only): collect the diff of pending test files that already exist at the base revision (`git diff HEAD -- <test_files>`, `hg diff <test_files>`, or `jj diff <test_files>`) as `TestDiff` (`ModifiedTestFiles`), and collect the diff of modified production files (`git diff HEAD -- <prod_files>`, `hg diff <prod_files>`, or `jj diff <prod_files>`) as `ProductionDiff` (if very long, keep the modified function/hunk context). Omit these in whole-codebase mode.
* Executed when `critic_scope` in `{all, code}` and either `TargetProductionFiles` or `ModifiedTestFiles` is non-empty.
* Dispatches `sdd_egm_synthesizer_code_critic` via fresh-context `spawn_agent` (prepending `<plugin_root>/agents/sdd_egm_synthesizer_code_critic.md`) with payload:

    ```json
    {
      "PluginRoot": "<plugin_root>",
      "TargetProductionFiles": ["<discovered_source_file_path>", "..."],
      "TargetTestFiles": ["<discovered_test_file_path>", "..."],
      "ModifiedTestFiles": ["<pending_test_file_path>", "..."],
      "ProductionDiff": "<diff text>",
      "TestDiff": "<diff text>",
      "FileStatus": {"<target_file_path>": "new | modified | unchanged"},
      "TargetArtifact": ".sdd_egm_audit/sdd_egm_code_critic_report.md",
      "ContextDocuments": ["<optional_spec_or_design_context_path>"],
      "AuditFocus": "<optional_audit_focus_question_or_hypothesis>"
    }
    ```
* Coordinates the 7 code critics (Authenticity, Security, Agentic Security, Runtime Resilience, General Defects, Contract & Readability, Prompt Governance) in waves of at most $$W = 4$$ ($$0 \le C_{active} \le 4$$).
* Saves the report at `TargetArtifact` and returns the path as `ReportPath`.

---

## 4. Unified Technical Audit Report & Executive Triage

Upon completion of the audits, spot-check Blocker and Major findings directly in
the target source files, merge duplicate findings across the Test Rigor Audit
and Code Critic Swarm (listing both source IDs in `* **Source & Status**:`), and
save the complete report below to `sdd_egm_audit_report.md` in the
`.sdd_egm_audit/` folder at the repository root. Once `sdd_egm_audit_report.md` is saved,
do **NOT** paste or re-generate the full `## 3`–`## 5` finding
sections again in chat: reply with a concise executive briefing containing the
Overall Verdict, `/abs/path` Markdown links to `sdd_egm_audit_report.md` and the
sub-reports table, the `## 2. Summary Index` table, and any Open Questions.
Render the full report inline in chat **only** when the report file cannot be
written:

````markdown
# Technical Audit Report: `<target>`

* **Date**: `<YYYY-MM-DD>` | **Target**: `<target_path>` (`<repository_or_branch>`) | **Mode**: `<Whole Codebase | Pending Changes>` (`scope: <all | tests | code>`)
* **Overall Verdict**: **[🟢 APPROVED | 🔴 CHANGES REQUESTED]** (<code_total> **Code Audit** Findings: <B> Blockers, <M> Majors, <N> Nits | <test_total> **Test & Eval Audit** Findings: <TB> Blockers, <TM> Majors, <TN> Nits)

## 1. Scope & Executive Summary
* **Files Audited**: Audited production and test/eval files, noting if the Test Rigor Audit applied its Zero-Test Guardrail.
* **Key Findings & Contract Gaps**: Contrast documented/interface promises against actual behavior (`CODE-001`, `TEST-001`), plus verified strengths in the code and tests.
* **Audit Focus Resolution** *(include when `AuditFocus` was provided)*: Direct answer to the `AuditFocus` question with code evidence.
* **Open Questions & Unverified Assumptions**: Any unverified product intent (when no spec exists), external schema contracts, or runtime/IAM perimeters affecting finding validity or fixes (`CODE-XXX`, `TEST-XXX`).

| Audit | Verdict | Blocker | Major | Nit | Sub-Report |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Test Rigor Audit | [APPROVED \| CHANGES REQUESTED \| SKIPPED] | <TB> | <TM> | <TN> | [sdd_egm_test_audit_report.md](/<abs_path_to_repo>/<TestReportPath>) |
| Code Critic Swarm | [APPROVED \| CHANGES REQUESTED \| SKIPPED] | <B> | <M> | <N> | [sdd_egm_code_critic_report.md](/<abs_path_to_repo>/<CodeReportPath>) |

## 2. Summary Index

| ID | Audit Source | Severity | Category / Lenses | Location | One-Line Summary |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `CODE-001` | Code Audit | 🔴 Blocker | `<Lenses>` | `<file_path>:<line>` | `<plain-English summary, <= 12 words, zero <br> tags>` |
| `TEST-001` | Test Audit | 🔴 Blocker | `<Lenses>` | `<file_path>:<line>` | `<plain-English summary, <= 12 words, zero <br> tags>` |

## 3. Code Audit Findings (`CODE-001`–`CODE-XXX`, ordered 🔴 Blocker → 🟡 Major)

### [🔴 Blocker | 🟡 Major] CODE-001: <Plain-English Title>
* **Location**: `<file_path>:<line_range>` (`<symbol_names>`)
* **Source & Status**: `<Critic Lenses>` — `Confirmed in code (<file>:<lines>)` | `Reported by auditor`
* **Verbatim Evidence**:
  ```<lang>
  <exact 1-5 line snippet from target file>
  ```
* **What's Wrong**: <Plain-English explanation with concrete reproduction/bypass inputs; use numbered sub-bullets (`1.`, `2.`) instead of `<br><br>` when grouping multiple locations.>
* **How to Fix**: <Concrete fix; note any unverified intent/contract assumption inline and in Open Questions.>
* **Tests to Add**: <Specific regression, boundary, or evaluation test cases.>

## 4. Test & Evaluation Audit Findings (`TEST-001`–`TEST-XXX`, ordered 🔴 Blocker → 🟡 Major)

### [🔴 Blocker | 🟡 Major] TEST-001: <Plain-English Title>
* **Location**: `<file_path>:<line_range>` (`<symbol_names>`)
* **Source & Status**: `<Test Auditor Lenses>` — `Confirmed in code (<file>:<lines>)` | `Reported by auditor`
* **Verbatim Evidence**:
  ```<lang>
  <exact 1-5 line snippet when quoting a defective test>
  ```
* **What's Wrong** *(or **Coverage Gap**)*: <Plain-English explanation citing untested branches or vacuous assertions.>
* **How to Fix** *(or **Recommended Tests / Evals**)*: <Concrete test cases including boundary values.>

## 5. Minor / Nit Findings & Remediation Order

| ID | Location | What's Wrong | How to Fix |
| :--- | :--- | :--- | :--- |
| `CODE-YYY` / `TEST-YYY` | `<file_path>:<line>` | <Concise issue> | <One-line fix> |

* **Priority Order**: **P0** Blockers (`CODE-...`) → **P1** Majors & test gaps (`CODE-...`, `TEST-...`) → **P2** Nits.
````
