# Developer Workflows: 0-to-1 Builds, Repo Audits, VCS & AI Evals

Practical how-to guide for **developers, FDEs, solo engineers, and small teams** using **SDD-EGM** on greenfield 0-to-1 builds and existing repositories across Python, TypeScript/Node, Go, Rust, containers, and Terraform/OpenTofu.

* **Repo & Diff Audits**: [**Standalone Audit Guide**](audit-guide.md) · **Quick flag lookup**: [**Command Cheatsheet**](cheatsheet.md) · **27 Goldfish Rubrics & Schemas**: [**Technical Reference (`DEVELOPER_GUIDE.md`)**](DEVELOPER_GUIDE.md) · **Errors & Halts**: [**Troubleshooting**](troubleshooting.md) · **Slides**: [**29-Slide Deck (PDF)**](assets/sdd-egm-overview.pdf)

---

## 1. Entry-Point Decision Matrix ("What Command Should I Run?")

Pick the entry point that matches your starting state and project size:

| Task | Workflow | Steps Skipped |
| :--- | :--- | :--- |
| **Pre-PR check on uncommitted changes** (`git`, `hg`, or `jj`) | `/sdd-egm-audit --diff` *(see [**Audit Guide**](audit-guide.md))* | All spec/design steps; writes nothing into the repo |
| **Audit an unfamiliar repo or ask a targeted risk question** | `/sdd-egm-audit src/auth --focus "check token expiry races"` *(pass `--scope code` if no tests yet; see [**Audit Guide**](audit-guide.md))* | All spec/design steps |
| **Stress-test an existing RFC or `/plan` Markdown file** | `/sdd-egm-review plans/auth_refactor.md` | `brainstorm`, `concept-review`, `draft-and-discuss` |
| **Smaller self-contained project or single feature** (e.g., an email bot, a metrics dashboard, or one CLI/API tool) | `/sdd-egm-draft-and-discuss "<idea>"` → `/sdd-egm-review <subsystem>` → `/sdd-egm-spec <subsystem>` → `/sdd-egm-spec-apply <subsystem>` | `brainstorm`, `concept-review` (no multi-subsystem brief needed) |
| **Add a new subsystem to an existing `concepts_brief.md`** | `/sdd-egm-draft-and-discuss "<new subsystem>"` *(do **not** re-run `brainstorm`, which replaces the brief)* → `/sdd-egm-review <subsystem>` → `spec` → `spec-apply` | `brainstorm`, `concept-review` |
| **Large, ambiguous multi-subsystem build** (multiple services/modules with open architectural trade-offs) | `/sdd-egm-brainstorm "<idea>"` → `/sdd-egm-concept-review` → per-subsystem loop (run `/sdd-egm-guide` anytime to see the next unblocked subsystem) | None |

### Three Automatic Modes in `/sdd-egm-draft-and-discuss`

![Three entry points into /sdd-egm-draft-and-discuss](assets/diagrams/draft-entry-points.png)

---

## 2. Choosing the Right Delivery Archetype per Subsystem

Every subsystem (called a **cut** in `concepts_brief.md`) declares one of three archetypes (`sdd_cut_archetype`). **Default to `in_memory_library` for 80%+ of subsystems**—even inside a web service or cloud system, keep domain logic, parsers, storage adapters, and AI workflows in `in_memory_library` subsystems, and reserve `packaged_service` solely for the thin HTTP/gRPC/daemon entrypoint:

| Behavior | `in_memory_library` | `packaged_service` | `declarative_infra` |
| :--- | :--- | :--- | :--- |
| **Required host binaries (Step 1 pre-flight)** | Language test runner only (`pytest`, `go test`, `npm test`, `cargo test`) | Test runner **+ `hadolint`** when `spec.md` targets a `Dockerfile`/`Containerfile` | **`terraform` or `tofu`** when `spec.md` targets `*.tf`/`*.tofu` (`tflint` optional) |
| **Operability / Packaging goldfish** | **Auto-pass** | Enforces `SIGTERM` graceful drain, separate `/healthz` & `/readyz`, non-root `USER`, pinned image tags, zero `ARG`/`ENV` secrets | Enforces stateless compute, managed state, least-privilege IAM, network perimeters, resource tags |
| **Red-Green TDD & `.test_lock.json`** | Full Red → Test Audit → Test Lock → Green → Code Critic | Full Red-Green TDD + `hadolint <Dockerfile>` + 4-point container hygiene check | Static manifest delta check + `terraform`/`tofu fmt` & `validate` + 4-point IAM/secret/network check (bypasses unit test lock) |
| **Approval checkpoints in `spec-apply`** | 3 stops (Approve Tests, Accept Code, Finalize) | 3 stops + prints local container runbook | 1 stop at Step 6 (`Staging Verified` / `Terminal Remediation` / `Defer to CI/CD`) |

---

## 3. Version Control (`git`, `hg`, `jj`, or None) & `.gitignore` Hygiene

`/sdd-egm-spec-apply` works across **Jujutsu (`jj`)**, **`git`**, **Mercurial (`hg`)**, and **plain directories without VCS**:

1. **Pre-flight**: Checks `.jj` before `.git` (so colocated Jujutsu repos use `jj`), then `.hg`, else `none`. On a fresh `DRAFT` subsystem, clears any leftover `.test_lock.json`.
2. **Red baseline commit**: Once new tests are confirmed failing (`exit code != 0`), records a test-only baseline commit when a VCS is present so production edits stay cleanly separated in your diff:
   * `jj`: `jj commit <target_test_files> -m "test: red-phase test baseline for <subsystem>"`
   * `git`: `git add <target_test_files> && git commit --no-verify -m "test: red-phase test baseline for <subsystem>"` (`--no-verify` is intentional so repo lint/test pre-commit hooks do not reject intentionally failing Red stubs).
   * `hg`: `hg commit <target_test_files> -m "test: red-phase test baseline for <subsystem>"`
   * `none`: Skips VCS commits; `.test_lock.json.backup/` acts as the sole baseline.
3. **Path-scoped test amendments**: If the test-audit goldfish or a confirmed broken-test repair updates a test file, only `<target_test_files>` are amended (`jj squash <target_test_files>`, `git add <target_test_files> && git commit --amend --no-edit --no-verify --only -- <target_test_files>`, or `hg amend <target_test_files>`) before `.test_lock.json` is re-snapshotted—dirty production files are never swept into the test commit.
4. **Green code left uncommitted**: Passing production code and `[x]` updates in `spec.md` remain **unstaged/uncommitted in your working tree** at completion so you can inspect `git diff HEAD` (or `hg diff` / `jj diff`), squash into your Red commit (`git commit -a --amend` or a second commit), and run your normal pre-commit hooks before opening a PR.

### Recommended `.gitignore` Entries
Keep `docs/openspec/concepts_brief.md` and `docs/openspec/specs/<subsystem>/{design.md,spec.md,*_report.md}` tracked as your design/verification record, and ignore transient drafts and local lock backups:

```gitignore
.concepts_brief_draft.md
**/.design_draft.md
.test_lock.json
.test_lock.json.backup/
.test_lock_quarantine/
scratch/
.tmp_probes/
.env
```

---

## 4. Language, Linter & Test-Layout Conventions

### Static Linter Auto-Discovery
Missing language linters never block execution (`[LINTER_SKIPPED: <tool> not installed]`), whereas installed linters configured in the repo must exit `0` on modified files:
* **Python**: `[tool.ruff]` in `pyproject.toml` or `ruff.toml` → `ruff check <files>`; `[tool.mypy]` or `mypy.ini` → `mypy <files>`.
* **TypeScript / JavaScript**: `eslint.config.*` or `.eslintrc*` → `eslint <files>`.
* **Rust**: `Cargo.toml` → `cargo clippy`.
* **Containers (`packaged_service`)**: `hadolint <Dockerfile>` (checked upfront before starting).
* **Terraform / OpenTofu (`declarative_infra`)**: `terraform` (or `tofu`) `fmt -check` + `tflint --offline` (optional) + `validate` (when `.terraform/` is initialized; otherwise reports `PROVIDER_DEFERRED`).

### Co-Located Tests (`Go`, `TypeScript`) vs. `tests/` (`Python`, `Rust`)
* **`tests/` directory (default)**: `sdd_egm_test_lock.py` locks all test files and fixtures (`*.py`, `*_test.go`, `*.test.ts`, `*.rs`, `.json`, `.yaml`, `.yml`, `.csv`, `.sql`) under `tests/`.
* **Co-located tests (`pkg/foo_test.go`, `src/foo.test.ts`)**: Supported via `--test-dir <dir> --test-glob '*_test.go'` (or `'*.test.ts'`). Keep `--test-dir` pointed at a package subdirectory (such as `src/` or `internal/`) rather than `.` when `.test_lock.json` sits at repo root, because `.test_lock.json.backup/` must not reside inside `--test-dir`.
* **Rust tests**: Place unit/integration tests for SDD-EGM subsystems in `tests/*.rs` rather than inline `#[cfg(test)] mod tests` inside `src/*.rs`. Because `sdd_egm_test_lock.py` hashes whole files, locking `src/lib.rs` would block the Green coding agent from writing production code in `src/lib.rs`.

### Monorepos & Custom OpenSpec Roots
* Skills automatically resolve `{openspec_root}` in order: `docs/openspec/` → `.openspec/` → default `docs/openspec/` (or `<subproject>/docs/openspec/` inside a monorepo subproject).
* `/sdd-egm-spec` also accepts `--spec-root <path>` (must resolve inside the workspace root).

---

## 5. Building & Grading AI / Agent Subsystems (`Test Tier: eval` & `EVAL_PENDING`)

When a subsystem modifies prompts, tool schemas, or LLM/agent calls:

1. **Split deterministic wrappers from model behavior in `design.md` Section 4.2**:
   * Put retries, timeouts, schema parsing, and fallback guards in **`unit`** (`tests/test_*.py`), offline and hermetic.
   * Put real prompt/model behavior in **`eval`** (`tests/eval/`), never disguised as regex or substring assertions on Markdown prompt prose.
2. **Isolate `tests/eval/` from offline unit runs**: Configure `pytest` (`norecursedirs = ["eval"]` or markers) / `package.json` scripts so default offline `pytest` / `npm test` runs do not trigger paid live model calls; `/sdd-egm-spec-apply` runs the explicit `* **Eval Harness:**` command declared in `spec.md` in a separate live-eval step.
3. **Pick the deterministic-first grading method**:
   * `Deterministic Tool-Call Check` — wrap tools with an in-memory call recorder and assert tool names, arguments, and call order in code (no judge LLM needed).
   * `LLM-as-a-Judge` — score free-text quality with a separate judge rubric and pass threshold.
   * `Hybrid (Tool-Call Check + Judge)` — assert tool calls in code and judge prose quality separately.
4. **Two-pass `EVAL_PENDING` mode when live API keys aren't ready yet**:
   * Selecting **`Skip Live LLM Evaluations (EVAL_PENDING)`** at the start of `/sdd-egm-spec-apply` still runs the full offline Red → Test Audit → Lock → Green → Code Critic loop, verifies `tests/eval/` collection syntax, and sets `sdd_status: EVAL_PENDING` (which unblocks dependent subsystems in `/sdd-egm-guide`).
   * Keep `.test_lock.json` and `.test_lock.json.backup/` intact; once credentials are ready, re-run `/sdd-egm-spec-apply <subsystem>` to jump straight to live evaluations and promote `spec.md` to `VERIFIED`.

---

## 6. Concept Deferrals vs. Design Deferrals

* **In `/sdd-egm-concept-review`**: Marking a finding `[DEFERRED_TO_CUT: <slug>]` writes it into `concepts_brief.md` Sections 4 & 5, so `/sdd-egm-draft-and-discuss <slug>` automatically inherits it when you design that subsystem.
* **In `/sdd-egm-review` (design review)**: Cross-subsystem deferrals are disallowed (reclassified to Table 1), and Table 2 `[DEFERRED_TO_IMPLEMENTATION]` items (granular helper names, local algorithm steps) are recorded **only in `goldfish_review_report.md`** so `design.md` stays architectural. Because `/sdd-egm-spec` reads **only `design.md`**, any contract requirement you want enforced by tests **must be accepted into `design.md`**, not deferred.
