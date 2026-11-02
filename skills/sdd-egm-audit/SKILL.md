---
name: sdd-egm-audit
description: Standalone whole-codebase and pending changes pre-commit audit engine. Dispatches Gate 1 Test Rigor and Gate 2 Code Critic Swarms against arbitrary repositories and diffs with unified executive triage reporting.
---

# /sdd-egm-audit: Standalone Pre-Commit Codebase & Diff Audit Engine

**Usage:**
* Structured CLI: `/sdd-egm-audit [target_path] [--diff] [--scope {all,tests,code}]`
* Conversational Intent: `/sdd-egm-audit "<natural_language_query>"` (e.g. `"audit code in src/auth"`, `"check diff tests"`, `"audit whole codebase"`)

---

## Overview

The `/sdd-egm-audit` skill operationalizes the Gate 1 Test Rigor and Gate 2 Code Critic Swarms as a first-class, standalone inspection tool. It enables developers to audit codebases or uncommitted changes (git or Mercurial) outside of full Spec-Driven Development runs.

It performs dynamic natural language scope extraction, verifies filesystem jail boundaries, discovers and partitions candidate files while pruning caches and reports, executes Gate 1 and Gate 2 critics sequentially under bounded concurrency, saves audit reports to the conversation's artifact folder, and renders a unified executive triage dashboard in chat.

---

## 1. Natural Language & Parameter Scope Extraction

The orchestrator dynamically parses CLI flags and natural language queries to resolve audit parameters:

1. **Parameter Resolution**:
   * `target_path`: Resolves to explicit directory or file path; defaults to workspace repository root (`.`) when omitted.
   * `mode`: Evaluates to `pending_changes` when `--diff` is passed or when phrases indicating uncommitted changes (such as `"diff"`, `"staged"`, `"uncommitted"`, `"working tree"`) are present; otherwise defaults to `whole_codebase`.
   * `critic_scope`: Evaluates across `{all, tests, code}` (defaulting to `all`).
     * Normalizes legacy or shorthand flags (`--tests` -> `tests`, `--code` -> `code`).
     * When intent requests both domains (e.g. `"tests and code"` or both flags present), safely resolves to `all` without boolean deadlock.

2. **Workspace Jail Perimeter Verification**:
   * Verify that the canonicalized `target_path` resides strictly within the workspace root, resolving intermediate symlinks on both `target_path` and `workspace_root` to physical paths (`Path.resolve()`).
   * If `target_path` escapes the repository perimeter, immediately halt execution with an `OUT_OF_BOUNDS_TARGET` exception prior to file scanning or critic dispatch.

3. **Output Location**:
   * The audit never writes into the target repository. Each synthesizer saves its report in its own artifact folder (subagents can only write there) and returns the full path as `ReportPath`; link that path in the dashboard.

---

## 2. File Discovery & Dependency Pruning

Discovery is project-agnostic: it follows the target repository's own ignore rules and conventions, never SDD-EGM's layout.

### Mode A: Whole Codebase Mode
* **Listing**: In a git repository, list `git ls-files --cached --others --exclude-standard -- <target_path>`; in a Mercurial repository, list `hg files <target_path>` plus `hg status --unknown --no-status <target_path>`. Either way the project's ignore rules remove generated and build output; then drop paths missing on disk. Outside version control, walk `target_path`, skipping hidden directories and dependency, build, and cache directories (e.g. `node_modules/`, `.venv/`, `venv/`, `build/`, `dist/`, `target/`, `out/`, `coverage/`, `__pycache__/`).
* **Exclusions**:
  * Vendored third-party code, even when committed: `vendor/`, `third_party/`, `node_modules/`.
  * Lockfiles, minified or generated bundles, binaries, images, and other non-text assets.
  * SDD-EGM metadata: `.test_lock.json`, `.test_lock.json.backup/`, `.test_lock_quarantine/`, `*ledger.json`.
  * Normative specification documentation: `docs/openspec/specs/**` and `**/docs/openspec/specs/**`.
  * Review and audit report artifacts: `{.sdd_egm_*_report.md, *goldfish_review_report.md, *code_critic_report.md}`.
* **Inclusions**:
  * Source files in any programming or scripting language, plus build, infrastructure, and config files (e.g. `Dockerfile`, `Makefile`, `*.tf`, YAML, TOML, and JSON config).
  * Every markdown and plain-text file (`.md`, `.mdx`, `.txt`, `.prompt`) as a prompt candidate. Gate 2 decides by content which ones are prompts.
* **Size Guard**: If more than about 150 candidate files remain, show counts per top-level directory and ask the user to narrow `target_path` or confirm before dispatch.

### Mode B: Pending Changes Mode (`--diff`)
* Restricts discovery to uncommitted changes, listed with the repository's version control system:
  * git: `git diff -z --diff-filter=d --name-only HEAD` (staged and unstaged) plus `git ls-files --others --exclude-standard` (untracked). In a repository with no commits yet, use `git ls-files --cached --others --exclude-standard`.
  * Mercurial: `hg status --modified --added --unknown --no-status`.
  * Anything else: halt with `UNSUPPORTED_VCS` and suggest whole-codebase mode on a narrower `target_path`.
* Verifies physical existence on disk (`path.exists()`), filtering out deleted files.
* Applies the Mode A exclusions and inclusions.
* Scopes results strictly to `target_path` if specified.
* **Empty Changeset Handling**: If zero matching pending changes are found, halt execution and exit cleanly with status message `NO_CHANGES_DETECTED`.

---

## 3. Roster Partitioning & Sequential Gate Execution

Partition discovered files using the target project's own conventions:
* **Test Files (`TargetTestFiles`)**: Files under a test or eval directory (any path segment named `test`, `tests`, `__tests__`, `spec`, `e2e`, `eval`, or `evals`), files named like tests (`test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, `*_spec.*`, `*Test.*`, `*Tests.*`, `conftest.py`), and any other locations the project's test configuration declares (e.g. pytest `testpaths`, Jest `testMatch`). If `TargetTestFiles` is empty and a file in `TargetProductionFiles` embeds inline self-tests (`def test_*`, `def run_*self_test*`, `unittest.TestCase`), include that file in `TargetTestFiles` as well so Gate 1 audits its test rigor.
* **Eval Files (`TargetEvalFiles`)**: The test files that run a real model or agent (an LLM SDK or API client, an LLM judge, an eval framework, or an agent harness) instead of a mock. Find candidates by searching the test files for model SDK imports and calls (e.g. `google.genai`, `openai`, `anthropic`, `langchain`, `@google/genai`), then read each match to rule out mocked clients.
* **Production Files (`TargetProductionFiles`)**: All remaining candidate files, including markdown and text prompt candidates.
* **File Status (`FileStatus`)**: In a git or Mercurial repository, record each target file as `new`, `modified`, or `unchanged` relative to the last commit (from `git status --porcelain` or `hg status`) and pass it to both gates, so reviewers never need to read `.git/`.

Execution proceeds strictly sequentially across Gate 1 and Gate 2 without inter-gate concurrency:

### Gate 1: Test Audit Swarm Synthesizer
* Executed when `critic_scope` in `{all, tests}` and either `TargetTestFiles` is non-empty or `TargetProductionFiles` contains executable code (activating the Zero-Test Guardrail in `sdd_egm_synthesizer_test_audit` when executable production code has zero tests).
* Dispatches `sdd_egm_synthesizer_test_audit` via `invoke_subagent` (`Role: "Test Audit Swarm Synthesizer"`) with payload:
  ```json
  {
    "TargetProductionFiles": ["<discovered_source_file_path>", "..."],
    "TargetTestFiles": ["<discovered_test_file_path>", "..."],
    "TargetEvalFiles": ["<detected_eval_file_path>", "..."],
    "FileStatus": {"<target_file_path>": "new | modified | unchanged"},
    "TargetArtifact": "sdd_egm_test_audit_report.md"
  }
  ```
* Evaluates assertion soundness, circular mocks, mutation insensitivity, and provenance.
* Saves the report in its own artifact folder and returns the path as `ReportPath`.
* Awaits Gate 1 completion envelope before initiating Gate 2.

### Gate 2: Code Critic Swarm Synthesizer
* **Diff Capture** (pending-changes mode only): collect the diff of pending test files that already exist at the base revision (`git diff HEAD -- <test_files>` or `hg diff <test_files>`) as `TestDiff` (`ModifiedTestFiles`), and collect the diff of modified production files (`git diff HEAD -- <prod_files>` or `hg diff <prod_files>`) as `ProductionDiff` (if very long, keep the modified function/hunk context). Omit these in whole-codebase mode.
* Executed when `critic_scope` in `{all, code}` and either `TargetProductionFiles` or `ModifiedTestFiles` is non-empty.
* Dispatches `sdd_egm_synthesizer_code_critic` via `invoke_subagent` (`Role: "Code Critic Swarm Synthesizer"`) with payload:
  ```json
  {
    "TargetProductionFiles": ["<discovered_source_file_path>", "..."],
    "TargetTestFiles": ["<discovered_test_file_path>", "..."],
    "ModifiedTestFiles": ["<pending_test_file_path>", "..."],
    "ProductionDiff": "<diff text>",
    "TestDiff": "<diff text>",
    "FileStatus": {"<target_file_path>": "new | modified | unchanged"},
    "TargetArtifact": "sdd_egm_code_critic_report.md",
    "ContextDocuments": []
  }
  ```
* Coordinates the 6 specialized code critics (Authenticity, Security, Agentic Security, Contract & Readability, Runtime Resilience, Prompt Governance) bounded by sliding window capacity $$W = 3$$ ($$0 \le C_{active} \le 3$$).
* Saves the report in its own artifact folder and returns the path as `ReportPath`.

---

## 4. Unified Executive Triage Dashboard

Upon completion of Gate 1 and/or Gate 2, compile findings and emit a unified executive dashboard in chat:

```markdown
# Standalone Audit Executive Dashboard

**Mode**: [Whole Codebase | Pending Changes]
**Target**: `<target_path>`
**Scope**: [all | tests | code]
**Overall Verdict**: [🟢 APPROVED | 🔴 CHANGES_REQUESTED]

## Gate Breakdown
* **Gate 1 (Test Rigor Audit)**: [APPROVED | CHANGES_REQUESTED | SKIPPED (<reason, e.g. no test files found>)]
  * Blocker: <count> | Major: <count> | Nit: <count>
  * Report: [sdd_egm_test_audit_report.md](file://<ReportPath>)
* **Gate 2 (Code Critic Swarm)**: [APPROVED | CHANGES_REQUESTED | SKIPPED (<reason>)]
  * Blocker: <count> | Major: <count> | Nit: <count>
  * Report: [sdd_egm_code_critic_report.md](file://<ReportPath>)

## Summary of Active Blockers & Major Findings

| ID | Gate & Severity | Location / Symbol | One-Line Summary |
| :--- | :--- | :--- | :--- |
| `<ID>` | `<Gate> — [🔴 Blocker \| 🟡 Major]` | `<file_path>:<line>` | `<concise plain-English summary, <= 12 words>` |

### [🔴 Blocker | 🟡 Major] <ID>: <Plain-English Title>
* **Location**: `<file_path>:<line>` (`<symbol>`)
* **What's Wrong**: <Plain-English explanation of the issue and why it matters.>
* **How to Fix**: <Concrete safeguard or fix.>
```
Keep the index table strictly to 1 short line per cell (never cram multi-sentence explanations or `<br><br>` breaks into table columns) and present the plain-English breakdown for each Blocker and Major finding in its own `###` section below the table.
