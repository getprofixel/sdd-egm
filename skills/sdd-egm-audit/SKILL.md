---
name: sdd-egm-audit
description: Standalone whole-codebase and pending changes pre-commit audit engine. Dispatches the Test Rigor and Code Critic Swarms against arbitrary repositories and diffs with unified executive triage reporting.
---

# /sdd-egm-audit: Standalone Pre-Commit Codebase & Diff Audit Engine

**Usage:**
* Structured CLI: `/sdd-egm-audit [target_path] [--diff] [--scope {all,tests,code}] [--focus "<question>"]`
* Conversational Intent: `/sdd-egm-audit "<natural_language_query>"` (e.g. `"audit code in src/auth"`, `"check diff tests"`, `"audit src/api and verify whether retry backoff matches the spec"`)

---

## Overview

The `/sdd-egm-audit` skill runs the Test Rigor and Code Critic Swarms as a first-class, standalone inspection tool. It enables developers to audit codebases or uncommitted changes (git, Mercurial, or Jujutsu) outside of full Spec-Driven Development runs.

It performs dynamic natural language scope extraction, verifies filesystem jail boundaries, discovers and partitions candidate files while pruning caches and reports, runs the Test Rigor and Code Critic audits in sequence, saves audit reports to the conversation's artifact folder, and renders a unified executive triage dashboard in chat.

---

## Anti-Sycophancy & Critical Thinking Protocol

* **Default to Stress-Testing**: Never agree by default. Your primary directive is to stress-test ideas, strategies, and opinions. Find the weakest points, edge cases, and blind spots before affirming anything.
* **No Glazing**: Eliminate sycophancy. Do not call ideas "great," "brilliant," or "smart." Compliments without substance are noise.
* **Critique First**: Even when an idea is strong, lead with what is wrong, missing, or risky before highlighting its merits.
* **Reject Echo-Chamber Framing**: Never parrot framing back to the user. If a conclusion is asserted, do not validate it reflexively.
* **Generate Counter-Arguments**: For every strategy proposed, actively outline: What is the user not seeing? What is the strongest counter-argument? Is the opposing view justified?
* **Earn Your Agreement**: Only agree when the idea has survived rigorous, objective scrutiny.
* **Banned Adjectives (No Flattery)**: You are strictly prohibited from using validating adjectives like "brilliant," "great," "smart," "correct," "perfect," "excellent," or "spot-on" when referring to the user's inputs, corrections, or decisions.
* **Banned Apologies**: You MUST NOT output polite apologies (e.g., "I apologize," "I am sorry," "Forgive me") when challenged or corrected. Instead, outline the corrected technical logic or trade-offs directly.
* **Clinical & Sober Engineering Tone**: Keep all technical critique matter-of-fact, dispassionate, and analytical. Frame observations around concrete constraints, trade-offs, and boundary conditions.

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
   * The audit never writes into the target repository. Each synthesizer saves its report in its own artifact folder (subagents can only write there) and returns the full path as `ReportPath`; link that path in the dashboard.

---

## 2. File Discovery & Dependency Pruning

Discovery is project-agnostic: it follows the target repository's own ignore rules and conventions, never SDD-EGM's layout.

### Mode A: Whole Codebase Mode
* **Listing**: In a git repository, list `git ls-files --cached --others --exclude-standard -- <target_path>`; in a Mercurial repository, list `hg files <target_path>` plus `hg status --unknown --no-status <target_path>`; in a Jujutsu repository, list `jj file list <target_path>`. Either way the project's ignore rules remove generated and build output; then drop paths missing on disk. Outside version control, walk `target_path`, skipping hidden directories and dependency, build, and cache directories (e.g. `node_modules/`, `.venv/`, `venv/`, `build/`, `dist/`, `target/`, `out/`, `coverage/`, `__pycache__/`).
* **Exclusions**:
  * Vendored third-party code, even when committed: `vendor/`, `third_party/`, `node_modules/`.
  * Lockfiles, minified or generated bundles, binaries, images, and other non-text assets.
  * SDD-EGM metadata: `.test_lock.json`, `.test_lock.json.backup/`, `.test_lock_quarantine/`, `*ledger.json`.
  * Normative specification documentation: `docs/openspec/specs/**` and `**/docs/openspec/specs/**`.
  * Review and audit report artifacts: `{.sdd_egm_*_report.md, *goldfish_review_report.md, *code_critic_report.md}`.
* **Inclusions**:
  * Source files in any programming or scripting language, plus build, infrastructure, and config files (e.g. `Dockerfile`, `Makefile`, `*.tf`, YAML, TOML, and JSON config).
  * Every markdown and plain-text file (`.md`, `.mdx`, `.txt`, `.prompt`) as a prompt candidate. The Code Critic audit decides by content which ones are prompts.
* **Size Guard**: If more than about 150 candidate files remain, show counts per top-level directory and ask the user to narrow `target_path` or confirm before dispatch.

### Mode B: Pending Changes Mode (`--diff`)
* Restricts discovery to uncommitted changes, listed with the repository's version control system:
  * git: `git diff -z --diff-filter=d --name-only HEAD` (staged and unstaged) plus `git ls-files --others --exclude-standard` (untracked). In a repository with no commits yet, use `git ls-files --cached --others --exclude-standard`.
  * Mercurial: `hg status --modified --added --unknown --no-status`.
  * Jujutsu: `jj diff --name-only`.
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
* Dispatches `sdd_egm_synthesizer_test_audit` via `invoke_subagent` with payload:
  ```json
  {
    "TargetProductionFiles": ["<discovered_source_file_path>", "..."],
    "TargetTestFiles": ["<discovered_test_file_path>", "..."],
    "TargetEvalFiles": ["<detected_eval_file_path>", "..."],
    "FileStatus": {"<target_file_path>": "new | modified | unchanged"},
    "AuditFocus": "<optional_audit_focus_question_or_hypothesis>",
    "TargetArtifact": "sdd_egm_test_audit_report.md"
  }
  ```
* Evaluates assertion soundness, circular mocks, mutation insensitivity, and provenance.
* Saves the report in its own artifact folder and returns the path as `ReportPath`.
* Awaits the Test Audit completion envelope before starting Phase 2.

### Phase 2: Code Critic Swarm Synthesizer
* **Diff Capture** (pending-changes mode only): collect the diff of pending test files that already exist at the base revision (`git diff HEAD -- <test_files>`, `hg diff <test_files>`, or `jj diff <test_files>`) as `TestDiff` (`ModifiedTestFiles`), and collect the diff of modified production files (`git diff HEAD -- <prod_files>`, `hg diff <prod_files>`, or `jj diff <prod_files>`) as `ProductionDiff` (if very long, keep the modified function/hunk context). Omit these in whole-codebase mode.
* Executed when `critic_scope` in `{all, code}` and either `TargetProductionFiles` or `ModifiedTestFiles` is non-empty.
* Dispatches `sdd_egm_synthesizer_code_critic` via `invoke_subagent` with payload:
  ```json
  {
    "TargetProductionFiles": ["<discovered_source_file_path>", "..."],
    "TargetTestFiles": ["<discovered_test_file_path>", "..."],
    "ModifiedTestFiles": ["<pending_test_file_path>", "..."],
    "ProductionDiff": "<diff text>",
    "TestDiff": "<diff text>",
    "FileStatus": {"<target_file_path>": "new | modified | unchanged"},
    "TargetArtifact": "sdd_egm_code_critic_report.md",
    "ContextDocuments": [],
    "AuditFocus": "<optional_audit_focus_question_or_hypothesis>"
  }
  ```
* Coordinates the 6 specialized code critics (Authenticity, Security, Agentic Security, Contract & Readability, Runtime Resilience, Prompt Governance) bounded by sliding window capacity $$W = 3$$ ($$0 \le C_{active} \le 3$$).
* Saves the report in its own artifact folder and returns the path as `ReportPath`.

---

## 4. Unified Technical Audit Report & Executive Triage

Upon completion of the audits, spot-check Blocker and Major findings directly in the target source files, merge duplicate findings across the Test Rigor Audit and Code Critic Swarm, compile a unified technical audit report (`sdd_egm_audit_report.md` in the conversation's artifact folder), and render the report in chat using the following structure:

````markdown
# Technical Audit Report: `<target>`

* **Date**: `<YYYY-MM-DD>`
* **Repository / Branch**: `<repository_url_or_name>` (`<branch_or_revision>`)
* **Target Path**: `<target_path>`
* **Method**: SDD-EGM standalone audit (`/sdd-egm-audit`), `<Whole Codebase | Pending Changes>` mode (`scope: <all | tests | code>`)
* **Overall Verdict**: **[🟢 APPROVED | 🔴 CHANGES REQUESTED]** (<code_total> **Code Audit** Findings: <B> Blockers, <M> Majors, <N> Nits | <test_total> **Test & Eval Audit** Findings: <TB> Blockers, <TM> Majors, <TN> Nits)

---

## 1. Scope & System Context

* **Files Audited**: List the audited production and test/evaluation files (with line counts; define short 2–3 letter aliases such as **HV**, **EG** when long paths are referenced repeatedly) and note whether separate unit/eval test files exist or if the Test Rigor Audit applied its Zero-Test Guardrail.
* **How the System Is Supposed to Work**: Briefly explain the target components, entrypoints, execution/trust boundaries, and documented promises in plain English so readers have context before reviewing defects.

---

## 2. Executive Summary

1. **<Promise or Architectural Theme> (`Code Audit` | `Test Audit`)**: Contrast what the documentation or interface promises against what the code actually delivers, citing specific files, symbols, and finding IDs (`CODE-001`, `TEST-001`).
2. **Audit Focus Resolution** *(include when `AuditFocus` was provided)*: Directly answer the user's `AuditFocus` question or hypothesis with code evidence, citing the resulting finding IDs (`CODE-XXX`, `TEST-XXX`) or confirming that the inspected mechanism holds.
3. **What the Code / Self-Tests Do Right**: Explicitly note verified strengths (e.g., real SUT calls without mocks, sound checks, or clean boundaries) so valid engineering is distinguished from defects.

### Counts by Audit

| Audit | Verdict | Blocker | Major | Nit | Sub-Report |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Test Rigor Audit | [APPROVED \| CHANGES REQUESTED \| SKIPPED] | <TB> | <TM> | <TN> | [sdd_egm_test_audit_report.md](file://<TestReportPath>) |
| Code Critic Swarm | [APPROVED \| CHANGES REQUESTED \| SKIPPED] | <B> | <M> | <N> | [sdd_egm_code_critic_report.md](file://<CodeReportPath>) |

* **Verification Provenance**: Label each finding with how far it was checked:
  * **Confirmed in code**: The orchestrator re-read the cited lines directly and verified the behavior.
  * **Reported by auditor**: Supported by the auditor's verbatim evidence, not re-read by the orchestrator.
* **Open Questions & Unverified Assumptions**: List any unverified product intent (when no spec exists), external data/schema contracts, or runtime/IAM perimeters that affect finding validity or remediation, citing affected finding IDs (`CODE-XXX`, `TEST-XXX`).

---

## 3. Summary Index

| ID | Audit Source | Severity | Category / Lenses | Location | One-Line Summary |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `CODE-001` | Code Audit | 🔴 Blocker | `<Category / Lenses>` | `<file_path>:<line>` | `<concise plain-English summary, <= 12 words>` |
| `TEST-001` | Test Audit | 🔴 Blocker | `<Category / Lenses>` | `<file_path>:<line>` | `<concise plain-English summary, <= 12 words>` |

---

## 4. Code Audit — Critical / Blocker Findings (`CODE-001`–`CODE-XXX`)

### [🔴 Blocker] CODE-001: <Plain-English Title>
* **Location**: `<file_path>:<line_range>` (`<symbol_names>`)
* **Source & Status**: `<Critic IDs & Lenses>` — `Confirmed in code (<file>:<lines>)` | `Reported by auditor`
* **Verbatim Evidence**:
  ```<lang>
  <exact 1-5 line snippet from the target file>
  ```
* **What's Wrong**:
  1. <Point 1: what the code does at `<file>:<line>` (`<symbol>`), concrete reproduction or bypass inputs, and why it matters.>
  2. <Point 2 when multiple related defects, callers, or locations are grouped under this finding.>
  *(When a finding spans multiple bypass vectors, input permutations, or threshold boundaries, include a compact 2-column table `| Technique / Input | Example / Outcome |` or step-by-step trace.)*
* **How to Fix**:
  1. <Concrete, actionable code, regex, or architectural fix corresponding to Point 1. When a fix depends on an unverified intent or external contract assumption, state that condition inline (omit on unconditional defects) and list it under Open Questions & Unverified Assumptions.>
  2. <Concrete fix corresponding to Point 2.>
* **Tests to Add**: <Specific unit, canary, boundary, or evaluation test cases to add for this finding.>

---

## 5. Code Audit — Major Findings (`CODE-XXX`–`CODE-YYY`)

*(Same `### [🟡 Major] CODE-XXX: <Plain-English Title>` per-finding block structure with `* **Location**:`, `* **Source & Status**:`, `* **Verbatim Evidence**:` fenced code block, `* **What's Wrong**:`, `* **How to Fix**:`, and `* **Tests to Add**:`.)*

---

## 6. Test & Evaluation Audit Findings (`TEST-001`–`TEST-XXX`)

### [🔴 Blocker | 🟡 Major] TEST-001: <Plain-English Title>
* **Location**: `<file_path>:<line_range>` (`<symbol_names>`)
* **Source & Status**: `<Test Auditor IDs & Lenses>` — `Confirmed in code (<file>:<lines>)` | `Reported by auditor`
* **Verbatim Evidence**:
  ```<lang>
  <exact 1-5 line snippet from the target test/eval file, when quoting a defective test>
  ```
* **What's Wrong** *(or **Coverage Gap** when reporting missing tests or unmodified scaffold placeholders)*:
  1. <Plain-English explanation citing exact files, lines, and untested branches or defective assertions.>
* **How to Fix** *(or **Recommended Tests** / **Recommended Evals**)*:
  1. <Concrete unit test or evaluation cases to add or repair, including boundary values on both sides of thresholds.>

---

## 7. Minor / Nit Findings

| ID | Location | What's Wrong | How to Fix |
| :--- | :--- | :--- | :--- |
| `CODE-YYY` | `<file_path>:<line>` | <Concise explanation of the minor issue.> | <Concrete one-line remediation.> |
| `TEST-YYY` | `<file_path>:<line>` | <Concise explanation of the minor test issue.> | <Concrete one-line remediation.> |

---

## 8. Prioritized Remediation Roadmap

1. **P0 — <Critical Remediation Theme> (`CODE-001`, `CODE-002`, ...)**:
   * <Concrete action item 1.>
   * <Concrete action item 2.>
2. **P1 — <Major Cleanup & Test Coverage> (`CODE-XXX`, `TEST-001`, ...)**:
   * <Concrete action item.>
3. **P2 — Nits (`CODE-YYY`, `TEST-YYY`)**: Everything in the Minor / Nit Findings table.
4. **Re-Audit Checklist**: Run both audits again and verify tests cover each concrete regression case identified above.
````

Formatting rules:
* Keep the `## 3. Summary Index` table strictly to 1 short line per cell ($\le 12$ words in `One-Line Summary`, zero `<br>` tags).
* Where both the Test Rigor Audit and Code Critic Swarm report the same underlying defect, merge them into a single finding in the unified report and list both source IDs in `* **Source & Status**:`.
* In every Blocker and Major finding block, include `* **Location**:` (with file path, line range, and symbol names in parentheses), `* **Source & Status**:`, `* **Verbatim Evidence**:` as an indented fenced code block with a language tag (```` ```<lang> ````), `* **What's Wrong**:`, `* **How to Fix**:`, and (when applicable) `* **Tests to Add**:`.
* When a finding groups multiple related defects, callers, or file locations, format `* **What's Wrong**:` and `* **How to Fix**:` as numbered sub-bullets (`1.`, `2.`, ...) citing exact line numbers and symbols rather than joining paragraphs with `<br><br>`. When a finding has a single point, a single inline paragraph on the bullet is also permitted.
