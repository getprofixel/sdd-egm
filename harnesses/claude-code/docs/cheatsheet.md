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

# SDD-EGM Command Reference & Cheatsheet

Single-page command, flag, and side-effect lookup for all **8 skills**.

* **Workflow Guides**: [**Developer Workflows**](https://github.com/google/sdd-egm/blob/main/docs/developer-workflows.md) (Developers, FDEs & Solo Engineers) · [**Standalone Audit Guide**](https://github.com/google/sdd-egm/blob/main/docs/audit-guide.md) (`--diff`, `--focus`) · [**Guided Builder Playbook**](https://github.com/google/sdd-egm/blob/main/docs/guided-builder.md) (Plain-English Walkthrough)
* **Deep Reference & Recovery**: [**29-Goldfish & Schema Reference (`reference.md`)**](https://github.com/google/sdd-egm/blob/main/docs/reference.md) · [**Troubleshooting**](troubleshooting.md) · [**28-Slide Deck (PDF)**](https://github.com/google/sdd-egm/blob/main/docs/assets/sdd-egm-overview.pdf)
* **Before Your First Build**: Copy the [**starter rules file**](https://github.com/google/sdd-egm/blob/main/docs/repo-rules-starter.md) into your repository as `AGENTS.md` (or `CLAUDE.md` / `GEMINI.md`). `/sdd-egm:sdd-egm-build` passes it to every writer and goldfish, so names, doc comments, tests, and file layout follow it from the first draft. Nothing creates it for you.

---

## 8-Skill Command & Side-Effect Matrix

| Slash Command | Input Prerequisite | Persisted Output (`{openspec_root}` defaults to `docs/openspec/`) | Disk & VCS Side Effects |
| :--- | :--- | :--- | :--- |
| `/sdd-egm:sdd-egm-architect "<idea>"` | Large, ambiguous multi-subsystem project idea | `{openspec_root}/architecture_brief.md` (`sdd_status: DRAFT`) + empty `architecture_triage_log.md` | Writes `.architecture_brief_draft.md` per stage, promotes to `architecture_brief.md`; no VCS commits |
| `/sdd-egm:sdd-egm-architect-review` | `{openspec_root}/architecture_brief.md` (`DRAFT`) | `architecture_brief.md` (`HARDENED`) + `architecture_triage_log.md` + `goldfish_architect_report.md` | Updates brief, triage log & report after triage, deletes `.architecture_brief_draft.md`; no VCS commits |
| `/sdd-egm:sdd-egm-draft-and-discuss [<subsystem> \| "<intent>"]` | Subsystem slug in `architecture_brief.md`, new subsystem intent, or standalone `<intent>` | `{openspec_root}/specs/<subsystem>/design.md` | Writes `.design_draft.md` across 3 stages, promotes to `design.md` (and appends to `architecture_brief.md` when adding to an existing brief); no VCS commits |
| `/sdd-egm:sdd-egm-review [<subsystem> \| <path/to/plan.md>]` | `{openspec_root}/specs/<subsystem>/design.md` or any Markdown plan `<path>` | Updated `design.md` (or `<path>`) + `goldfish_review_report.md` | Applies accepted triage edits to target doc + logs dispositions in report; no VCS commits |
| `/sdd-egm:sdd-egm-build <subsystem>` | Reviewed `{openspec_root}/specs/<subsystem>/design.md` | Passing tests & code + `[x]` rows in the Deliverable Status table and `sdd_impl_status` in `design.md` (`VERIFIED` or `EVAL_PENDING`) + `test_audit_report.md` & `code_critic_report.md` | In `jj`/`git`/`hg`, commits Red test baseline (and amends test-only fixes and regression tests); leaves Green production code uncommitted; manages `.test_lock.json` |
| `/sdd-egm:sdd-egm-code-audit [path] [--diff] [--focus "<q>"]` | Existing code and prompt/plugin files (`--diff` supports `jj`, `git`, `hg`) | `sdd_egm_code_audit_report.md` + sub-report in `.sdd_egm_audit/` in the repo | **Reports only** (writes `.sdd_egm_audit/`, edits no other file) |
| `/sdd-egm:sdd-egm-test-audit [path] [--diff] [--focus "<q>"]` | Existing unit tests and AI evals (`--diff` supports `jj`, `git`, `hg`) | `sdd_egm_test_audit_report.md` + sub-report in `.sdd_egm_audit/` in the repo | **Reports only** (writes `.sdd_egm_audit/`, edits no other file) |
| `/sdd-egm:sdd-egm-guide [query]` | Optional natural-language `[query]` or `doctor` | Explains how the plugin & skills work, renders a live 7-column progress table, shows command syntax, or runs `doctor` link/DAG checks | **Zero repo writes** (read-only) |

---

## Common Routing Patterns

* **Three Ways into `/sdd-egm:sdd-egm-draft-and-discuss`**:
  1. **Planned subsystem from brief**: `/sdd-egm:sdd-egm-draft-and-discuss url_encoder` (or omit argument to pick the earliest unblocked subsystem lacking `design.md`).
  2. **Add a new subsystem to an existing brief**: `/sdd-egm:sdd-egm-draft-and-discuss "alert on broken redirect targets"` (appends the new subsystem + Mermaid edge to `architecture_brief.md` on Stage 3 promotion).
  3. **Smaller standalone project or single feature (no brief)**: `/sdd-egm:sdd-egm-draft-and-discuss "email triage bot for support inbox"` (skips architecture phase; writes `docs/openspec/specs/<subsystem>/design.md`).
* **Review Any Markdown Plan**: `/sdd-egm:sdd-egm-review plans/my_plan.md` runs the 8 design goldfish directly on a saved plan or RFC file outside `docs/openspec/`.
* **Standalone Audit Variations** *(see [**Standalone Audit Guide**](https://github.com/google/sdd-egm/blob/main/docs/audit-guide.md))*:
  * `/sdd-egm:sdd-egm-code-audit` — code and prompt files of the full repository
  * `/sdd-egm:sdd-egm-test-audit` — unit tests and AI evals of the full repository
  * `/sdd-egm:sdd-egm-code-audit --diff` — uncommitted changes (`jj`, `git`, or `hg`), including untracked files
  * `/sdd-egm:sdd-egm-code-audit src/agent --focus "can untrusted email content trigger tool calls?"` — targeted risk/contract check
* **Monorepo & Docroot Discovery**: Skills resolve `{openspec_root}` in order: `docs/openspec/` → `.openspec/` → default `docs/openspec/` (or `<subproject>/docs/openspec/` inside a monorepo subproject).
