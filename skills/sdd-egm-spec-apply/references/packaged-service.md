# `/sdd-egm-spec-apply` Reference: Packaged Service (`packaged_service`)

## Step 1: Pre-Flight Toolchain Check
* Verify `command -v hadolint` succeeds during Step 1 pre-flight before dispatching any Red or Green subagents or creating baseline commits. If `hadolint` is missing (exit 127/126), halt immediately with `HOST_TOOLCHAIN_MISSING`.

## Step 2: Red Phase (Test Compilation & Baseline Verification)
1. **Unlock Stale Test Lock & Dispatch Red Implementer Subagent**:
   * Ensure `.test_lock.json` is unlocked before Red compilation: `python3 "<plugin_root>/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`.
   * Spawn `sdd_egm_red_implementer` once via `invoke_subagent` (Rule 8 format) passing target `spec.md`, `design.md`, requirements, and target test file paths, and record `red_worker_id` (`ConversationId`) for single-spawn reuse across subsequent test repair turns via `send_message(Recipient=red_worker_id, Message=...)`.
2. **Physical Test Execution & True Red Proof**:
   * **Unit Tests**: Physically execute the newly compiled unit test suite directly via the project test runner:
     `pytest <test_file> -v` (or `npm test`, `cargo test`, `go test ./...`).
     Confirm True Red failure (`exit code != 0` on the net-new/delta requirement assertions; pre-existing baseline or preservation tests in a modified test file may pass). If `0 failed` (`exit code 0`) is returned or a net-new capability test passes before production code exists, reject as a `False Positive Red State` and delegate back to `sdd_egm_red_implementer` via `send_message(Recipient=red_worker_id, Message=...)`.
   * **Behavioral Evaluations (`Test Tier: eval`) — When Live Evaluations Are Enabled**:
     Execute each unique `* **Eval Harness:**` suite declared in `spec.md` directly via `<eval_runner_cmd>` against the pre-Green codebase to confirm True Red (`exit code != 0`):
     - Reject exit code `0` before Green implementation as a `False Positive Red State` and delegate back to `sdd_egm_red_implementer` via `send_message(Recipient=red_worker_id, Message=...)`.
     - Delegate harness `SyntaxError` or `ImportError` crashes back to `sdd_egm_red_implementer` via `send_message` so harness defects are fixed before `.test_lock.json` is snapshotted in Step 3.
     - Reject `0 passed` / `SKIPPED` runs (zero live scenarios executed) as environment faults rather than accepting them as True Red.
   * **Behavioral Evaluations (`Test Tier: eval`) — When `EVAL_PENDING` Is Selected**:
     Verify `tests/eval/` syntax and test collection (`py_compile` / `--collect-only` or `--dry-run`) without live API calls before committing the Red baseline.
3. **Red Baseline VCS Commit (Optional by VCS)**:
   * Upon True Red verification, record the red-phase test baseline in the active workspace VCS while preserving user identity (`git`: `git add <target_test_files> && git commit --no-verify -m "test: red-phase test baseline for <subsystem_id>"`; `hg`: `hg commit <target_test_files> -m "test: red-phase test baseline for <subsystem_id>"`; `jj`: `jj commit <target_test_files> -m "test: red-phase test baseline for <subsystem_id>"`; `none`: skip VCS commit—`.test_lock.json.backup/` serves as the baseline).
4. **Red Phase Diagnostic Report**:
   * Render Red Phase Execution Summary in chat detailing total tests, failing tests, and failure messages.

## Step 3: Pre-Green Test Rigor Audit & Remediation
1. **Dispatch Test Audit Swarm Synthesizer**:
   * Dispatch `sdd_egm_synthesizer_test_audit` via `invoke_subagent` (Rule 8 format) passing the 3-field JSON wire payload in the invocation prompt:
     ```json
     {
       "SubsystemId": "<subsystem_id>",
       "SpecFile": "{openspec_root}/specs/<subsystem_id>/spec.md",
       "TargetTestFiles": ["<target_test_files>"]
     }
     ```
   * Read the synthesizer's JSON completion envelope: `Status` (`APPROVED` | `CHANGES_REQUESTED`), `ReportPath`, `BlockerCount`, `MajorCount`.
2. **Test Remediation & Path-Scoped Amend Commit (Step 3.5)**:
   * If `Status == "CHANGES_REQUESTED"`, reuse `sdd_egm_red_implementer` by sending the blocking findings via `send_message(Recipient=red_worker_id, Message=...)`.
   * Stage and amend only `<target_test_files>` in the Red baseline commit (Rule 9).
   * Re-run the Test Audit Swarm until `Status == "APPROVED"`.
   * Then return to `SKILL.md` Step 3 Track A to present Confirmation 1 and snapshot `.test_lock.json`.

## Step 4: Green Phase (Production Code Implementation & Verification)
1. **Dispatch Green Implementer (Single-Spawn Reuse)**:
   * Spawn `sdd_egm_green_implementer` once via `invoke_subagent` (Rule 8 format) passing target source files, read-only test paths, `<plugin_root>`, `<lock_args>` (Rule 1), `spec.md`, and `design.md`, and store `green_worker_id` (`ConversationId`) for single-spawn reuse via `send_message` across repair iterations (Rule 8).
2. **Orchestrator Impasse, Broken-Test Amendment (Step 4.5) & Tampering Interception**:
   * Follow `SKILL.md` Step 4 Track A.2 on every iteration (`IMPASSE_BROKEN_TEST` handling and `sdd_egm_test_lock.py verify`).
3. **Step 4a (Fast Offline Inner Loop: Native Unit Tests, Static Linters & `hadolint`)**:
   * Iterate offline unit tests and static linters until `100%` pass while verifying `.test_lock.json` on each iteration:
   * Run native unit tests directly:
     `pytest -q --tb=short` (or `npm test`, `cargo test`, `go test ./...`) with `CI=true` (max 10 iterations).
   * **Step 4a Post-Green Pre-Critic Static Linters**:
     Requirements marked with `* **Test Tier:** linter` and code hygiene are verified through the static linters. Discover project-configured static linters via config-presence checks:
     * Python: Detects `pyproject.toml` with `[tool.ruff]` or `ruff.toml` -> `ruff check <files>`. Detects `pyproject.toml` with `[tool.mypy]` or `mypy.ini` -> `mypy <files>`.
     * Rust: Detects `Cargo.toml` -> `cargo clippy`.
     * Node: Detects `eslint.config.*` or `.eslintrc*` -> `eslint <files>`.
     Scope target files to modified and untracked files in the active VCS (`git`: union of `git diff --name-only HEAD` and `git ls-files --others --exclude-standard`; `hg`: `hg status --modified --added --unknown --no-status`; `jj`: `jj diff --name-only`; `none`: active `<target_production_files>` and `<target_test_files>`), filtered by `Path.is_file()` and tool language extensions (`.py`, `.rs`, `.ts`, `.js`).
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
   * Then return to `SKILL.md` Step 4 Track A.3 to present Confirmation 2.

## Step 5: Post-Green Code Critic Swarm & Container Hygiene
1. **Domain Critic Swarm & Asymmetric Repair Scoping**:
   * On Iteration 1: Dispatch `sdd_egm_synthesizer_code_critic` via `invoke_subagent` (Rule 8 format) with Mock Trap operational exemption for external cloud APIs, `SubsystemId: <subsystem_id>`, `TargetArtifact: {openspec_root}/specs/<subsystem_id>/code_critic_report.md`, `TargetProductionFiles` (active production files), full `TargetTestFiles`, `ModifiedTestFiles: []`, and `Iteration: 1`.
   * On Iteration >= 2 (Repair Iteration), dispatch a fresh `sdd_egm_synthesizer_code_critic` with the same `SubsystemId`, `TargetArtifact`, and Mock Trap operational exemption, and:
     - Compute repair delta from the files modified during the repair turn (or via VCS diff against the Red baseline commit in `git`, `hg`, or `jj`).
     - Scope `TargetProductionFiles` to production files modified in the repair delta.
     - Populate `ModifiedTestFiles` with test files modified during the repair delta.
     - Preserve full `TargetTestFiles` context to maintain broader regression assertions.
   * `sdd_egm_synthesizer_code_critic` coordinates the 6-lens code critic swarm via batch wave dispatch and emits `code_critic_report.md`.
2. **Inline 4-Point Container Recipe Hygiene Audit**:
   * Orchestrator performs active inline 4-point container recipe hygiene audit:
     - Point 1: Non-root `USER` directive.
     - Point 2: Immutable base image version tag (rejecting mutable `:latest`).
     - Point 3: Zero plaintext secrets in `ARG` or `ENV`.
     - Point 4: Declared `EXPOSE` port and functional `ENTRYPOINT` or `CMD`.
   * Report container recipe hygiene results in chat.
   * Then return to `SKILL.md` Step 5 Track A & B for the Executive Triage Menu, Strict Fix Delegation, and Confirmation 3.
