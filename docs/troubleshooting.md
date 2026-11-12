# Troubleshooting & Recovery Guide

Fast recovery steps organized by exact error token, symptom, or workspace state.

> [!TIP]
> Run `/sdd-egm-guide doctor` at any time to check `docs/openspec/` for broken Markdown links, orphaned cut directories, or dependency cycles.

---

## 1. `/sdd-egm-spec-apply` Halts & Test-Lock Recovery

### `HOST_TOOLCHAIN_MISSING` (`hadolint`, `terraform`, or `tofu` not found)
* **Why it happened**: Step 1 Pre-Flight checks required host binaries before running subagents:
  * `packaged_service` cuts targeting a `Dockerfile` or `Containerfile` require **`hadolint`** to statically lint container recipes.
  * `declarative_infra` cuts targeting `*.tf` or `*.tofu` manifests require **`terraform`** or **`tofu`** (`OpenTofu`) to format and validate IaC manifests.
* **Fix**:
  1. Install the binary (`brew install hadolint` / `apt-get install hadolint` or install `terraform` / `tofu`) and re-run `/sdd-egm-spec-apply <cut>`.
  2. **Or**, if your cut is pure application/domain code without a container `Dockerfile`, change `sdd_cut_archetype` in `design.md` and `spec.md` to `in_memory_library` (which needs no `hadolint` binary).

---

### `TAMPERING_DETECTED` / Status `BLOCKED` During Green Phase
* **Why it happened**: During the Green phase, `sdd_egm_green_implementer` modified, deleted, or created a file inside the locked test scope.
* **What already happened automatically**:
  * `sdd_egm_test_lock.py verify` **already restored** your locked test files from `.test_lock.json.backup/`.
  * Every modified or newly added file was saved (not deleted) under `.test_lock_quarantine/<timestamp>/` so you can inspect what the coder tried to change.
* **Fix**:
  1. Inspect `.test_lock_quarantine/` if you want to see whether the test itself had a genuine bug.
  2. Delete `.test_lock_quarantine/` once inspected, and re-run `/sdd-egm-spec-apply <cut>`. (If a test assertion actually contradicts `spec.md`, `sdd_egm_green_implementer` should report `IMPASSE_BROKEN_TEST` rather than editing tests directly.)

---

### Leftover `.test_lock.json` and `.test_lock.json.backup/` in Workspace
* **Check `spec.md` line 1–10 frontmatter BEFORE deleting**:
  * **If `sdd_status: EVAL_PENDING`**: **Keep `.test_lock.json` and `.test_lock.json.backup/`!** They are retained intentionally so that when you re-run `/sdd-egm-spec-apply <cut>` with live API credentials, Step 1 verifies `TEST_LOCK_VERIFIED` and jumps straight to `Step 4b` live evaluations without re-running Red and Green.
  * **If `sdd_status: DRAFT` or `VERIFIED` (left over from an interrupted session)**: Unlock cleanly via:
    ```bash
    python3 ~/.gemini/config/plugins/sdd-egm/scripts/sdd_egm_test_lock.py unlock --lock-file .test_lock.json
    ```
    *(Or simply start a fresh `/sdd-egm-spec-apply <cut>` run on a `DRAFT` cut—Step 1 unlocks stale locks automatically.)*

---

### `INVALID_BACKUP_DIR: ... is inside the locked test directory` or `EMPTY_TEST_LOCK`
* **Why it happened**:
  * `INVALID_BACKUP_DIR`: Co-located tests were locked with `--test-dir .` while `--lock-file .test_lock.json` was also at `.`, placing `.test_lock.json.backup/` inside the locked directory.
  * `EMPTY_TEST_LOCK`: No test files matched `--test-dir` / `--test-glob` (or tests live alongside source in `src/` / `pkg/` instead of `tests/`).
* **Fix**: Scope `--test-dir` to the package subdirectory (`--test-dir src --test-glob '*.test.ts'` or `--test-dir internal --test-glob '*_test.go'`) while keeping `--lock-file .test_lock.json` at the workspace root.

---

### `IMPASSE_BROKEN_TEST` or `EXECUTION_FAILURE` After 3 Green Iterations
* **`IMPASSE_BROKEN_TEST`**: The coder found a test assertion that contradicts `spec.md`. Step 4.5 automatically unlocks `.test_lock.json`, delegates the test fix to `sdd_egm_red_implementer`, re-runs the 3-reviewer Test Audit, amends only the test files, and re-locks before resuming Green.
* **`EXECUTION_FAILURE` (3 consecutive iterations with no progress)**: Usually caused by a missing project dependency, virtualenv/PATH mismatch, or an unclear requirement in `spec.md`. Run the failing test command printed in chat manually to check your local test environment, then re-run `/sdd-egm-spec-apply <cut>`.

---

## 2. Drafting, Review & Linter Halts

### `DESIGN_NOT_FOUND` or `MissingDesignArtifactError` (Only `.design_draft.md` Exists)
* **Why it happened**: `/sdd-egm-draft-and-discuss <cut>` wrote `.design_draft.md`, but Stage 3 promotion to canonical `design.md` was not yet approved.
* **Fix**: Run `/sdd-egm-draft-and-discuss <cut>`, ask to resume from `.design_draft.md`, and reply **`Approved`** at Stage 3 to promote `.design_draft.md` to `design.md`.

---

### Stage Draft Didn't Advance When I Replied
* **Why it happened**: During Stage 1–3 approvals in `brainstorm` and `draft-and-discuss`, **any question, qualifier, or comment is treated as a revision request** on the current stage rather than approval.
* **Fix**: Once satisfied with the displayed stage draft, reply explicitly with **`Approved`** in plain chat.

---

### `CONCORDANCE_ERROR` (`sdd_egm_concordance_lint.py` Exit Code 1)
* **Common causes**:
  1. Manual edits to `concepts_brief.md` Section 5 changed a heading away from exact backtick format (``### Cut: `<slug>` ``) or renamed a `[DEFERRED_TO_CUT: <slug>]` target that doesn't exist in Section 5.
  2. `spec.md` has non-sequential `REQ-XXXX` IDs, a broken relative Markdown link, or a `Test Tier: eval` requirement missing `* **Eval Harness:**` or `* **Grading Method:**`.
* **Fix**: Run `/sdd-egm-guide doctor` (or `python3 ~/.gemini/config/plugins/sdd-egm/scripts/sdd_egm_concordance_lint.py --target <file>`) to print the exact line and rule violation, fix the heading/link, and re-run.

---

### `SECONDARY_DECISION_REQUIRED` During Review Triage
* **Why it happened**: `sdd_egm_remediator_concept` or `sdd_egm_remediator_design` validates your triage choices in memory before touching disk and halts with zero edits if accepted fixes:
  * Introduce a circular dependency in the cut DAG,
  * Mutate a cut already marked `Status: Completed`, or
  * Create contradictory interface contracts across sections.
* **Fix**: Adjust one of the conflicting finding dispositions in chat. *(In `/sdd-egm-review`, if an apparent contract conflict is intentional, you can explicitly pass `[OVERRIDE_CONTRADICTION]`.)*

---

### `🔴 Blocker: SOTA Literature Research Unfulfilled` (`sdd_egm_gb_algorithm`)
* **Why it happened**: Outbound `search_web` was unavailable or blocked in your network during `/sdd-egm-concept-review`.
* **Fix**: During triage, reply **`Reject`** on that finding with rationale *"Offline/restricted network environment; algorithm choice validated internally."* The remediator logs the decision in Section 4 of `concepts_brief.md` and allows hardening to proceed.

---

## 3. `/sdd-egm-audit` Questions

### `🔴 Blocker: NO_TEST_FILES_GENERATED` When Auditing Existing Code
* **Why it happened**: By default `/sdd-egm-audit` runs `--scope all` (both Test Rigor and Code Critic swarms) and flags executable code that has zero tests.
* **Fix**: When auditing a prototype or code-only directory before tests exist, pass `--scope code`:
  ```bash
  /sdd-egm-audit src/ --scope code
  ```

### `UNSUPPORTED_VCS` When Running `/sdd-egm-audit --diff`
* **Why it happened**: `--diff` supports `git`, Mercurial (`hg`), and Jujutsu (`jj`). Plain non-VCS folders have no base revision to diff against.
* **Fix**: Run whole-folder mode scoped to your target path instead: `/sdd-egm-audit <target_path>`.

---

## 4. Resuming an Interrupted Chat Session

SDD-EGM persists state to disk at every stage so closing a window never loses work:
* **Interrupted during `brainstorm`**: Re-run `/sdd-egm-brainstorm`—Existing State Preflight detects `.concepts_brief_draft.md` and offers to resume from your last completed stage.
* **Interrupted during `draft-and-discuss`**: Re-run `/sdd-egm-draft-and-discuss <cut>`—it detects `.design_draft.md` and resumes.
* **Unsure which cuts are drafted, spec'd, or applied**: Run `/sdd-egm-guide` for a live status table across all cuts.
