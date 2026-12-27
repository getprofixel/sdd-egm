<!--
 Copyright 2026 Google LLC

 Licensed under the Apache License, Version 2.0 (the "License");
 you may not use this file except in compliance with the License.
 You may obtain a copy of the License at

     https://www.apache.org/licenses/LICENSE-2.0

 Unless required by applicable law or agreed to in writing, software
 distributed under the License is distributed on an "AS IS" BASIS,
 WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 See the License for the specific language governing permissions and
 limitations under the License.
-->

# Developer Workflows: 0-to-1 Builds, Repo Audits, VCS & AI Evals

Practical how-to guide for **developers, FDEs, solo engineers, and small teams** using **SDD-EGM** on greenfield 0-to-1 builds and existing repositories across Python, TypeScript/Node, Go, Rust, containers, and Terraform/OpenTofu.

* **Repo & Diff Audits**: [**Standalone Audit Guide**](audit-guide.md) · **Quick flag lookup**: **Command Cheatsheet** ([Antigravity](../harnesses/antigravity/docs/cheatsheet.md) · [Claude Code](../harnesses/claude-code/docs/cheatsheet.md) · [Codex](../harnesses/codex/docs/cheatsheet.md)) · **29 Goldfish Rubrics & Schemas**: [**Technical Reference (`reference.md`)**](reference.md) · **Errors & Halts**: **Troubleshooting** ([Antigravity](../harnesses/antigravity/docs/troubleshooting.md) · [Claude Code](../harnesses/claude-code/docs/troubleshooting.md) · [Codex](../harnesses/codex/docs/troubleshooting.md)) · **Slides**: [**28-Slide Deck (PDF)**](assets/sdd-egm-overview.pdf)

> **Typing the commands:** This guide writes each command in its short form, such as `/sdd-egm-code-audit`. Antigravity takes it as written. Claude Code puts the plugin name in front: `/sdd-egm:sdd-egm-code-audit`. Codex invokes it with `$sdd-egm-code-audit` (or run `/skills` to pick it from the skills menu).

---

## 1. Entry-Point Decision Matrix ("What Command Should I Run?")

Pick the entry point that matches your starting state and project size:

| Task | Workflow | Steps Skipped |
| :--- | :--- | :--- |
| **Pre-PR check on uncommitted changes** (`git`, `hg`, or `jj`) | `/sdd-egm-code-audit --diff` *(see [**Audit Guide**](audit-guide.md))* | All design steps; edits none of your files |
| **Audit an unfamiliar repo or ask a targeted risk question** | `/sdd-egm-code-audit src/agent --focus "can untrusted email content trigger tool calls?"` *(see [**Audit Guide**](audit-guide.md))* | All design steps |
| **Stress-test an existing RFC or plan Markdown file** | `/sdd-egm-review plans/auth_refactor.md` | `architect`, `architect-review`, `draft-and-discuss` |
| **Smaller self-contained project or single feature** (e.g., an email bot, a metrics dashboard, or one CLI/API tool) | `/sdd-egm-draft-and-discuss "<idea>"` → `/sdd-egm-review <subsystem>` → `/sdd-egm-build <subsystem>` | `architect`, `architect-review` (no multi-subsystem brief needed) |
| **Add a new subsystem to an existing `architecture_brief.md`** | `/sdd-egm-draft-and-discuss "<new subsystem>"` *(do **not** re-run `architect`, which replaces the brief)* → `/sdd-egm-review <subsystem>` → `build` | `architect`, `architect-review` |
| **Large, ambiguous multi-subsystem build** (multiple services/modules with open architectural trade-offs) | `/sdd-egm-architect "<idea>"` → `/sdd-egm-architect-review` → per-subsystem loop (run `/sdd-egm-guide` anytime to see the next unblocked subsystem) | None |

### Three Automatic Modes in `/sdd-egm-draft-and-discuss`

![Three entry points into /sdd-egm-draft-and-discuss](assets/diagrams/draft-entry-points.png)

---

## 2. Choosing the Right Delivery Archetype per Subsystem

Archetypes are assigned **per subsystem, not once for the whole repository**, because the archetype controls which operational checks the goldfish enforce on that specific piece of code:

* **`module` (default — use for most subsystems)**: Any code module, library, CLI, non-containerized web/API handler, database/API client, or AI agent workflow. Goldfish focus on code correctness, unit tests, and AI evals **without** demanding a `Dockerfile`, `/healthz` routes, or `SIGTERM` handlers.
* **`container_service` (containerized server / daemon entrypoint)**: Reserve this for the subsystem that binds a network port or runs as a long-lived daemon packaged with a `Dockerfile`/`Containerfile`. Choosing it turns on container and server-lifecycle checks (`hadolint`, non-root `USER`, `/healthz` & `/readyz`, `SIGTERM` graceful drain).
* **`infra` (Terraform / OpenTofu configs)**: Use for `*.tf` / `*.tofu` cloud infrastructure subsystems kept separate from application code; skips unit-test locking and validates IaC formatting, schemas, IAM, and network boundaries instead.

For example, in a cloud-deployed AI support app, `ticket_classifier` and `reply_agent` are both `module`, `http_api` is `container_service`, and `cloud_infra` is `infra`:

| Behavior | `module` | `container_service` | `infra` |
| :--- | :--- | :--- | :--- |
| **Required host binaries (Step 1 pre-flight)** | Language test runner only (`pytest`, `go test`, `npm test`, `cargo test`) | Test runner **+ `hadolint`** when `design.md` targets a `Dockerfile`/`Containerfile` | **`terraform` or `tofu`** when `design.md` targets `*.tf`/`*.tofu` (`tflint` optional) |
| **Operability / Infrastructure goldfish** | **Auto-pass** | Enforces `SIGTERM` graceful drain, separate `/healthz` & `/readyz`, non-root `USER`, pinned image tags, zero `ARG`/`ENV` secrets | Enforces stateless compute, managed state, least-privilege IAM, network perimeters, resource tags |
| **Red-Green TDD & `.test_lock.json`** | Full Red → Test Audit → Test Lock → Green → Code Critic | Full Red-Green TDD + `hadolint <Dockerfile>` + 4-point container hygiene check | Static manifest delta check + `terraform`/`tofu fmt` & `validate` + 4-point IAM/secret/network check (bypasses unit test lock) |
| **Approval checkpoints in `build`** | 3 stops (Approve Tests, Accept Code, Finalize) | 3 stops + prints local container runbook | 1 stop at Step 6 (`Staging Verified` / `Terminal Remediation` / `Defer to CI/CD`) |

---

## 3. Version Control (`git`, `hg`, `jj`, or None) & `.gitignore` Hygiene

`/sdd-egm-build` works across **Jujutsu (`jj`)**, **`git`**, **Mercurial (`hg`)**, and **plain directories without VCS**:

1. **Pre-flight**: Checks `.jj` before `.git` (so colocated Jujutsu repos use `jj`), then `.hg`, else `none`. On a fresh `DRAFT` subsystem, clears any leftover `.test_lock.json`.
2. **Red baseline commit**: Once new tests are confirmed failing (`exit code != 0`), records a test-only baseline commit when a VCS is present so production edits stay cleanly separated in your diff:
   * `jj`: `jj commit <target_test_files> -m "test: red-phase test baseline for <subsystem>"`
   * `git`: `git add <target_test_files> && git commit --no-verify -m "test: red-phase test baseline for <subsystem>"` (`--no-verify` is intentional so repo lint/test pre-commit hooks do not reject intentionally failing Red stubs).
   * `hg`: `hg commit <target_test_files> -m "test: red-phase test baseline for <subsystem>"`
   * `none`: Skips VCS commits; `.test_lock.json.backup/` acts as the sole baseline.
3. **Path-scoped test amendments**: If the test-audit goldfish, an additive regression test for a code-critic finding, or a confirmed broken-test repair updates a test file, only `<target_test_files>` are amended (`jj squash <target_test_files>`, `git add <target_test_files> && git commit --amend --no-edit --no-verify --only -- <target_test_files>`, or `hg amend <target_test_files>`) before `.test_lock.json` is re-snapshotted—dirty production files are never swept into the test commit.
4. **Green code left uncommitted**: Passing production code and `[x]` updates in `design.md` remain **unstaged/uncommitted in your working tree** at completion so you can inspect `git diff HEAD` (or `hg diff` / `jj diff`), squash into your Red commit (`git commit -a --amend` or a second commit), and run your normal pre-commit hooks before opening a PR.

### Recommended `.gitignore` Entries
Keep `docs/openspec/architecture_brief.md` and `docs/openspec/specs/<subsystem>/{design.md,*_report.md}` tracked as your design/verification record, and ignore transient drafts, local lock backups, and the standalone audit reports that the Claude Code and Codex plugins save in `.sdd_egm_audit/`:

```gitignore
.architecture_brief_draft.md
**/.design_draft.md
.test_lock.json
.test_lock.json.backup/
.test_lock_quarantine/
.sdd_egm_audit/
scratch/
.tmp_probes/
.env
```

---

## 4. Adapts to Your Repo's Language, Linters & Test Layout (Zero Config)

SDD-EGM doesn't require a plugin config file or force a Python-only project layout—it detects the conventions already in your repository:

* **Your repo's linters & typecheckers run *before* code review or human sign-off**: If your project already configures `ruff` or `mypy` (Python), `eslint` (TypeScript/JS), `cargo clippy` (Rust), `hadolint` (`container_service`), or `terraform`/`tofu fmt` & `validate` (`infra`), `/sdd-egm-build` runs them automatically on modified files and makes the coding agent fix every violation before the 7 code goldfish or you ever review the diff. On a brand-new 0-to-1 repo with no linters set up yet, missing language linters are skipped cleanly without blocking you.
* **Works with both `tests/` folders and co-located test files**: Whether your language puts tests in a `tests/` directory (Python, JS/TS) or right beside source code (`foo_test.go` in Go, `src/*.test.ts` in TypeScript), `/sdd-egm-build` automatically locks only the test files and fixtures while leaving your source files editable.
  * *One Rust note*: Put Rust tests for SDD-EGM subsystems in `tests/*.rs` rather than inline `#[cfg(test)]` blocks inside `src/*.rs`—because test locking works at the file level, locking `src/lib.rs` would also lock the production code inside it.
* **One set of rules for code and tests**: `/sdd-egm-build` passes SDD-EGM's [**default rules**](repo-rules-starter.md) for names, doc comments, tests, and layout to the test writer, the code writer, and the goldfish that check style. If the repository has an `AGENTS.md`, `CLAUDE.md`, or `GEMINI.md`, the build passes it on too, and it wins wherever it differs from the defaults.
* **Works in single-app repos and monorepos**: Design docs live in `docs/openspec/` by default (or `.openspec/` if present), and inside a monorepo subproject they stay scoped to `<subproject>/docs/openspec/` so separate packages never collide.

---

## 5. Testing AI Agents Without Mock Theater (`eval` & `EVAL_PENDING`)

Left to themselves, coding agents almost always write hollow tests for AI features—either mocking out the model call completely or asserting substrings on Markdown prompt text (`assert "never hallucinate" in prompt`). SDD-EGM enforces real verification across three layers:

1. **Separate offline code tests from live model behavior**:
   * Retries, timeouts, tool-argument validation, and schema parsing go into fast, offline **unit tests** that run on every edit without spending tokens.
   * Prompt quality, tool selection, and multi-turn agent behavior go into dedicated **live evaluations** (`tests/eval/`), kept isolated from your default offline `pytest` / `npm test` run so inner-loop coding stays fast and free.
2. **Prefer deterministic checks over LLM judges whenever possible**:
   * **Tool-call & trajectory checks (first choice)**: Record which tools the agent called and with what arguments, and assert on them directly in code—fast, deterministic, and no second LLM needed.
   * **LLM-as-a-judge / Hybrid**: Reserve judge rubrics for free-text quality that code assertions genuinely cannot check.

   ![Three AI evaluation grading modes: Deterministic Tool-Call Check, LLM-as-a-Judge, and Hybrid](assets/diagrams/eval-grading-modes.png)

3. **Keep building offline when API keys aren't ready (`EVAL_PENDING`)**:
   * If live model credentials aren't set up yet, choose **`Skip Live LLM Evaluations`** at the start of `/sdd-egm-build`. It still runs the entire offline Red → Test Audit → Lock → Green → Code Review pipeline, checks that `tests/eval/` loads cleanly, and marks the subsystem `EVAL_PENDING` so downstream subsystems aren't blocked.
   * Keep `.test_lock.json` in place; once credentials are ready, re-running `/sdd-egm-build <subsystem>` skips straight to running the live evals and marks the design `VERIFIED`.

---

## 6. Deferring Review Findings Without Losing Track of Them

### Answering while edits are in progress

In architecture and OpenSpec design walkthroughs, you can answer the next independent question while the remediator saves earlier decisions. For example, if you answer findings 2 and 3 while finding 1 is being saved, the orchestrator submits 2 and 3 together, in order, after the writer confirms 1. Each finding still gets the review you selected. Only the writes are grouped. Hosts without background interaction wait between questions.

**Queued does not mean saved.** Pending decisions live in the conversation, not a separate file. On a conflict or write failure the walkthrough pauses and identifies the affected decisions. On resume, check the report and target documents before retrying anything uncertain. The plugin waits for every confirmed decision to be saved and the final audit to succeed before handing off to the next stage.

### Where deferred findings go

* **Deferring to a later subsystem (in `/sdd-egm-architect-review`)**: When a goldfish raises a valid concern that belongs in a downstream subsystem rather than the current one, deferring it to that subsystem writes the decision directly into `architecture_brief.md`—so `/sdd-egm-draft-and-discuss` automatically brings it back up when you reach that subsystem.
* **Deferring low-level details (in `/sdd-egm-review`)**: Implementation-level nits (helper names, local data structures) stay logged in `goldfish_review_report.md` so `design.md` stays readable. Any behavior you actually want **enforced by tests**, however, should be **accepted** into `design.md`, because `/sdd-egm-build` writes its tests strictly from `design.md`.
