# Developer Workflows: Entry Points, VCS, Languages & AI Evals

Operational guide for software engineers integrating **SDD-EGM** into day-to-day greenfield and brownfield development across Python, TypeScript/Node, Go, Rust, containers, and Terraform/OpenTofu.

* **Quick flag lookup**: [**Command Cheatsheet**](cheatsheet.md) · **27 Reviewer Rubrics & Schemas**: [**Technical Reference (`DEVELOPER_GUIDE.md`)**](DEVELOPER_GUIDE.md) · **Errors & Halts**: [**Troubleshooting**](troubleshooting.md)

---

## 1. Entry-Point Decision Matrix ("What Command Should I Run?")

You do **not** need to run all 6 lifecycle steps for every change. Pick the lightest entry point that matches the job:

| Engineering Task | Start Here | Steps Skipped |
| :--- | :--- | :--- |
| **Pre-PR check on uncommitted changes** (`git`, `hg`, or `jj`) | `/sdd-egm-audit --diff` | All spec/design ceremony; writes nothing into the repo |
| **Audit an existing package or ask a targeted risk question** | `/sdd-egm-audit src/auth --focus "check token expiry races"` | All spec/design ceremony |
| **Stress-test an existing RFC or `/plan` Markdown file** | `/sdd-egm-review plans/auth_refactor.md` | `brainstorm`, `concept-review`, `draft-and-discuss` |
| **Fast single-component feature or bugfix (TDD, low ceremony)** | `/sdd-egm-draft-and-discuss "<feature>"` $\rightarrow$ `/sdd-egm-spec <cut>` $\rightarrow$ `/sdd-egm-spec-apply <cut>` | `brainstorm`, `concept-review`, `review` |
| **Production-hardened single component** | `/sdd-egm-draft-and-discuss "<feature>"` $\rightarrow$ `/sdd-egm-review <cut>` $\rightarrow$ `/sdd-egm-spec <cut>` $\rightarrow$ `/sdd-egm-spec-apply <cut>` | `brainstorm`, `concept-review` |
| **Add a new slice to an existing `concepts_brief.md`** | `/sdd-egm-draft-and-discuss "<new slice>"` *(do **not** re-run `brainstorm`, which replaces the brief)* | `brainstorm`, `concept-review` |
| **Greenfield multi-component / multi-service system** | `/sdd-egm-brainstorm "<idea>"` $\rightarrow$ `/sdd-egm-concept-review` $\rightarrow$ per-cut cycle | None |

### Three Automatic Modes in `/sdd-egm-draft-and-discuss`

![Three entry points into /sdd-egm-draft-and-discuss](assets/diagrams/draft-entry-points.png)

---

## 2. Choosing the Right Delivery Archetype per Cut

Every cut declares one of three archetypes (`sdd_cut_archetype`). **Default to `in_memory_library` for 80%+ of cuts**—even inside a web service or cloud system, keep domain logic, parsers, storage adapters, and AI workflows in `in_memory_library` cuts, and reserve `packaged_service` solely for the thin HTTP/gRPC/daemon entrypoint cut:

| Behavior | `in_memory_library` | `packaged_service` | `declarative_infra` |
| :--- | :--- | :--- | :--- |
| **Required host binaries (Step 1 pre-flight)** | Language test runner only (`pytest`, `go test`, `npm test`, `cargo test`) | Test runner **+ `hadolint`** when `spec.md` targets a `Dockerfile`/`Containerfile` | **`terraform` or `tofu`** when `spec.md` targets `*.tf`/`*.tofu` (`tflint` optional) |
| **Operability / Packaging reviewers** | **Auto-pass** (`sdd_egm_gr_operability`, `sdd_egm_gb_packaging`) | Enforces `SIGTERM` graceful drain, separate `/healthz` & `/readyz`, non-root `USER`, pinned image tags, zero `ARG`/`ENV` secrets | Enforces stateless compute, managed state, least-privilege IAM, network perimeters, resource tags |
| **Red-Green TDD & `.test_lock.json`** | Full Red $\rightarrow$ Test Audit $\rightarrow$ SHA-256 Lock $\rightarrow$ Green $\rightarrow$ Code Critic | Full Red-Green TDD + `hadolint <Dockerfile>` + 4-point container hygiene check | Static manifest delta check + `terraform`/`tofu fmt` & `validate` + 4-point IAM/secret/network check (bypasses unit test lock) |
| **Approval checkpoints in `spec-apply`** | 3 stops (Approve Tests, Accept Code, Finalize) | 3 stops + prints local container runbook | 1 stop at Step 6 (`Staging Verified` / `Terminal Remediation` / `Defer to CI/CD`) |

---

## 3. Version Control (`git`, `hg`, `jj`, or None) & Filesystem Lifecycle

`/sdd-egm-spec-apply` works across **Jujutsu (`jj`)**, **`git`**, **Mercurial (`hg`)**, and **plain directories without VCS**:

1. **Step 1 (Pre-Flight)**: Checks `.jj` before `.git` (so colocated Jujutsu repos use `jj`), then `.hg`, else `none`. On a fresh `DRAFT` cut, clears any leftover `.test_lock.json`.
2. **Step 2 (Red Baseline Commit)**: Once new tests are confirmed failing (`exit code != 0`), records a test-only baseline commit when a VCS is present so production edits stay cleanly separated in your diff:
   * `jj`: `jj commit <target_test_files> -m "test: red-phase test baseline for <cut>"`
   * `git`: `git add <target_test_files> && git commit --no-verify -m "test: red-phase test baseline for <cut>"` (`--no-verify` is intentional so repo lint/test pre-commit hooks do not reject intentionally failing Red stubs).
   * `hg`: `hg commit <target_test_files> -m "test: red-phase test baseline for <cut>"`
   * `none`: Skips VCS commits; `.test_lock.json.backup/` acts as the sole baseline.
3. **Steps 3 & 4.5 (Path-Scoped Test Amendments)**: If the Test Audit Swarm or a confirmed `IMPASSE_BROKEN_TEST` fixes a test file, only `<target_test_files>` are amended (`jj squash <target_test_files>`, `git add <target_test_files> && git commit --amend --no-edit --no-verify --only -- <target_test_files>`, or `hg amend <target_test_files>`) before `.test_lock.json` is re-snapshotted—dirty production files are never swept into the test commit.
4. **Step 4 & Step 6 (Green Code Left Uncommitted)**: Production edits made by `sdd_egm_green_implementer` and `[x]` updates in `spec.md` remain **unstaged/uncommitted in your working tree** at Step 6 so you can inspect `git diff HEAD` (or `hg diff` / `jj diff`), squash into your Red commit (`git commit -a --amend` or a second commit), and run your normal pre-commit hooks before opening a PR.

> [!TIP]
> Run `/sdd-egm-spec-apply` on a feature branch (or a fresh `hg`/`jj` change) so the automatic Red test commit sits cleanly on your working branch.

---

## 4. Language, Linter & Test-Layout Conventions

### Static Linter Auto-Discovery (Step 4a)
Missing language linters never block execution (`[LINTER_SKIPPED: <tool> not installed]`), whereas installed linters configured in the repo must exit `0` on modified files:
* **Python**: `[tool.ruff]` in `pyproject.toml` or `ruff.toml` $\rightarrow$ `ruff check <files>`; `[tool.mypy]` or `mypy.ini` $\rightarrow$ `mypy <files>`.
* **TypeScript / JavaScript**: `eslint.config.*` or `.eslintrc*` $\rightarrow$ `eslint <files>`.
* **Rust**: `Cargo.toml` $\rightarrow$ `cargo clippy`.
* **Containers (`packaged_service`)**: `hadolint <Dockerfile>` (required in Step 1).
* **Terraform / OpenTofu (`declarative_infra`)**: `terraform` (or `tofu`) `fmt -check` + `tflint --offline` (optional) + `validate` (when `.terraform/` is initialized; otherwise reports `PROVIDER_DEFERRED`).

### Co-Located Tests (`Go`, `TypeScript`) vs. `tests/` (`Python`, `Rust`)
* **`tests/` directory (default)**: `sdd_egm_test_lock.py` locks all test files and fixtures (`*.py`, `*_test.go`, `*.test.ts`, `*.rs`, `.json`, `.yaml`, `.yml`, `.csv`, `.sql`) under `tests/`.
* **Co-located tests (`pkg/foo_test.go`, `src/foo.test.ts`)**: Supported via `<lock_args>`: `--test-dir <dir> --test-glob '*_test.go'` (or `'*.test.ts'`). Keep `--test-dir` pointed at a package subdirectory (such as `src/` or `internal/`) rather than `.` when `.test_lock.json` sits at repo root, because `.test_lock.json.backup/` must not reside inside `--test-dir`.
* **Rust tests**: Place unit/integration tests for SDD-EGM cuts in `tests/*.rs` rather than inline `#[cfg(test)] mod tests` inside `src/*.rs`. Because `sdd_egm_test_lock.py` hashes whole files, locking `src/lib.rs` would block `sdd_egm_green_implementer` from writing production code in `src/lib.rs`.

### Monorepos & Custom OpenSpec Roots
* Skills automatically resolve `{openspec_root}` in order: `docs/openspec/` $\rightarrow$ `.openspec/` $\rightarrow$ default `docs/openspec/` (or `<subproject>/docs/openspec/` inside a monorepo subproject).
* `/sdd-egm-spec` also accepts `--spec-root <path>` (must resolve inside the workspace root).

---

## 5. Building & Grading AI / Agent Cuts (`Test Tier: eval`)

When a cut modifies prompts, tool schemas, or LLM/agent calls:

1. **Split deterministic wrappers from model behavior in `design.md` Section 4.2**:
   * Put retries, timeouts, schema parsing, and fallback guards in **`unit`** (`tests/test_*.py`), offline and hermetic.
   * Put real prompt/model behavior in **`eval`** (`tests/eval/`), never disguised as regex or substring assertions on Markdown prompt prose.
2. **Isolate `tests/eval/` from offline unit runs**: Configure `pytest` (`norecursedirs = ["eval"]` or markers) / `package.json` scripts so default offline `pytest` / `npm test` runs in `Step 4a` do not trigger paid live model calls; `Step 4b` runs the explicit `* **Eval Harness:**` command declared in `spec.md`.
3. **Pick the deterministic-first grading method**:
   * `Deterministic Tool-Call Check` — wrap tools with an in-memory call recorder and assert tool names, arguments, and call order in code (no judge LLM needed).
   * `LLM-as-a-Judge` — score free-text quality with a separate judge rubric and pass threshold.
   * `Hybrid (Tool-Call Check + Judge)` — assert tool calls in code and judge prose quality separately.

---

## 6. Subtle Difference: Concept Deferrals vs. Design Deferrals

* **In `/sdd-egm-concept-review`**: Marking a finding `[DEFERRED_TO_CUT: <slug>]` writes it into `concepts_brief.md` Sections 4 & 5, so `/sdd-egm-draft-and-discuss <slug>` automatically inherits it when you design that cut.
* **In `/sdd-egm-review` (design review)**: Cross-cut deferrals are disallowed (reclassified to Table 1), and Table 2 `[DEFERRED_TO_IMPLEMENTATION]` items (granular helper names, local algorithm steps) are recorded **only in `goldfish_review_report.md`** so `design.md` stays architectural. Because `/sdd-egm-spec` reads **only `design.md`**, any contract requirement you want enforced by tests **must be accepted into `design.md`**, not deferred.
