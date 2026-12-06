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
name: sdd-egm-spec-apply
disable-model-invocation: true
description: Automated test-driven code implementation engine. Converts approved design contracts (design.md) into native unit tests, writes the production code to make them pass, runs tests using local project build tools, and verifies test assertions and coverage.
---

# $sdd-egm-spec-apply: Hermetic Red-Green TDD Engine & SHA-256 Test Lock

**Codex invocation & subagent dispatch**: Invoke this skill via `$sdd-egm-spec-apply` (or run `/skills` to pick it from the skills menu). Resolve `<plugin_root>` as the absolute directory 3 levels above this `SKILL.md` (`<plugin_root>/skills/sdd-egm-spec-apply/SKILL.md`). Launch each subagent this skill names via `spawn_agent` as a general-purpose subagent with fresh-context isolation: inspect the active `spawn_agent` schema and pass `fork_context: false` when `fork_context` is present or `fork_turns: "none"` when `fork_turns` is present (never inherit parent conversation turns), and when `task_name` is present pass a unique lowercase `task_name` on every spawn (for example `<agent_name>_1`, `<agent_name>_2`—never reuse a `task_name` in the same session). Begin every subagent prompt with: `"Read and follow your role persona in <plugin_root>/agents/<agent_name>.md (for example <plugin_root>/agents/sdd_egm_red_implementer.md; PluginRoot: <plugin_root>) before inspecting any target files."` Call `wait_agent` matching its active schema (`targets` in V1, or `{timeout_ms}` only in V2 where final replies arrive via `<inter_agent_message>`), read the subagent\'s final reply, and close it via `close_agent` when exposed.

**Usage:** `$sdd-egm-spec-apply <subsystem_id>`

Where `<subsystem_id>` is a required positional argument matching regex `^[a-zA-Z0-9_-]+$`.

---

## Overview

The `$sdd-egm-spec-apply` skill orchestrates the hermetic Red-Green Test-Driven Development (TDD) implementation lifecycle across three delivery tracks (`module`, `container_service`, and `infra`) resolved from `sdd_cut_archetype`.

---

## Execution Rules

1. **SHA-256 Test Lock (`scripts/sdd_egm_test_lock.py`)**:
   * Define `<lock_args>` as `--test-dir tests` when tests live under `tests/`, or `--test-dir <dir> --test-glob '<pattern>'` (repeatable) when tests live beside source (for example Go `*_test.go` or TypeScript `*.test.ts`). After Confirmation 1 approval, SHA-256 hashes of all locked test files and static fixtures (`*.py`, `*_test.go`, `*.test.ts`, `*.rs`, `.json`, `.yaml`, `.yml`, `.csv`, `.sql`) are recorded in `.test_lock.json`, with a backup copy of each file in `.test_lock.json.backup/`, via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot <lock_args> --lock-file .test_lock.json`; no git is required.
   * `sdd_egm_green_implementer` is strictly write-locked from modifying, editing, deleting, or creating any locked test files (`tests/` or co-located `<lock_args>` matches).
   * Any hash mismatch, test modification, or unauthorized test creation during Green phase detected by `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify <lock_args> --lock-file .test_lock.json` exits 1 (`TAMPERING_DETECTED: modified=[...], deleted=[...], added=[...]`) after restoring the locked files from the backup copy and saving the tampered and added files under `.test_lock_quarantine/` (nothing is deleted unsaved); the orchestrator then terminates the Green phase on Iteration 1 with status `BLOCKED`.
   * The lock file lives in the workspace, so it detects edits rather than preventing them. Record the `LOCK_DIGEST` line printed by every snapshot you run; a verify that prints a different digest means the lock was edited or re-sealed: treat it as tampering.
2. **Fix Delegation**:
   * The root orchestrator MUST NOT directly edit production or test files during triage remediation.
   * The orchestrator MUST strictly delegate test fixes to `sdd_egm_red_implementer` (followed by Test Rigor re-audit, path-scoped commit amendment, and baseline hash update) and production code fixes to `sdd_egm_green_implementer` (followed by test immutability check and native test run).
3. **Bounded Native Execution & 32KB Log Bounding**:
   * All build, compilation, and test commands (`pytest`, `npm test`, `cargo test`, `go test ./...`) are executed with `CI=true` and `PYTHONUNBUFFERED=1` in a bounded loop (max 10 iterations).
   * Console outputs exceeding 32KB are clamped to first 16KB and last 16KB to prevent context saturation.
4. **True Red State & Failure Reporting**:
   * **True Red Requirement (Zero False-Positive Tests)**: For procedural tracks, verify that the test suite fails (`exit code != 0` on net-new/delta requirement assertions or unimplemented stubs; pre-existing baseline/preservation tests in a modified test file may pass). If all assertions pass (`exit code 0`) or a net-new capability test passes *before* production code is implemented, reject as a **False Positive Red State** and delegate fixes back to `sdd_egm_red_implementer`.
   * **No Silent Failures / Transparent Diagnostic Reporting**: Never swallow, hide, or silently bypass failed tests at any phase (Red, Green iterations, or final verification). Explicitly output in chat: the exact command executed, failure count, exit code, failing test names, and tracebacks.
5. **Hermetic Scope & Live Eval Verification**:
   * **Mandatory Red & Green Execution Across All Eval Modes (`INV-6`)**: Choosing `EVAL_PENDING` (skipping live LLM evaluation calls) MUST NEVER skip Step 2 (Red Phase), Step 3 (Test Rigor Audit), Step 4 (Green Phase), or Step 5 (Code Critic Audit) on initial cuts.
   * **Anti-Fabrication of Eval Verification (`INV-4`)**: When `eval_pending_requirements > 0`, `Test Tier: eval` requirements MUST remain unchecked; Step 6.1 applies the full checkbox and `sdd_status` rules.
   * Upon terminal failure (`BLOCKED` or `HOST_TOOLCHAIN_MISSING`), deliverable checkboxes in `design.md` Section 4 remain `[ ]` and `design.md` frontmatter retains `sdd_impl_status: NOT_STARTED` (or `sdd_status: DRAFT`).
6. **Confirmation Checkpoints**:
   * For procedural tracks (`module`, `container_service`), the orchestrator is STRICTLY FORBIDDEN from autonomously bypassing Confirmation 1, Confirmation 2, or Confirmation 3 without stopping to present interactive options and receiving explicit user confirmation in chat.
   * For `infra`, Confirmations 1, 2, and 3 are bypassed, flowing directly to the Step 6 Interactive Staging Menu.
   * For `container_service`, Step 6 completes autonomously without an interactive staging pause.
7. **Offline Execution Scope**:
   * The orchestrator and all dispatched subagents MUST NOT execute mutating cloud commands (`terraform apply`, `gcloud`), container builds (`docker build`, `podman build`, `pack`), or background daemon processes during automated workflow phases. Verification is bounded strictly to local filesystem inspection, static linting, offline unit tests, and declared `tests/eval/` behavioral evaluation harnesses.
8. **Fresh Worker Spawns, Handover Context & Serial Barrier**:
    * **Fresh Worker Spawns**: Spawn a **fresh** `sdd_egm_red_implementer` or `sdd_egm_green_implementer` via `spawn_agent` (`fork_context: false` or `fork_turns: "none"`, reading `<plugin_root>/agents/<role>.md`) for every Red or Green turn: the first dispatch, each repair turn in Step 2–3/4.5 and Step 4's inner loop, every Step 5 repair round, and Step 6 remediation. Spawn a fresh audit synthesizer (`sdd_egm_synthesizer_test_audit`, `sdd_egm_synthesizer_code_critic`) on every audit/re-audit, wait via `wait_agent`, and close finished threads via `close_agent` when exposed.
    * **Single-Writer Serial Execution Barrier**: Never execute `sdd_egm_red_implementer` and `sdd_egm_green_implementer` concurrently. Wait for the active worker's 4-Part Worker Verification Report (`Outcome`, `What changed`, `Verification`, `Open items`) before transitioning phases or mutating `.test_lock.json`.
    * **Handover Context**: A fresh worker has no memory of earlier turns. On every turn after the first dispatch of a worker role, repeat that role's first-dispatch inputs (`spec.md`, `design.md`, requirements, and target file paths; for Green also the read-only test paths) and add a structured **4-Part Handover Context** (`Prior Diff`, `Failed Command`, `Exact Error Trace`, `Prior Hypothesis`).
9. **Path-Scoped Test Commit Amendment & Batch Intake**:
    * **Path-Scoped Test Commit Amendment**: When a test assertion bug is remediated in Step 3.5 or 4.5, run `amend_files(<target_test_files>)` (Step 1.1) before re-sealing `.test_lock.json`, keeping dirty production files out of the Red test commit.
    * **Batch Questioning**: When intake disambiguation or interactive confirmation is required, use `request_user_input` (batching up to 3 concise questions when available in the active Codex mode; otherwise ask one plain-text question in chat and wait for the answer).

---

## Workflow Steps

### Step 1: Ingest & Pre-Flight Toolchain Discovery

1. **Subsystem Validation, Docroot, Plugin-Root & VCS Resolution**:
   * Validate `<subsystem_id>` against regex pattern `^[a-zA-Z0-9_-]+$`.
   * Discover `{openspec_root}` at `docs/openspec/` (fallback `.openspec/`), or `<subproject>/docs/openspec/` (fallback `<subproject>/.openspec/`) in a monorepo.
   * Resolve `<plugin_root>` by ascending 3 directory levels from the discovered absolute path of this skill file (`<plugin_root>/skills/sdd-egm-spec-apply/SKILL.md`); never substitute files from the user's repository for bundled plugin personas or scripts.
   * Inspect `{openspec_root}/specs/<subsystem_id>/design.md`. Halt with an actionable error if `design.md` is missing. (`design.md` is the sole normative contract — no `spec.md` is required or expected; do not look for or create `spec.md`.)
   * Detect workspace VCS (check `.jj` **before** `.git` so colocated Jujutsu repos use `jj`: `jj` via `.jj`, else `git` via `.git` / `git rev-parse --is-inside-work-tree`, else `hg` via `.hg`, else `none`—no VCS is required; preserve the engineer's configured VCS identity) and bind three path-scoped VCS helpers used across Steps 2–5:
     - `commit_files(<files>, <msg>)`: `jj`: `jj commit <files> -m <msg>`; `git`: `git add <files> && git commit --no-verify -m <msg>`; `hg`: `hg commit <files> -m <msg>`; `none`: no-op (`.test_lock.json.backup/` serves as baseline).
     - `amend_files(<files>)`: `jj`: `jj squash <files>`; `git`: `git add <files> && git commit --amend --no-edit --no-verify --only -- <files>`; `hg`: `hg amend <files>`; `none`: no-op.
     - `changed_files()`: `jj`: `jj diff --name-only`; `git`: union of `git diff --name-only HEAD` and `git ls-files --others --exclude-standard`; `hg`: `hg status --modified --added --unknown --no-status`; `none`: active `<target_production_files>` and `<target_test_files>`.
   * When starting a fresh cut (not entering `EVAL_PENDING` resume) (and NOT entering the `EVAL_PENDING` Resume / Promotion Fast-Path below), clear any stale `.test_lock.json` remaining in workspace root or subsystem directory from prior runs via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`.
2. **Archetype Ingestion & Toolchain Pre-Flight**:
   * Parse `sdd_cut_archetype` from opening frontmatter lines 1–10 of `design.md` (stripping enclosing quotes and whitespace, `.lower()`), defaulting to `module`.
   * Route across `{module, container_service, infra}`, read the matching track reference once, and verify required host binaries before Step 2:
     - `module`: read `"<plugin_root>/skills/sdd-egm-spec-apply/references/module.md"`.
     - `container_service`: if `spec.md` targets a `Dockerfile` or `Containerfile`, verify `command -v hadolint` succeeds (else halt immediately with `HOST_TOOLCHAIN_MISSING`); then read `"<plugin_root>/skills/sdd-egm-spec-apply/references/container-service.md"`.
     - `infra`: if specification parsing extracts zero cloud resource declarations, halt immediately with `SPEC_NO_DECLARATIVE_DIRECTIVES`; if `spec.md` targets `*.tf` or `*.tofu` manifests, verify `command -v terraform || command -v tofu` succeeds (else halt immediately with `HOST_TOOLCHAIN_MISSING`); then read `"<plugin_root>/skills/sdd-egm-spec-apply/references/infra.md"`.
3. **Eval Execution Mode Selection & `EVAL_PENDING` Resume / Promotion Fast-Path**:
   * **Engineer Eval Mode Choice**: When `design.md` Section 4 declares one or more `eval`-tier deliverables, Step 1 captures the engineer's choice to either **Run Live LLM Evaluations** (default when credentials are available) or **Skip Live LLM Evaluations (`EVAL_PENDING`)**. Initial cuts (`sdd_status: DRAFT`) still run Steps 2–5 (`INV-6`).
   * **Step 1 `EVAL_PENDING` Resume / Promotion Fast-Path**: When `$sdd-egm-spec-apply <subsystem_id>` is re-invoked on a cut at `sdd_status: EVAL_PENDING` with live evaluations enabled:
     1. **Bypass Stale Lock Cleanup & Verify Test Lock Integrity**: Step 1 MUST bypass pre-flight stale lock cleanup (`sdd_egm_test_lock.py unlock`). Verify `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify <lock_args> --lock-file .test_lock.json` (`TEST_LOCK_VERIFIED`; record its `LOCK_DIGEST`), or snapshot a fresh `.test_lock.json` if superseded by an intervening cut when `<target_test_files>` do not appear in `changed_files()` (require a Test Rigor re-audit if `<target_test_files>` have uncommitted edits or no VCS is active).
     2. **Offline Sanity Check (`Step 4a`)**: Execute `Step 4a` offline unit tests + static linters asserting `100%` pass.
     3. **Bypass Step 2 True Red Enforcement & Transition to `Step 4b`**: Bypass Step 2 True Red failure enforcement (preventing `False Positive Red State` deadlocks against already-implemented production code) and transition directly to `Step 4b` live evaluation verification (and Step 5 Code Critic Audit if any repair occurs) before Step 6 promotion to `sdd_status: VERIFIED` (`eval_status: LIVE_VERIFIED`).

---

### Step 2: Red Phase (Test Compilation & Baseline Verification)

#### Track A: Procedural Tracks (`module`, `container_service`)
* Look up and execute §Step 2 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/module.md"` (or `container-service.md`; read it if not already loaded in Step 1.2): ensure `.test_lock.json` is unlocked, dispatch `sdd_egm_red_implementer`, physically execute the test runner and (when declared) `Test Tier: eval` suites to confirm True Red failure (`exit code != 0`, rejecting any `False Positive Red State`), record the Red test baseline via `commit_files(<target_test_files>, "test: red-phase test baseline for <subsystem_id>")`, and render the Red Phase Execution Summary in chat.

#### Track B: Infrastructure Track (`infra`)
* Look up and execute §Step 2 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/infra.md"` (read it if not already loaded in Step 1.2).

---

### Step 3: Pre-Green Test Rigor Audit & Baseline Snapshot

#### Track A: Procedural Tracks (`module`, `container_service`)
1. **Test Rigor Audit & Remediation (Step 3.5)**:
   * Look up and execute §Step 3 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/module.md"` (or `container-service.md`; read it if not already loaded in Step 1.2): dispatch delta-scoped `sdd_egm_synthesizer_test_audit`, halt and escalate to the engineer if `Status == "ESCALATE_SPEC_CONFLICT"`, or if `Status == "CHANGES_REQUESTED"`, remediate via `sdd_egm_red_implementer`, stage and amend only `<modified_test_files>` in the Red baseline commit (Rule 9), and re-verify the delta-scoped Test Rigor audit until `Status == "APPROVED"`.
2. **Present Confirmation 1 & STOP**:
   * Present interactive options in chat and wait for user response:
     - `1. Proceed to Green Phase (Recommended)`
     - `2. Re-run Test Rigor Audit`
     - `3. Re-compile Tests (Red Phase)`
3. **Test Immutability Snapshot**:
   * After Confirmation 1 approval, run `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot <lock_args> --lock-file .test_lock.json`.
   * Copies the locked files to `.test_lock.json.backup/`; aborts with exit code 1 (`EMPTY_TEST_LOCK`, `INVALID_TEST_DIR_BOUNDARY`, `INVALID_BACKUP_DIR`, or `TEST_LOCK_SYMLINK_REJECTED`) if nothing is locked, a path is unsafe, or the test tree contains a symlink.
   * Records `.test_lock.json` (SHA-256 digests, the backup location, and the git commit when there is one) and prints `LOCK_DIGEST`; record it (Rule 1).

#### Track B: Infrastructure Track (`infra`)
* The Test Rigor audit, Confirmation 1, and test locking are bypassed.

---

### Step 4: Green Phase (Production Code Implementation & Verification)

#### Track A: Procedural Tracks (`module`, `container_service`)
1. **Green Implementation, Tampering Interception & Verification (`Step 4a` / `Step 4b`)**:
   * Look up and execute §Step 4 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/module.md"` (or `container-service.md`; read it if not already loaded in Step 1.2): spawn `sdd_egm_green_implementer` and iterate `Step 4a` (native unit tests, static linters, and `hadolint` on `container_service`) and `Step 4b` (live evaluations when enabled, recording `eval_status`).
2. **Orchestrator Impasse, Broken-Test Amendment (Step 4.5) & Tampering Interception**:
   * If `IMPASSE_BROKEN_TEST` is received (whether from a unit test or an evaluation harness bug):
     - When a genuine test or eval harness bug is confirmed during Step 4.5 remediation, unlock `.test_lock.json` (`python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`), spawn a fresh `sdd_egm_red_implementer` (Rule 8 handover) to fix the test or `tests/eval/` harness, re-run the Test Rigor audit, stage and amend only `<target_test_files>` (Rule 9) so dirty production files are never swept into the Red test commit, and re-seal `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot <lock_args> --lock-file .test_lock.json`.
     - If the impasse cannot be resolved or represents a terminal test failure, immediately terminate the Green phase repair loop on the current iteration without retrying, print diagnostic in chat, and halt with status `BLOCKED`.
   * Run `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify <lock_args> --lock-file .test_lock.json` and compare its `LOCK_DIGEST` with the recorded one.
   * If tampering is detected (exit code 1): the script has already restored the locked test files from the backup copy (`TEST_LOCK_RESTORED`) and saved the tampered copies under `.test_lock_quarantine/`, so run no manual rollback commands; if it reports `RESTORE_INCOMPLETE`, list the affected test files for the engineer to restore. If the digest differs, the lock itself was changed: when in VCS, show the diff stat on `<target_test_files>` (`git/hg/jj diff --stat`). In both cases the orchestrator terminates Green phase on Iteration 1 with terminal status `BLOCKED`.
3. **Confirmation 2 & STOP**:
   * Present interactive options in chat:
     - `1. Proceed to Code Critic Swarm (Recommended)`
     - `2. Re-run Native Tests`
     - `3. Refine Production Implementation (Green Phase)`

#### Track B: Infrastructure Track (`infra`)
* Look up and execute §Step 4 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/infra.md"` (read it if not already loaded in Step 1.2).

---

### Step 5: Post-Green Code Critic Swarm & Inline Hygiene

#### Track A & B: Procedural Tracks (`module`, `container_service`)
1. **Critic Swarm & Track Hygiene**:
   * Look up and execute §Step 5 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/module.md"` (or `container-service.md`; read it if not already loaded in Step 1.2) to dispatch `sdd_egm_synthesizer_code_critic` (with asymmetric repair scoping on Iteration >= 2, plus Mock Trap exemption and 4-point container recipe hygiene audit on `container_service`).
2. **Executive Triage Menu**:
   * If the report has zero findings, skip to Confirmation 3. Otherwise present 3 options:
     - `Option 1: Fast Path`: one table of all findings with a recommended disposition for each. 🔴 Blockers need an explicit decision; the engineer confirms or edits the rest in one reply.
     - `Option 2: Focused Walkthrough (Recommended)`: one turn per 🔴 Blocker and 🟡 Major, then one confirmation table for the 🟢 Nits.
     - `Option 3: Detailed Walkthrough`: one turn per finding, Nits included.
   * In every option, show each finding as reported (ID, severity, lens, symbol, safeguard) next to the orchestrator's recommendation and rationale. Dispositions: `ACCEPTED`, `ACCEPTED (MODIFIED)`, `REJECTED` (with rationale), or `DEFERRED` (recorded, not fixed in this cut).
   * After the last decision, print the disposition table in chat and send all accepted fixes through one Strict Fix Delegation pass (item 3).
3. **Fix Delegation (Additive Regression Tests, Fresh Green & Regression Guard)**:
   * Existing-test fixes (editing/relaxing an existing assertion): run Step 4.5 (unlock `.test_lock.json` -> `sdd_egm_red_implementer` -> Test Rigor re-audit -> path-scoped amend -> snapshot `.test_lock.json`).
   * Behavioral production fixes (new/changed logic, guards, state transitions, or parser branches): unlock `.test_lock.json` -> `sdd_egm_red_implementer` appends failing test(s) for both the failure case and a valid neighbor without editing existing tests -> verify True Red and zero edits to existing tests -> path-scoped amend -> snapshot `.test_lock.json` (no Test Rigor re-audit when strictly additive). Skip Red for mechanical fixes (docstrings, renames, formatting, non-branching prompts).
   * Production implementation (`INV-5`): spawn a **fresh** `sdd_egm_green_implementer` via `spawn_agent` (batch sequentially if `> 8` fixes), then verify `.test_lock.json` -> `Step 4a` `100%` pass -> `Step 4b` when enabled.
4. **Confirmation 3 & STOP**:
   * Present options: `1. Proceed to Finalization (Recommended)`, `2. Re-run Code Critic Swarm`, `3. Re-run Native Tests`.

#### Track C: Infrastructure Track (`infra`)
* Look up and execute §Step 5 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/infra.md"` (read it if not already loaded in Step 1.2).

---

### Step 6: Finalization & Interactive Staging Menu

#### Shared Finalization Sequence (Executed Upon Verification)
1. **Specification Checkbox & Status Finalization (`INV-4`)**:
   * When `eval_pending_requirements == 0` (`eval_status: LIVE_VERIFIED` or `eval_status: NOT_APPLICABLE`): mark completed deliverable rows in `design.md` Section 4 as `[x]` and set `sdd_impl_status: VERIFIED` in `design.md` frontmatter.
   * When `eval_pending_requirements > 0` (`eval_status: EVAL_SKIPPED`): mark verified `unit`, `linter`, and `probe` deliverable rows in `design.md` Section 4 as `[x]`, leave `eval`-tier rows unchecked `[ ]` in `design.md` Section 4, set `design.md` frontmatter `sdd_impl_status: EVAL_PENDING`, and output the copy-pasteable live evaluation command in chat.
2. Retain `{openspec_root}/specs/<subsystem_id>/code_critic_report.md` on disk as an immutable milestone artifact (do NOT delete).
3. **Conditional `.test_lock.json` Retention & Unlock**:
   * When `eval_pending_requirements == 0`: unlock and remove `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json` (on Procedural tracks).
   * When `eval_pending_requirements > 0` (`sdd_status: EVAL_PENDING`): retain `.test_lock.json` on disk without unlocking or removing it so the Step 1 `EVAL_PENDING` Resume / Promotion Fast-Path can verify `TEST_LOCK_VERIFIED`.
4. Unlink and delete all Tier 1 Disposable Implementation Probes (`scratch/` or `.tmp_probes/`) and any remaining Tier 2 Transient Structural Scaffolding.

#### Track A: Code Module (`module`)
* Execute the Shared Finalization Sequence.

#### Track B: Container Service (`container_service`)
* Execute the Shared Finalization Sequence.
* Render Plane 2 operational runbooks (local build, container run, health probes) prominently inside a dedicated markdown code block in chat.

#### Track C: Cloud Infrastructure (`infra`)
* Render complete copy-pasteable terminal runbook in chat, then halt and present the 3-option Interactive Staging Menu:
   - **Option 1: Staging Verified**: Developer confirms manual terminal commands succeeded. Execute the Shared Finalization Sequence with `operational_status: STAGING_VERIFIED`.
   - **Option 2: Terminal Remediation**: Developer encountered errors during manual execution. Prompt for terminal error diagnostics, record `operational_status: REMEDIATION_PENDING`, invoke `sdd_egm_green_implementer` (overriding `PRESERVED_EXISTING` bypass guard), and loop back to Step 4 static validation (strictly withholding `spec.md` promotion).
   - **Option 3: Defer to CI/CD**: Developer defers live cloud operations to CI/CD. Execute the Shared Finalization Sequence with `operational_status: DEFERRED_TO_CI_CD`.
