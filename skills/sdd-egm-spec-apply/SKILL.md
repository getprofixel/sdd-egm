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

It ingests `sdd_cut_archetype` from specification frontmatter, normalizes legacy aliases, and establishes tri-state routing across three delivery tracks:
1. `in_memory_library`: Procedural TDD (unit test compilation under `tests/`, Gate 1 test rigor audit, pure SHA-256 test lock, Green production algorithms, Gate 2 code critic swarm).
2. `packaged_service`: Composite service delivery (domain unit tests, Gate 1 audit with Mock Trap operational exemption, static container recipe linting via `hadolint`, container directive containment, prominent chat runbook output).
3. `declarative_infra`: Cloud infrastructure manifests (non-destructive Red baseline, Gate 1 and critic bypass, tiered offline static validation with toolchain pre-flight fast-fail, two-factor semantic directive containment, inline 4-point manifest hygiene audit, interactive staging gate).

---

## Execution Constraints & Architectural Invariants

1. **Pure SHA-256 Test Immutability Lock (`scripts/sdd_egm_test_lock.py`)**:
   * Strictly AFTER Confirmation Gate 1 approval, cryptographic SHA-256 hashes of all test files and static fixtures under the repository's `tests/` directory (`*.py`, `*_test.go`, `*.test.ts`, `*.rs`, `.json`, `.yaml`, `.yml`, `.csv`, `.sql`) are recorded in `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot --test-dir tests --lock-file .test_lock.json`. Test files outside `tests/` (for example Go `*_test.go` or `*.test.ts` files kept beside the source) are not hashed and not protected by the lock; say so at Gate 1 when any target test file is outside `tests/`.
   * `sdd_egm_green_implementer` is strictly write-locked from modifying, editing, deleting, or creating test files under `tests/`.
   * Any hash mismatch, test modification, or unauthorized test creation during Green phase detected by `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify --test-dir tests --lock-file .test_lock.json` triggers immediate rollback (`git checkout HEAD -- <test_dir>` and `git clean -fd <test_dir>`) with exit code 1 (`TAMPERING_DETECTED: modified=[...], deleted=[...], added=[...]`) and terminates the Green phase on Iteration 1 with status `BLOCKED`.
2. **Strict Fix Delegation Invariant**:
   * The root orchestrator MUST NOT directly edit production or test files during triage remediation.
   * The orchestrator MUST strictly delegate test fixes to `sdd_egm_red_implementer` (followed by Gate 1 re-audit, path-scoped commit amendment, and baseline hash update) and production code fixes to `sdd_egm_green_implementer` (followed by test immutability check and native test run).
3. **Bounded Native Execution & 32KB Log Bounding**:
   * All build, compilation, and test commands (`pytest`, `npm test`, `cargo test`, `go test ./...`) are executed with `CI=true` and `PYTHONUNBUFFERED=1` in a bounded loop (max 10 iterations).
   * Console outputs exceeding 32KB are clamped to first 16KB and last 16KB to prevent context saturation.
4. **True Red State & Mandatory Failure Reporting Invariant**:
   * **Mandatory Post-Red Execution Pass**: Immediately after `sdd_egm_red_implementer` completes compiling unit tests and *before* Gate 1 or Green phase, the orchestrator MUST physically execute the test runner via `run_command` on the newly authored test file(s).
   * **True Red Invariant (Zero False-Positive Tests)**: For procedural tracks, the orchestrator MUST verify that the test suite fails (non-zero exit code with assertion failures or unimplemented stubs). If any newly authored test passes *before* production code is implemented, the orchestrator MUST immediately reject the test suite as a **False Positive Red State** and delegate fixes back to `sdd_egm_red_implementer`.
   * **No Silent Failures / Transparent Diagnostic Reporting**: The orchestrator is strictly forbidden from swallowing, hiding, or silently bypassing failed tests at any phase (Red, Green iterations, or final verification). The orchestrator MUST explicitly output in user-visible chat: the exact command executed, failure count, exit code, failing test names, and tracebacks.
5. **Hermetic Scope, Live Eval Verification & Anti-Fabrication Invariant**:
   * `/sdd-egm-spec-apply` executes hermetic offline unit tests and static linters (`Step 4a`) and, unless the engineer chooses to skip live LLM evaluations (`EVAL_PENDING`), executes behavioral evaluation suites (`tests/eval/`) in Step 2 (True Red) and `Step 4b` (True Green) against the System Under Test (SUT).
   * **Mandatory Red & Green Execution Across All Eval Modes (`INV-6`)**: Choosing `EVAL_PENDING` (skipping live LLM evaluation calls) MUST NEVER skip Step 2 (Red Phase), Step 3 (Gate 1), Step 4 (Green Phase), or Step 5 (Gate 2); initial cuts always execute Step 2, Step 3, Step 4, and Step 5 without skipping Red or Green regardless of mode.
   * **Anti-Fabrication of Eval Verification (`INV-4`)**: Verified requirements are marked `### [x] REQ-XXXX: <Title>`. When `eval_pending_requirements > 0` (`eval_status: EVAL_SKIPPED`), verified `unit`, `linter`, and `probe` requirements are marked `### [x] REQ-XXXX: <Title>`, while `Test Tier: eval` requirements MUST remain unchecked `### [ ] REQ-XXXX: <Title>` with `sdd_status: EVAL_PENDING`.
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
    * **Cold-Spawn Fallback Handover**: If `send_message(Recipient=<worker_conversation_id>, Message=...)` fails or the subagent context window is exhausted, cold-spawn a replacement worker via `invoke_subagent(Subagents=[{"TypeName": ..., "Role": ..., "Workspace": "inherit", "Prompt": ...}])` passing a structured **4-Part Handover Context** (`Prior Diff`, `Failed Command`, `Exact Error Trace`, `Prior Hypothesis`).
9. **Path-Scoped Test Commit Amendment & Batch Intake**:
    * **Path-Scoped Test Commit Amendment**: Whenever a test assertion bug is remediated during Step 3.5 or Step 4.5, stage and amend **only** test files into the Red baseline commit via `git add tests/ && git commit --amend --no-edit --no-verify --only -- tests/` before re-sealing `.test_lock.json`, ensuring dirty production files in the working tree are never swept into the test commit.
    * **Batch Questioning**: When intake disambiguation or interactive confirmation is required, use `ask_question(questions=[{"question": ..., "options": [...], "is_multi_select": ...}])`.

---

## Workflow Steps

### Step 1: Ingest & Pre-Flight Toolchain Discovery

1. **Subsystem Validation, Docroot & Plugin-Root Resolution**:
   * Validate `<subsystem_id>` against regex pattern `^[a-zA-Z0-9_-]+$`.
   * Discover `{openspec_root}` at `docs/openspec/` (or fallback `.openspec/`).
   * Resolve `<plugin_root>` dynamically by ascending 3 directory levels from this skill file (`<plugin_root>/skills/sdd-egm-spec-apply/SKILL.md`), falling back to the first existing of `.agents/plugins/sdd-egm`, `~/.gemini/antigravity-cli/plugins/sdd-egm` (`agy plugin install`), or `~/.gemini/config/plugins/sdd-egm`.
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
   * Establish tri-state routing across `in_memory_library`, `packaged_service`, and `declarative_infra`.
   * For `declarative_infra` cuts: If specification parsing extracts zero cloud resource declarations, halt immediately with `SPEC_NO_DECLARATIVE_DIRECTIVES`.
3. **Eval Execution Mode Selection & `EVAL_PENDING` Resume / Promotion Fast-Path**:
   * **Engineer Eval Mode Choice**: When `spec.md` declares one or more `Test Tier: eval` requirements, Step 1 captures the engineer's choice to either **Run Live LLM Evaluations** (default when credentials are available) or **Skip Live LLM Evaluations (`EVAL_PENDING`)**. Regardless of mode, initial cuts (`sdd_status: DRAFT`) always execute Step 2 (Red), Step 3 (Gate 1), Step 4 (Green), and Step 5 (Gate 2) without skipping Red or Green (`INV-6`).
   * **Step 1 `EVAL_PENDING` Resume / Promotion Fast-Path**: When `/sdd-egm-spec-apply <subsystem_id>` is re-invoked on a cut at `sdd_status: EVAL_PENDING` with live evaluations enabled:
     1. **Bypass Stale Lock Cleanup & Verify Test Lock Integrity**: Step 1 MUST bypass pre-flight stale lock cleanup (`sdd_egm_test_lock.py unlock`). Verify `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify --test-dir tests --lock-file .test_lock.json` (`VERIFIED_MATCH`), or snapshot a fresh `.test_lock.json` if superseded by an intervening cut when `git status --porcelain tests/` is empty (requiring Gate 1 re-audit only if `tests/` has uncommitted modifications).
     2. **Offline Sanity Check (`Step 4a`)**: Execute `Step 4a` offline unit tests + static linters asserting `100%` pass.
     3. **Bypass Step 2 True Red Enforcement & Transition to `Step 4b`**: Bypass Step 2 True Red failure enforcement (preventing `False Positive Red State` deadlocks against already-implemented production code) and transition directly to `Step 4b` live evaluation verification (and Step 5 Gate 2 if any repair occurs) before Step 6 promotion to `sdd_status: VERIFIED` (`eval_status: LIVE_VERIFIED`).

---

### Step 2: Red Phase (Test Compilation & Baseline Verification)

#### Track A: Procedural Tracks (`in_memory_library`, `packaged_service`)
1. **Unlock Stale Test Lock & Dispatch Red Implementer Subagent**:
   * Ensure `.test_lock.json` is unlocked before Red compilation: `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`.
   * Spawn `sdd_egm_red_implementer` once via `invoke_subagent(Subagents=[{"TypeName": "sdd_egm_red_implementer", "Role": "Red-Phase Test Compiler", "Workspace": "inherit", "Prompt": ...}])` passing target `spec.md`, `design.md`, requirements, and target test file paths, and record `red_worker_id` (`ConversationId`) for single-spawn reuse across subsequent test repair turns via `send_message(Recipient=red_worker_id, Message=...)`.
2. **Physical Test Execution & True Red Proof**:
   * **Unit Tests**: Physically execute the newly compiled unit test suite directly via the project test runner:
     `pytest <test_file> -v` (or `npm test`, `cargo test`, `go test ./...`).
     Confirm True Red failure (`exit code != 0`). If `0 failed` (`exit code 0`) is returned before production code exists, reject as a `False Positive Red State` and delegate back to `sdd_egm_red_implementer` via `send_message(Recipient=red_worker_id, Message=...)`.
   * **Behavioral Evaluations (`Test Tier: eval`) — When Live Evaluations Are Enabled**:
     Execute each unique `* **Eval Harness:**` suite declared in `spec.md` directly via `<eval_runner_cmd>` against the pre-Green codebase to confirm True Red (`exit code != 0`):
     - Reject exit code `0` before Green implementation as a `False Positive Red State` and delegate back to `sdd_egm_red_implementer` via `send_message(Recipient=red_worker_id, Message=...)`.
     - Delegate harness `SyntaxError` or `ImportError` crashes back to `sdd_egm_red_implementer` via `send_message` so harness defects are fixed before `.test_lock.json` is snapshotted in Step 3.
     - Reject `0 passed` / `SKIPPED` runs (zero live scenarios executed) as environment faults rather than accepting them as True Red.
   * **Behavioral Evaluations (`Test Tier: eval`) — When `EVAL_PENDING` Is Selected**:
     Verify `tests/eval/` syntax and test collection (`py_compile` / `--collect-only` or `--dry-run`) without live API calls before committing the Red baseline.
3. **Red Baseline Git Commit**:
   * Upon True Red verification, commit red-phase test baseline via `git commit --no-verify -m "test: red-phase test baseline for <subsystem_id>"` (e.g. `git add <target_test_files> && git commit --no-verify -m "test: red-phase test baseline for <subsystem_id>"`), preserving user git identity.
4. **Red Phase Diagnostic Report**:
   * Render Red Phase Execution Summary in chat detailing total tests, failing tests, and failure messages.

#### Track B: Declarative Track (`declarative_infra`)
1. **Non-Destructive Red Baseline Evaluation**:
   * Extract target manifest file paths from `* **Target File:** [<path>]` metadata bullets in `spec.md`.
   * Extract checklist of required cloud resource blocks from specification scenarios.
   * Never delete, rename, or truncate existing files.
   * Evaluate disk state:
     - `VERIFIED_ABSENT`: Target manifest files do not exist on disk (greenfield True Red baseline).
     - `VERIFIED_UNSATISFIED_DELTA`: Target manifests exist but lack one or more required cloud resource blocks (brownfield True Red baseline).
     - `NOT_APPLICABLE (PRESERVED_EXISTING)`: Target manifests already contain all required cloud resource blocks as active, functional code.
2. **Emit Declarative Baseline Diagnostic**:
   * Output `RED_PHASE_DECLARATIVE_BASELINE: status=<STATUS>, manifests_found=<count>, missing_directives=<count>`.

---

### Step 3: Gate 1 (Pre-Green Test Rigor Audit & Baseline Snapshot)

#### Track A: Procedural Tracks (`in_memory_library`, `packaged_service`)
1. **Dispatch Gate 1 Test Audit Synthesizer**:
   * Dispatch `sdd_egm_synthesizer_test_audit` via `invoke_subagent(Subagents=[{"TypeName": "sdd_egm_synthesizer_test_audit", "Role": "Gate 1 Test Audit Synthesizer", "Workspace": "inherit", "Prompt": ...}])` passing the 3-field JSON wire payload in the invocation prompt:
     ```json
     {
       "SubsystemId": "<subsystem_id>",
       "SpecFile": "docs/openspec/specs/<subsystem_id>/spec.md",
       "TargetTestFiles": ["<target_test_files>"]
     }
     ```
   * Read the synthesizer's JSON completion envelope: `Status` (`APPROVED` | `CHANGES_REQUESTED`), `ReportPath`, `BlockerCount`, `MajorCount`.
2. **Test Remediation & Path-Scoped Amend Commit (Step 3.5)**:
   * If `Status == "CHANGES_REQUESTED"`, reuse `sdd_egm_red_implementer` by sending the blocking findings via `send_message(Recipient=red_worker_id, Message=...)` (or cold-spawn fallback passing `Prior Diff`, `Failed Command`, `Exact Error Trace`, and `Prior Hypothesis` if `send_message` fails).
   * Stage modified test files and amend only `tests/` in the red baseline commit via path-scoped commit amendment:
     `git add tests/ && git commit --amend --no-edit --no-verify --only -- tests/`
   * Re-verify Gate 1 until `Status == "APPROVED"`.
3. **Present Interactive Confirmation Gate 1 & STOP**:
   * Present interactive options in chat and wait for user response:
     - `1. Proceed to Green Phase (Recommended)`
     - `2. Re-run Test Rigor Audit`
     - `3. Re-compile Tests (Red Phase)`
4. **Test Immutability Snapshot**:
   * Strictly AFTER Confirmation Gate 1 approval, run `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot --test-dir tests --lock-file .test_lock.json`.
   * Verifies git working tree cleanliness (`git status --porcelain tests`); aborts with exit code 1 (`GIT_BASELINE_UNCOMMITTED`) if uncommitted changes exist.
   * Records `.test_lock.json` manifest with SHA-256 digests.

#### Track B: Declarative Track (`declarative_infra`)
* Gate 1, Confirmation Gate 1, and test locking are bypassed.

---

### Step 4: Green Phase (Production Code Implementation & Verification)

#### Track A: Procedural Tracks (`in_memory_library`, `packaged_service`)
1. **Dispatch Green Implementer (Single-Spawn Reuse)**:
   * Spawn `sdd_egm_green_implementer` once via `invoke_subagent(Subagents=[{"TypeName": "sdd_egm_green_implementer", "Role": "Green-Phase Production Implementer", "Workspace": "inherit", "Prompt": ...}])` passing target source files, read-only test paths, `spec.md`, and `design.md`, and store `green_worker_id` (`ConversationId`).
   * Across all subsequent Green phase repair iterations, reuse `green_worker_id` via `send_message(Recipient=green_worker_id, Message=...)` rather than re-spawning fresh subagents (using the 4-part cold-spawn fallback handover `Prior Diff`, `Failed Command`, `Exact Error Trace`, `Prior Hypothesis` only if `send_message` fails or context is exhausted).
2. **Orchestrator Impasse, Broken-Test Amendment (Step 4.5) & Tampering Interception**:
   * If `IMPASSE_BROKEN_TEST` is received (whether from a unit test or an evaluation harness bug):
     - When a genuine test or eval harness bug is confirmed during Step 4.5 remediation, unlock `.test_lock.json` (`python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`), reuse `sdd_egm_red_implementer` via `send_message(Recipient=red_worker_id, Message=...)` to fix the test or `tests/eval/` harness, re-run Gate 1 audit, stage and amend only test files via `git add tests/ && git commit --amend --no-edit --no-verify --only -- tests/` so dirty production files are never swept into the Red test commit, and re-seal `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot --test-dir tests --lock-file .test_lock.json`.
     - If the impasse cannot be resolved or represents a terminal test failure, immediately terminate the Green phase repair loop on the current iteration without retrying, print diagnostic in chat, and halt with status `BLOCKED`.
   * Run `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify --test-dir tests --lock-file .test_lock.json`.
   * If tampering detected (exit code 1): the script has already restored `tests/` (`git checkout HEAD` + `git clean`), so run no manual rollback commands; if it reports `GIT_ROLLBACK_FAILED`, list the affected test files for the engineer to restore. The orchestrator terminates Green phase on Iteration 1 with terminal status `BLOCKED`.
3. **Step 4a (Fast Offline Inner Loop: Native Unit Tests & Static Linter Gate)**:
   * Iterate offline unit tests and static linters until `100%` pass while verifying `.test_lock.json` on each iteration:
   * Run native unit tests directly:
     `pytest -q --tb=short` (or `npm test`, `cargo test`, `go test ./...`) with `CI=true` (max 10 iterations).
   * **Step 4a Post-Green Pre-Critic Static Linter Gate**:
     Requirements marked with `* **Test Tier:** linter` and code hygiene are verified through the static linter gate. Discover project-configured static linters via config-presence checks:
     * Python: Detects `pyproject.toml` with `[tool.ruff]` or `ruff.toml` -> `ruff check <files>`. Detects `pyproject.toml` with `[tool.mypy]` or `mypy.ini` -> `mypy <files>`.
     * Rust: Detects `Cargo.toml` -> `cargo clippy`.
     * Node: Detects `eslint.config.*` or `.eslintrc*` -> `eslint <files>`.
     Scope target files strictly to the union of modified tracked files (`git diff --name-only HEAD`) and untracked files (`git ls-files --others --exclude-standard`), filtered by `Path.is_file()` and tool language extensions (`.py`, `.rs`, `.ts`, `.js`).
     Execute discovered linters directly (`<linter> [files...]`).
     For crate-scoped tools (`cargo clippy`), execute without file arguments once target filtering confirms at least one `.rs` file was modified.
     If a discovered toolchain is not installed (spawn exits 127), emit `[LINTER_SKIPPED: <tool> not installed]` and proceed with exit code 0.
     If no matching files exist for a tool, emit `[LINTER_SKIPPED: no matching files]` and proceed with exit code 0.
     If an installed tool emits lint/type violations (non-zero exit code), return control to `sdd_egm_green_implementer` via `send_message(Recipient=green_worker_id, Message=...)`.
   * For `packaged_service`: after unit tests pass 100%, execute `hadolint <target_recipe_path>` directly asserting exit code 0 and container directive containment (non-root `USER`, port, `ENTRYPOINT`), and report the results in chat. If `hadolint` is missing on Iteration 1 (exit 127/126, `FileNotFoundError`), trip circuit breaker with `HOST_TOOLCHAIN_MISSING`.
4. **Step 4b (True Green Live Eval Verification — When Live Evaluations Are Enabled)**:
   * Once `Step 4a` offline unit tests and static linters pass `100%`, execute each unique `* **Eval Harness:**` suite declared in `spec.md` directly via `<eval_runner_cmd>` asserting True Green (`exit code == 0`):
     - **Step 4b Failure & Regression-Guarded Repair Loop (`INV-5`)**: On any `Step 4b` scenario failure, output the failing scenario ID, assertion traceback or judge rubric output, and command in chat; delegate production prompt or code repair to `sdd_egm_green_implementer` via `send_message(Recipient=green_worker_id, Message=...)`; and re-verify `.test_lock.json`, `Step 4a` offline unit tests, and `Step 4a` static linters (`100%` pass) before re-running live evaluations.
     - **Infrastructure & Zero-Skip Fault Handling**: Treat `0 passed` / `SKIPPED` runs and transient API/auth faults (`401/403`, `429`, `5xx`, timeouts) as infrastructure/environment faults rather than True Green or delegated prompt repairs.
     - **Eval Harness Bug (`Step 4.5`)**: Route genuine eval harness bugs (`IMPASSE_BROKEN_TEST`) through Step 4.5 above.
     - Upon `Step 4b` `exit code == 0`, record `eval_status: LIVE_VERIFIED` (`eval_pending_requirements: 0`). When `EVAL_PENDING` was selected by the engineer in Step 1, record `eval_status: EVAL_SKIPPED` (`eval_pending_requirements: <count>`). When zero `Test Tier: eval` requirements exist in `spec.md`, record `eval_status: NOT_APPLICABLE`.
5. **Confirmation Gate 2 & STOP**:
   * Present interactive options in chat:
     - `1. Proceed to Code Critic Swarm (Recommended)`
     - `2. Re-run Native Tests`
     - `3. Refine Production Implementation (Green Phase)`

#### Track B: Declarative Track (`declarative_infra`)
1. **Manifest Authoring**:
   * If `red_phase_status` is `NOT_APPLICABLE (PRESERVED_EXISTING)` and not in Option 2 remediation, manifest authoring is bypassed to protect custom configurations.
   * If entering from Step 6 Option 2 (`operational_status: REMEDIATION_PENDING`), bypass guard is explicitly overridden, allowing targeted adjustments.
   * If `red_phase_status` is `VERIFIED_UNSATISFIED_DELTA`, `sdd_egm_green_implementer` performs additive non-destructive delta merging preserving existing resource blocks.
   * Otherwise `sdd_egm_green_implementer` authors manifests (`main.tf`, `variables.tf`, `outputs.tf`).
2. **Pre-Flight Toolchain Probing & Tiered Static Validation**:
   * Scope commands to `<manifest_dir>`.
   * On Iteration 1: intercept missing `terraform` binary (exit 127/126, spawn error) and halt immediately with `HOST_TOOLCHAIN_MISSING`.
   * Tier 1 (Mandatory): `terraform fmt -check`. If exit code 3 (unformatted files), immediately execute `terraform fmt` in-place, verify exit code 0, and proceed without repair loops.
   * Tier 2 (Optional): `tflint --offline`. If `tflint` missing, gracefully bypass Tier 2 without tripping `HOST_TOOLCHAIN_MISSING`.
   * Tier 3 (Conditional): `terraform validate` (run strictly if `.terraform/` exists). If uninitialized providers detected (`Validation requires initialized providers`), autonomously degrade to Tier 1 (`terraform fmt -check`) and report `Status: PROVIDER_DEFERRED` in chat without halting.
3. **Two-Factor Semantic Directive Containment**:
   * Verify static validation exit code 0.
   * Inspect manifest: physically verify all specification cloud resource blocks are present as active, functional code. Empty manifests or commented stubs fail with `SEMANTIC_DIRECTIVE_MISSING: <missing_resources>`.
4. **Gate Bypass**:
   * Confirmation Gate 2 is bypassed for `declarative_infra`, flowing directly to Step 5.

---

### Step 5: Gate 2 (Post-Green Quality Critic Swarm & Inline Hygiene)

#### Track A: Pure Procedural (`in_memory_library`)
1. **Dispatch Synthesizer Critic Swarm & Asymmetric Repair Scoping**:
   * On Iteration 1: Dispatch `sdd_egm_synthesizer_code_critic` via `invoke_subagent(Subagents=[{"TypeName": "sdd_egm_synthesizer_code_critic", "Role": "Gate 2 Code Critic Synthesizer", "Workspace": "inherit", "Prompt": ...}])` with `SubsystemId: <subsystem_id>`, `TargetArtifact: {openspec_root}/specs/<subsystem_id>/code_critic_report.md`, `TargetProductionFiles` (active production files), full `TargetTestFiles`, `ModifiedTestFiles: []`, and `Iteration: 1`.
   * On Iteration >= 2 (Repair Iteration), dispatch a fresh `sdd_egm_synthesizer_code_critic` with the same `SubsystemId` and `TargetArtifact`, and:
     - Compute repair delta via `git diff --name-only HEAD~1` (or uncommitted diffs).
     - Scope `TargetProductionFiles` strictly to production files modified in the repair delta.
     - Populate `ModifiedTestFiles` with test files modified during the repair delta.
     - Preserve full `TargetTestFiles` context to maintain broader regression assertions.
   * `sdd_egm_synthesizer_code_critic` coordinates the 5-lens code critic swarm via batch wave dispatch and emits `code_critic_report.md`.
2. **Executive Triage Menu**:
   * Present 3-option triage menu:
     - `Option 1: Fast Path`
     - `Option 2: Focused Walkthrough (Recommended)`
     - `Option 3: Detailed Walkthrough`
3. **Strict Fix Delegation Invariant (Single-Spawn Reuse & Regression Guard)**:
   * Test fixes: unlock `.test_lock.json` (`python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`) -> reuse `sdd_egm_red_implementer` via `send_message(Recipient=red_worker_id, Message=...)` -> Gate 1 re-audit -> path-scoped amend baseline commit (`git add tests/ && git commit --amend --no-edit --no-verify --only -- tests/`) -> re-freeze `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" snapshot --test-dir tests --lock-file .test_lock.json` -> delegate production alignment to `sdd_egm_green_implementer` via `send_message(Recipient=green_worker_id, Message=...)`.
   * Production fixes (`INV-5`): reuse `sdd_egm_green_implementer` via `send_message(Recipient=green_worker_id, Message=...)` -> re-verify `.test_lock.json` (`python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" verify --test-dir tests --lock-file .test_lock.json`) -> re-run `Step 4a` offline unit tests and static linters (`100%` pass) -> (when live evaluations are enabled) re-run `Step 4b` live evaluations (`exit code == 0`).
4. **Confirmation Gate 3 & STOP**:
   * Present options: `1. Proceed to Finalization (Recommended)`, `2. Re-run Code Critic Swarm`, `3. Re-run Native Tests`.

#### Track B: Packaged Service (`packaged_service`)
1. **Domain Critic Swarm & Container Hygiene**:
   * Dispatch domain code critics with Mock Trap operational exemption for external cloud APIs, applying asymmetric repair scoping on Iteration >= 2.
   * Orchestrator performs active inline 4-point container recipe hygiene audit:
     - Point 1: Non-root `USER` directive.
     - Point 2: Immutable base image version tag (rejecting mutable `:latest`).
     - Point 3: Zero plaintext secrets in `ARG` or `ENV`.
     - Point 4: Declared `EXPOSE` port and functional `ENTRYPOINT` or `CMD`.
   * Report container recipe hygiene results in chat.
2. **Executive Triage & Confirmation Gate 3**:
   * Follow triage protocol and halt at Confirmation Gate 3.

#### Track C: Declarative Track (`declarative_infra`)
1. **Critic Bypass & Inline 4-Point Manifest Hygiene Audit**:
   * Procedural code critics (`sdd_egm_synthesizer_code_critic`) and Confirmation Gate 3 are bypassed on `declarative_infra` cuts.
   * Orchestrator conducts active inline 4-point manifest hygiene audit:
     - Point 1 (Zero Plaintext Secrets): Scan for hardcoded API keys, tokens, or credentials.
     - Point 2 (Least-Privilege IAM): Verify IAM roles avoid wildcard administrative grants (`roles/owner`, `*`).
     - Point 3 (Network Perimeters): Verify explicit network boundaries, VPC perimeters, or authorized CIDR blocks.
     - Point 4 (Deterministic Resource Tags): Verify standard environment metadata tags.
   * Report findings in chat as advisory results.

---

### Step 6: Finalization & Interactive Staging Gate

#### Shared Finalization Sequence (Executed Upon Verification)
1. **Specification Checkbox & Status Finalization (`INV-4`)**:
   * When `eval_pending_requirements == 0` (`eval_status: LIVE_VERIFIED` or `eval_status: NOT_APPLICABLE`): mark all completed requirements in `{openspec_root}/specs/<subsystem_id>/spec.md` as `### [x] REQ-XXXX: <Title>`, and promote `spec.md` frontmatter to `sdd_status: VERIFIED`.
   * When `eval_pending_requirements > 0` (`eval_status: EVAL_SKIPPED`): mark verified `unit`, `linter`, and `probe` requirements as `### [x] REQ-XXXX: <Title>`, leave `Test Tier: eval` requirements unchecked `### [ ] REQ-XXXX: <Title>` in `spec.md`, set `spec.md` frontmatter strictly to `sdd_status: EVAL_PENDING`, and output the copy-pasteable live evaluation command in chat.
2. Retain `{openspec_root}/specs/<subsystem_id>/code_critic_report.md` on disk as an immutable milestone artifact (do NOT delete).
3. **Conditional `.test_lock.json` Retention & Unlock**:
   * When `eval_pending_requirements == 0`: unlock and remove `.test_lock.json` via `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json` (on Procedural tracks).
   * When `eval_pending_requirements > 0` (`sdd_status: EVAL_PENDING`): retain `.test_lock.json` on disk without unlocking or removing it so the Step 1 `EVAL_PENDING` Resume / Promotion Fast-Path can verify `VERIFIED_MATCH`.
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
