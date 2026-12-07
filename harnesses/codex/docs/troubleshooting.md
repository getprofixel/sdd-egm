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

# Troubleshooting & Recovery

Quick fixes for common workspace states and stops. In Codex, invoke skills with `$sdd-egm-<skill>` (or run `/skills` to pick from the skills menu), and confirm `features.plugins = true`, `features.multi_agent = true`, `[agents] max_threads = 6`, and `[agents] max_depth = 2` in `~/.codex/config.toml` if a synthesizer cannot spawn goldfish reviewers.

* **Workflow Guides**: [**Developer Workflows**](https://github.com/google/sdd-egm/blob/main/docs/developer-workflows.md) · [**Standalone Audit Guide**](https://github.com/google/sdd-egm/blob/main/docs/audit-guide.md) · [**Guided Builder Playbook**](https://github.com/google/sdd-egm/blob/main/docs/guided-builder.md) · [**Command Cheatsheet**](cheatsheet.md)

> [!TIP]
> Run `$sdd-egm-guide doctor` at any time to check `docs/openspec/` for broken Markdown links, orphaned subsystem directories, unpromoted drafts, stale test locks, or dependency cycles.

---

## 1. Resuming an Interrupted Session (or Missing `design.md`)

SDD-EGM writes drafts to disk at every stage so closing a chat window never loses progress:
* **Closed mid-`architect`**: Re-run `$sdd-egm-architect`—it detects `.architecture_brief_draft.md` and offers to resume from your last completed stage.
* **Closed mid-`draft-and-discuss` (or `$sdd-egm-review` / `$sdd-egm-build` reports `design.md` not found)**: `.design_draft.md` only becomes `design.md` once Stage 3 is approved. Re-run `$sdd-egm-draft-and-discuss <subsystem>`, resume from `.design_draft.md`, and reply **`Approved`** at Stage 3.
* **Unsure where each subsystem stands**: Run `$sdd-egm-guide` (no arguments) for a live progress table and the next command to run.

---

## 2. Stage Draft Didn't Advance When I Replied

During Stage 1–3 approvals in `$sdd-egm-architect` and `$sdd-egm-draft-and-discuss`, **any question, comment, or caveat is treated as a revision request** on the current stage rather than approval. Once the displayed stage looks right, reply explicitly with **`Approved`** in plain chat.

---

## 3. Missing `hadolint`, `terraform`, or `tofu` (`HOST_TOOLCHAIN_MISSING`)

* `container_service` subsystems targeting a `Dockerfile`/`Containerfile` check for **`hadolint`**, and `infra` subsystems targeting `*.tf`/`*.tofu` check for **`terraform`** or **`tofu`**.
* **Fix**: Either install the tool (`brew install hadolint` / `apt-get install hadolint`, or `terraform` / `tofu`), **or**—if the subsystem is application/domain code without a `Dockerfile`—set `sdd_cut_archetype: module` in `design.md`.

---

## 4. Test Lock Halts & Leftover `.test_lock.json` Files

* **Coding agent tried to edit locked tests (`TAMPERING_DETECTED`)**:
  * Your locked test files were **already restored automatically** from `.test_lock.json.backup/`, and the attempted edits were saved under `.test_lock_quarantine/` for inspection.
  * Inspect `.test_lock_quarantine/` if you want to check whether a test had a real bug, delete `.test_lock_quarantine/`, and re-run `$sdd-egm-build <subsystem>`.
* **Snapshot refused a symlink (`TEST_LOCK_SYMLINK_REJECTED`)**:
  * The test lock does not hash symlinks, so it refuses to lock a test tree that contains one; a symlink added later is reported as tampering.
  * Replace each listed symlink with a regular file (or move it out of the test tree) and re-run `$sdd-egm-build <subsystem>`.
* **`.test_lock.json` is still in the repo after a run**:
  * **If `design.md` has `sdd_impl_status: EVAL_PENDING`**: **Leave `.test_lock.json` and `.test_lock.json.backup/` in place**—they allow `$sdd-egm-build <subsystem>` to jump straight to live evaluations once API keys are ready.
  * **Otherwise (left over from an interrupted run)**: Re-running `$sdd-egm-build <subsystem>` on a `DRAFT` subsystem clears stale locks automatically, or run `$sdd-egm-guide doctor` for the exact unlock command.

---

## 5. `$sdd-egm-audit` Stops on Untested Prototypes or Non-VCS Folders

* **Zero test files (`NO_TEST_FILES_GENERATED` blocker)**: By default `$sdd-egm-audit` checks both tests and code (`--scope all`). When auditing an early prototype that has no tests yet, pass `--scope code`:
  ```text
  $sdd-egm-audit src/ --scope code
  ```
* **`--diff` in a plain folder without `git`, `hg`, or `jj`**: Plain folders have no base commit to diff against—pass a folder path instead (`$sdd-egm-audit src/`).

---

## 6. Format or Link Error After Editing Design Docs by Hand (`CONCORDANCE_ERROR`)

If manual edits to `architecture_brief.md` or `design.md` broke a relative file link or changed a ``### Cut: `<slug>` `` heading, run `$sdd-egm-guide doctor` to print the exact line to fix. If the missing link target is `architecture_triage_log.md` (Section 4 of the brief links to it), re-run `$sdd-egm-architect-review`: its first step creates the file.
