---
name: sdd-egm-spec-apply
description: Automated test-driven code implementation engine. Converts specification scenarios into native unit tests, writes the production code to make them pass, runs tests using local project build tools, and verifies test assertions and coverage.
---

# /sdd-egm-spec-apply: Hermetic 2-Gate Red-Green TDD Engine & SHA-256 Test Lock

**Usage:** `/sdd-egm-spec-apply <subsystem_id>`

Where `<subsystem_id>` is a required positional argument matching regex `^[a-zA-Z0-9_-]+$`.

---

## Overview

The `/sdd-egm-spec-apply` skill orchestrates the hermetic 2-Gate Red-Green Test-Driven Development (TDD) implementation lifecycle for the Elephant-Goldfish Spec-Driven Development (SDD) plugin.

It ingests `sdd_cut_archetype` from specification frontmatter, normalizes legacy aliases, and establishes tri-state routing across three delivery tracks: `in_memory_library`, `packaged_service`, and `declarative_infra`.

---

## Execution Constraints & Architectural Invariants

1. **SHA-256 Test Lock (`scripts/sdd_egm_test_lock.py`)**:
   * Strictly AFTER Confirmation Gate 1 approval, SHA-256 hashes of all test files and static fixtures under the repository's `tests/` directory (`*.py`, `*_test.go`, `*.test.ts`, `*.rs`, `.json`, `.yaml`, `.yml`, `.csv`, `.sql`) and the locked commit are recorded in `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot --test-dir tests --lock-file .test_lock.json`. Test files outside `tests/` (for example Go `*_test.go` or `*.test.ts` files kept beside the source) are not hashed and not protected by the lock; say so at Gate 1 when any target test file is outside `tests/`.
   * `sdd_egm_green_implementer` is strictly write-locked from modifying, editing, deleting, or creating test files under `tests/`.
   * Any hash mismatch, test modification, or unauthorized test creation during Green phase detected by `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify --test-dir tests --lock-file .test_lock.json` exits 1 (`TAMPERING_DETECTED: modified=[...], deleted=[...], added=[...]`) after restoring the locked files from the locked commit and saving the tampered and added files under `.test_lock_quarantine/` (nothing is deleted unsaved); the orchestrator then terminates the Green phase on Iteration 1 with status `BLOCKED`.
   * The lock file lives in the workspace, so it detects edits rather than preventing them. Record the `LOCK_DIGEST` line printed by every snapshot you run; a verify that prints a different digest means the lock was edited or re-sealed: treat it as tampering.
2. **Strict Fix Delegation Invariant**:
   * The root orchestrator MUST NOT directly edit production or test files during triage remediation.
   * The orchestrator MUST strictly delegate test fixes to `sdd_egm_red_implementer` (followed by Gate 1 re-audit, path-scoped commit amendment, and baseline hash update) and production code fixes to `sdd_egm_green_implementer` (followed by test immutability check and native test run).
3. **Bounded Native Execution & 32KB Log Bounding**:
   * All build, compilation, and test commands (`pytest`, `npm test`, `cargo test`, `go test ./...`) are executed with `CI=true` and `PYTHONUNBUFFERED=1` in a bounded loop (max 10 iterations).
   * Console outputs exceeding 32KB are clamped to first 16KB and last 16KB to prevent context saturation.
4. **True Red State & Mandatory Failure Reporting Invariant**:
   * **True Red Invariant (Zero False-Positive Tests)**: For procedural tracks, the orchestrator MUST verify that the test suite fails (non-zero exit code with assertion failures or unimplemented stubs). If any newly authored test passes *before* production code is implemented, the orchestrator MUST immediately reject the test suite as a **False Positive Red State** and delegate fixes back to `sdd_egm_red_implementer`.
   * **No Silent Failures / Transparent Diagnostic Reporting**: The orchestrator is strictly forbidden from swallowing, hiding, or silently bypassing failed tests at any phase (Red, Green iterations, or final verification). The orchestrator MUST explicitly output in user-visible chat: the exact command executed, failure count, exit code, failing test names, and tracebacks.
5. **Hermetic Scope, Live Eval Verification & Anti-Fabrication Invariant**:
   * **Mandatory Red & Green Execution Across All Eval Modes (`INV-6`)**: Choosing `EVAL_PENDING` (skipping live LLM evaluation calls) MUST NEVER skip Step 2 (Red Phase), Step 3 (Gate 1), Step 4 (Green Phase), or Step 5 (Gate 2); initial cuts always execute Step 2, Step 3, Step 4, and Step 5 without skipping Red or Green regardless of mode.
   * **Anti-Fabrication of Eval Verification (`INV-4`)**: When `eval_pending_requirements > 0`, `Test Tier: eval` requirements MUST remain unchecked; Step 6.1 applies the full checkbox and `sdd_status` rules.
   * Upon terminal failure (`BLOCKED` or `HOST_TOOLCHAIN_MISSING`), requirement checkboxes remain unchecked `### [ ] REQ-XXXX: <Title>` and specification frontmatter retains `sdd_status: DRAFT`.
6. **Mandatory Halts at Confirmation Gates**:
   * For procedural tracks (`in_memory_library`, `packaged_service`), the orchestrator is STRICTLY FORBIDDEN from autonomously bypassing Confirmation Gate 1, Confirmation Gate 2, or Confirmation Gate 3 without stopping to present interactive options and receiving explicit user confirmation in chat.
   * For `declarative_infra`, Confirmation Gates 1, 2, and 3 are bypassed, flowing directly to Step 6 Interactive Staging Gate.
   * For `packaged_service`, Step 6 completes autonomously without an interactive staging pause.
7. **Offline Execution Perimeter**:
   * The orchestrator and all dispatched subagents MUST NOT execute mutating cloud commands (`terraform apply`, `gcloud`), container builds (`docker build`, `podman build`, `pack`), or background daemon processes during automated workflow phases. Verification is bounded strictly to local filesystem inspection, static linting, offline unit tests, and declared `tests/eval/` behavioral evaluation harnesses.
8. **Single-Spawn Subagent Reuse, Serial Writer Barrier & Cold-Spawn Fallback Handover**:
    * **Single-Spawn Subagent Reuse**: Spawn each implementer role (`sdd_egm_red_implementer`, `sdd_egm_green_implementer`) **once** via `invoke_subagent(Subagents=[{"TypeName": ..., "Role": ..., "Workspace": "inherit", "Prompt": ...}])`. Record each implementer's returned `ConversationId` (`red_worker_id`, `green_worker_id`) and reuse that `ConversationId` via `send_message(Recipient=<worker_conversation_id>, Message=...)` across all subsequent repair iterations rather than re-spawning fresh subagents on every loop. Audit synthesizers (`sdd_egm_synthesizer_test_audit`, `sdd_egm_synthesizer_code_critic`) are the exception: they finish after writing their report and discard later messages, so dispatch a fresh synthesizer via `invoke_subagent` for every audit and re-audit.
    * **Single-Writer Serial Execution Barrier**: Never execute `sdd_egm_red_implementer` and `sdd_egm_green_implementer` concurrently. Wait for the active worker's 4-Part Worker Verification Report (`Outcome`, `What changed`, `Verification`, `Open items`) before transitioning phases or mutating `.test_lock.json`.
    * **Cold-Spawn Fallback Handover**: If `send_message(Recipient=<worker_conversation_id>, Message=...)` fails or the subagent context window is exhausted, cold-spawn a replacement worker via `invoke_subagent` (Invariant 8 format) passing a structured **4-Part Handover Context** (`Prior Diff`, `Failed Command`, `Exact Error Trace`, `Prior Hypothesis`).
9. **Path-Scoped Test Commit Amendment & Batch Intake**:
    * **Path-Scoped Test Commit Amendment**: Whenever a test assertion bug is remediated during Step 3.5 or Step 4.5, stage and amend **only** test files into the Red baseline commit via `git add tests/ && git commit --amend --no-edit --no-verify --only -- tests/` before re-sealing `.test_lock.json`, ensuring dirty production files in the working tree are never swept into the test commit.
    * **Batch Questioning**: When intake disambiguation or interactive confirmation is required, use `ask_question(questions=[{"question": ..., "options": [...], "is_multi_select": ...}])`.

---

## Workflow Steps

### Step 1: Ingest & Pre-Flight Toolchain Discovery

1. **Subsystem Validation, Docroot & Plugin-Root Resolution**:
   * Validate `<subsystem_id>` against regex pattern `^[a-zA-Z0-9_-]+$`.
   * Discover `{openspec_root}` at `docs/openspec/` (or fallback `.openspec/`).
   * Resolve `<plugin_root>` dynamically by ascending 3 directory levels from this skill file (`<plugin_root>/skills/sdd-egm-spec-apply/SKILL.md`), falling back to the first existing of `.agents/plugins/sdd-egm` or `~/.gemini/config/plugins/sdd-egm`.
   * Inspect `{openspec_root}/specs/<subsystem_id>/spec.md` and `design.md` via `view_file`. Halt with an actionable error if either document is missing.
   * Confirm git repository presence via `git rev-parse --is-inside-work-tree` or checking whether `.git` exists as a file or directory (`Path(".git").exists()`).
   * When starting a fresh cut from `sdd_status: DRAFT` (and NOT entering the `EVAL_PENDING` Resume / Promotion Fast-Path below), clear any stale `.test_lock.json` remaining in workspace root or subsystem directory from prior runs via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`.
   * Preserve and use the engineer's configured git identity (`user.name` and `user.email`) for automated baseline and amend commits.
2. **Archetype Ingestion & Alias Normalization**:
   * Parse `sdd_cut_archetype` from opening comment frontmatter lines 1–10 of `spec.md` (stripping enclosing quotes and whitespace, with `.lower()` normalization).
   * Fall back to `design.md` frontmatter lines 1–10 if missing from `spec.md`.
   * Default fallback to `in_memory_library` if absent from both documents.
   * Apply alias normalization dictionary:
     - `packaged_container` -> `packaged_service`
     - `container_service` -> `packaged_service`
     - `deployed_cloud_app` -> `declarative_infra`
     - `cloud_infrastructure` -> `declarative_infra`
   * Establish tri-state routing across `in_memory_library`, `packaged_service`, and `declarative_infra`, and load the matching track reference once via `view_file`:
     - `in_memory_library`: read `"<plugin_root>/skills/sdd-egm-spec-apply/references/in-memory-library.md"`.
     - `packaged_service`: read `"<plugin_root>/skills/sdd-egm-spec-apply/references/packaged-service.md"`.
     - `declarative_infra`: if specification parsing extracts zero cloud resource declarations, halt immediately with `SPEC_NO_DECLARATIVE_DIRECTIVES`; otherwise read `"<plugin_root>/skills/sdd-egm-spec-apply/references/declarative-infra.md"`.
3. **Eval Execution Mode Selection & `EVAL_PENDING` Resume / Promotion Fast-Path**:
   * **Engineer Eval Mode Choice**: When `spec.md` declares one or more `Test Tier: eval` requirements, Step 1 captures the engineer's choice to either **Run Live LLM Evaluations** (default when credentials are available) or **Skip Live LLM Evaluations (`EVAL_PENDING`)**. Initial cuts (`sdd_status: DRAFT`) still run Steps 2–5 (`INV-6`).
   * **Step 1 `EVAL_PENDING` Resume / Promotion Fast-Path**: When `/sdd-egm-spec-apply <subsystem_id>` is re-invoked on a cut at `sdd_status: EVAL_PENDING` with live evaluations enabled:
     1. **Bypass Stale Lock Cleanup & Verify Test Lock Integrity**: Step 1 MUST bypass pre-flight stale lock cleanup (`sdd_egm_test_lock.py unlock`). Verify `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify --test-dir tests --lock-file .test_lock.json` (`TEST_LOCK_VERIFIED`; record its `LOCK_DIGEST`), or snapshot a fresh `.test_lock.json` if superseded by an intervening cut when `git status --porcelain tests/` is empty (requiring Gate 1 re-audit only if `tests/` has uncommitted modifications).
     2. **Offline Sanity Check (`Step 4a`)**: Execute `Step 4a` offline unit tests + static linters asserting `100%` pass.
     3. **Bypass Step 2 True Red Enforcement & Transition to `Step 4b`**: Bypass Step 2 True Red failure enforcement (preventing `False Positive Red State` deadlocks against already-implemented production code) and transition directly to `Step 4b` live evaluation verification (and Step 5 Gate 2 if any repair occurs) before Step 6 promotion to `sdd_status: VERIFIED` (`eval_status: LIVE_VERIFIED`).

---

### Step 2: Red Phase (Test Compilation & Baseline Verification)

#### Track A: Procedural Tracks (`in_memory_library`, `packaged_service`)
* Look up and execute §Step 2 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/in-memory-library.md"` (or `packaged-service.md`; read via `view_file` if not already loaded in Step 1.2): ensure `.test_lock.json` is unlocked, dispatch `sdd_egm_red_implementer` (`red_worker_id`), physically execute the test runner and (when declared) `Test Tier: eval` suites to confirm True Red failure (`exit code != 0`, rejecting any `False Positive Red State`), commit the Red test baseline (`git add <target_test_files> && git commit --no-verify -m "test: red-phase test baseline for <subsystem_id>"`), and render the Red Phase Execution Summary in chat.

#### Track B: Declarative Track (`declarative_infra`)
* Look up and execute §Step 2 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/declarative-infra.md"` (read via `view_file` if not already loaded in Step 1.2).

---

### Step 3: Gate 1 (Pre-Green Test Rigor Audit & Baseline Snapshot)

#### Track A: Procedural Tracks (`in_memory_library`, `packaged_service`)
1. **Gate 1 Test Rigor Audit & Remediation (Step 3.5)**:
   * Look up and execute §Step 3 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/in-memory-library.md"` (or `packaged-service.md`; read via `view_file` if not already loaded in Step 1.2): dispatch `sdd_egm_synthesizer_test_audit`, and if `Status == "CHANGES_REQUESTED"`, remediate via `sdd_egm_red_implementer`, stage and amend only `tests/` in the Red baseline commit (Invariant 9), and re-verify Gate 1 until `Status == "APPROVED"`.
2. **Present Interactive Confirmation Gate 1 & STOP**:
   * Present interactive options in chat and wait for user response:
     - `1. Proceed to Green Phase (Recommended)`
     - `2. Re-run Test Rigor Audit`
     - `3. Re-compile Tests (Red Phase)`
3. **Test Immutability Snapshot**:
   * Strictly AFTER Confirmation Gate 1 approval, run `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot --test-dir tests --lock-file .test_lock.json`.
   * Verifies git working tree cleanliness (`git status --porcelain tests`); aborts with exit code 1 (`GIT_BASELINE_UNCOMMITTED`) if uncommitted changes exist.
   * Records `.test_lock.json` (SHA-256 digests plus the locked commit) and prints `LOCK_DIGEST`; record it (Invariant 1).

#### Track B: Declarative Track (`declarative_infra`)
* Gate 1, Confirmation Gate 1, and test locking are bypassed.

---

### Step 4: Green Phase (Production Code Implementation & Verification)

#### Track A: Procedural Tracks (`in_memory_library`, `packaged_service`)
1. **Green Implementation, Tampering Interception & Verification (`Step 4a` / `Step 4b`)**:
   * Look up and execute §Step 4 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/in-memory-library.md"` (or `packaged-service.md`; read via `view_file` if not already loaded in Step 1.2): spawn `sdd_egm_green_implementer` (`green_worker_id`) and iterate `Step 4a` (native unit tests, static linters, and `hadolint` on `packaged_service`) and `Step 4b` (live evaluations when enabled, recording `eval_status`).
2. **Orchestrator Impasse, Broken-Test Amendment (Step 4.5) & Tampering Interception**:
   * If `IMPASSE_BROKEN_TEST` is received (whether from a unit test or an evaluation harness bug):
     - When a genuine test or eval harness bug is confirmed during Step 4.5 remediation, unlock `.test_lock.json` (`python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`), reuse `sdd_egm_red_implementer` via `send_message(Recipient=red_worker_id, Message=...)` to fix the test or `tests/eval/` harness, re-run Gate 1 audit, stage and amend only test files via `git add tests/ && git commit --amend --no-edit --no-verify --only -- tests/` so dirty production files are never swept into the Red test commit, and re-seal `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot --test-dir tests --lock-file .test_lock.json`.
     - If the impasse cannot be resolved or represents a terminal test failure, immediately terminate the Green phase repair loop on the current iteration without retrying, print diagnostic in chat, and halt with status `BLOCKED`.
   * Run `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify --test-dir tests --lock-file .test_lock.json` and compare its `LOCK_DIGEST` with the recorded one.
   * If tampering is detected (exit code 1): the script has already restored `tests/` from the locked commit (`TEST_LOCK_RESTORED`) and saved the tampered copies under `.test_lock_quarantine/`, so run no manual rollback commands; if it reports `RESTORE_INCOMPLETE`, list the affected test files for the engineer to restore. If the digest differs, the lock itself was changed: show `git diff --stat <recorded commit> -- tests`. In both cases the orchestrator terminates Green phase on Iteration 1 with terminal status `BLOCKED`.
3. **Confirmation Gate 2 & STOP**:
   * Present interactive options in chat:
     - `1. Proceed to Code Critic Swarm (Recommended)`
     - `2. Re-run Native Tests`
     - `3. Refine Production Implementation (Green Phase)`

#### Track B: Declarative Track (`declarative_infra`)
* Look up and execute §Step 4 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/declarative-infra.md"` (read via `view_file` if not already loaded in Step 1.2).

---

### Step 5: Gate 2 (Post-Green Quality Critic Swarm & Inline Hygiene)

#### Track A & B: Procedural Tracks (`in_memory_library`, `packaged_service`)
1. **Critic Swarm & Track Hygiene**:
   * Look up and execute §Step 5 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/in-memory-library.md"` (or `packaged-service.md`; read via `view_file` if not already loaded in Step 1.2) to dispatch `sdd_egm_synthesizer_code_critic` (with asymmetric repair scoping on Iteration >= 2, plus Mock Trap exemption and 4-point container recipe hygiene audit on `packaged_service`).
2. **Executive Triage Menu**:
   * If the report has zero findings, skip to Confirmation Gate 3. Otherwise present 3 options:
     - `Option 1: Fast Path`: one table of all findings with a recommended disposition for each. 🔴 Blockers need an explicit decision; the engineer confirms or edits the rest in one reply.
     - `Option 2: Focused Walkthrough (Recommended)`: one turn per 🔴 Blocker and 🟡 Major, then one confirmation table for the 🟢 Nits.
     - `Option 3: Detailed Walkthrough`: one turn per finding, Nits included.
   * In every option, show each finding as reported (ID, severity, lens, symbol, safeguard) next to the orchestrator's recommendation and rationale. Dispositions: `ACCEPTED`, `ACCEPTED (MODIFIED)`, `REJECTED` (with rationale), or `DEFERRED` (recorded, not fixed in this cut).
   * After the last decision, print the disposition table in chat and send all accepted fixes through one Strict Fix Delegation pass (item 3).
3. **Strict Fix Delegation Invariant (Single-Spawn Reuse & Regression Guard)**:
   * Test fixes: run the Step 4.5 test-amendment sequence (unlock `.test_lock.json` -> reuse `sdd_egm_red_implementer` -> Gate 1 re-audit -> path-scoped amend -> snapshot `.test_lock.json`) -> delegate production alignment to `sdd_egm_green_implementer` via `send_message(Recipient=green_worker_id, Message=...)`.
   * Production fixes (`INV-5`): reuse `sdd_egm_green_implementer` via `send_message(Recipient=green_worker_id, Message=...)`, then run the Step 4b regression-guarded verification (verify `.test_lock.json` -> `Step 4a` `100%` pass -> `Step 4b` when live evaluations are enabled).
4. **Confirmation Gate 3 & STOP**:
   * Present options: `1. Proceed to Finalization (Recommended)`, `2. Re-run Code Critic Swarm`, `3. Re-run Native Tests`.

#### Track C: Declarative Track (`declarative_infra`)
* Look up and execute §Step 5 of `"<plugin_root>/skills/sdd-egm-spec-apply/references/declarative-infra.md"` (read via `view_file` if not already loaded in Step 1.2).

---

### Step 6: Finalization & Interactive Staging Gate

#### Shared Finalization Sequence (Executed Upon Verification)
1. **Specification Checkbox & Status Finalization (`INV-4`)**:
   * When `eval_pending_requirements == 0` (`eval_status: LIVE_VERIFIED` or `eval_status: NOT_APPLICABLE`): mark all completed requirements in `{openspec_root}/specs/<subsystem_id>/spec.md` as `### [x] REQ-XXXX: <Title>`, and promote `spec.md` frontmatter to `sdd_status: VERIFIED`.
   * When `eval_pending_requirements > 0` (`eval_status: EVAL_SKIPPED`): mark verified `unit`, `linter`, and `probe` requirements as `### [x] REQ-XXXX: <Title>`, leave `Test Tier: eval` requirements unchecked `### [ ] REQ-XXXX: <Title>` in `spec.md`, set `spec.md` frontmatter strictly to `sdd_status: EVAL_PENDING`, and output the copy-pasteable live evaluation command in chat.
2. Retain `{openspec_root}/specs/<subsystem_id>/code_critic_report.md` on disk as an immutable milestone artifact (do NOT delete).
3. **Conditional `.test_lock.json` Retention & Unlock**:
   * When `eval_pending_requirements == 0`: unlock and remove `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json` (on Procedural tracks).
   * When `eval_pending_requirements > 0` (`sdd_status: EVAL_PENDING`): retain `.test_lock.json` on disk without unlocking or removing it so the Step 1 `EVAL_PENDING` Resume / Promotion Fast-Path can verify `TEST_LOCK_VERIFIED`.
4. Unlink and delete all Tier 1 Disposable Implementation Probes (`scratch/` or `.tmp_probes/`) and any remaining Tier 2 Transient Structural Scaffolding.

#### Track A: Pure Procedural (`in_memory_library`)
* Execute the Shared Finalization Sequence.

#### Track B: Packaged Service (`packaged_service`)
* Execute the Shared Finalization Sequence.
* Render Plane 2 operational runbooks (local build, container run, health probes) prominently inside a dedicated markdown code block in chat.

#### Track C: Declarative Infrastructure (`declarative_infra`)
* Render complete copy-pasteable terminal runbook in chat, then halt and present the 3-option Interactive Staging Gate menu:
   - **Option 1: Staging Verified**: Developer confirms manual terminal commands succeeded. Execute the Shared Finalization Sequence with `operational_status: STAGING_VERIFIED`.
   - **Option 2: Terminal Remediation**: Developer encountered errors during manual execution. Prompt for terminal error diagnostics, record `operational_status: REMEDIATION_PENDING`, invoke `sdd_egm_green_implementer` (overriding `PRESERVED_EXISTING` bypass guard), and loop back to Step 4 static validation (strictly withholding `spec.md` promotion).
   - **Option 3: Defer to CI/CD**: Developer defers live cloud operations to CI/CD. Execute the Shared Finalization Sequence with `operational_status: DEFERRED_TO_CI_CD`.
