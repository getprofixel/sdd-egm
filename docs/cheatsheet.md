# SDD-EGM Command Reference & Cheatsheet

Single-page command, flag, and side-effect lookup for all **8 user-facing skills** and **36 background subagents** (`18 model: inherit` and `18 model: flash`).

* **Workflow Guides**: [**Developer Workflows**](developer-workflows.md) (Developers, FDEs & Solo Engineers) · [**Standalone Audit Guide**](audit-guide.md) (`--diff`, `--scope`, `--focus`) · [**Guided Builder Playbook**](guided-builder.md) (Plain-English Walkthrough)
* **Deep Reference & Recovery**: [**27-Reviewer & Schema Reference (`DEVELOPER_GUIDE.md`)**](DEVELOPER_GUIDE.md) · [**Troubleshooting**](troubleshooting.md) · [**29-Slide Deck (PDF)**](assets/sdd-egm-overview.pdf)

---

## 8-Skill Command & Side-Effect Matrix

| Slash Command | Input Prerequisite | Persisted Output (`{openspec_root}` defaults to `docs/openspec/`) | Disk & VCS Side Effects |
| :--- | :--- | :--- | :--- |
| `/sdd-egm-audit [path] [--diff] [--scope {all,tests,code}] [--focus "<q>"]` | Existing code/tests (`--diff` supports `git`, `hg`, `jj`) | `sdd_egm_audit_report.md` + sub-reports in the conversation's artifact folder | **Zero repo writes** (read-only against workspace) |
| `/sdd-egm-guide [query]` | Optional natural-language `[query]` or `doctor` | Live 7-column cut progress table, concept answer, syntax card, or link/DAG health check | **Zero repo writes** (read-only) |
| `/sdd-egm-brainstorm "<idea>"` | Rough multi-part product or system idea | `{openspec_root}/concepts_brief.md` (`sdd_status: DRAFT`) | Writes `.concepts_brief_draft.md` per stage, promotes to `concepts_brief.md`; no VCS commits |
| `/sdd-egm-concept-review` | `{openspec_root}/concepts_brief.md` (`DRAFT`) | `concepts_brief.md` (`HARDENED`) + `goldfish_brainstorm_report.md` | Updates brief & report via `sdd_egm_remediator_concept`, deletes `.concepts_brief_draft.md`; no VCS commits |
| `/sdd-egm-draft-and-discuss [<cut> \| "<intent>"]` | Cut slug in `concepts_brief.md`, new cut intent, or standalone `<intent>` | `{openspec_root}/specs/<cut>/design.md` | Writes `.design_draft.md` across 3 stages, promotes to `design.md` (and appends to `concepts_brief.md` in Ad-Hoc mode); no VCS commits |
| `/sdd-egm-review [<cut> \| <path/to/plan.md>]` | `{openspec_root}/specs/<cut>/design.md` or any Markdown plan `<path>` | Updated `design.md` (or `<path>`) + `goldfish_review_report.md` | Applies accepted triage edits to target doc + logs dispositions in report; no VCS commits |
| `/sdd-egm-spec <cut> [--spec-root <path>]` | Approved `{openspec_root}/specs/<cut>/design.md` | `{openspec_root}/specs/<cut>/spec.md` (`sdd_status: DRAFT`) | Creates `spec.md` (read-only on `design.md`); no VCS commits |
| `/sdd-egm-spec-apply <cut>` | `{openspec_root}/specs/<cut>/spec.md` & `design.md` | Passing tests & code + `[x]` in `spec.md` (`VERIFIED` or `EVAL_PENDING`) + `test_audit_report.md` & `code_critic_report.md` | In `git`/`hg`/`jj`, commits Red test baseline (and amends test-only fixes); leaves Green production code uncommitted; manages `.test_lock.json` |

---

## Common Routing Patterns

* **Three Ways into `/sdd-egm-draft-and-discuss`**:
  1. **Planned cut from brief**: `/sdd-egm-draft-and-discuss url_encoder` (or omit argument to pick the earliest unblocked cut lacking `design.md`).
  2. **Add a new cut to an existing brief**: `/sdd-egm-draft-and-discuss "export click counts as CSV"` (appends cut + Mermaid edge to `concepts_brief.md` on Stage 3 promotion).
  3. **Standalone component with no brief**: `/sdd-egm-draft-and-discuss "token bucket rate limiter"` (skips concept phase; writes `docs/openspec/specs/token_bucket_rate_limiter/design.md`).
* **Review Any Markdown Plan**: `/sdd-egm-review plans/my_plan.md` runs the 8 design Goldfish reviewers directly on `/plan` output or RFC files outside `docs/openspec/`.
* **Standalone Audit Variations**:
  * `/sdd-egm-audit` — full repository (tests + code)
  * `/sdd-egm-audit --diff` — uncommitted changes (`git`, `hg`, or `jj`), including untracked files
  * `/sdd-egm-audit src/auth --scope code` — production code only (use `--scope code` on prototypes that have no test files yet)
  * `/sdd-egm-audit --focus "verify retry backoff matches the API spec"` — targeted risk/contract check (`AuditFocus`)
* **Monorepo & Docroot Discovery**: Skills resolve `{openspec_root}` in order: `docs/openspec/` → `.openspec/` → default `docs/openspec/` (or `<subproject>/docs/openspec/` inside a monorepo subproject; `--spec-root <path>` on `/sdd-egm-spec`).
