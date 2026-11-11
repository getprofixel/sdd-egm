# SDD-EGM Command Reference & Cheatsheet

A single-page reference for all **8 user-facing skills** and **36 background subagents** (**18 `model: inherit`** reasoning subagents and **18 `model: flash`** subagents) in **Elephant-Goldfish Spec-Driven Development (SDD-EGM)**.

---

## 8-Skill Command Reference Matrix

| Slash Command | Input Prerequisite | Output Deliverable | Description & Syntax |
| :--- | :--- | :--- | :--- |
| `/sdd-egm-audit` | Optional `[target_path]`, `--diff`, `--scope {all,tests,code}`, `--focus "<question>"` | `sdd_egm_audit_report.md` + sub-reports in the conversation's artifact folder | Runs the 3 test reviewers and 6 code reviewers on an existing repo, a folder, or uncommitted changes (zero setup; writes nothing into the repo).<br>`/sdd-egm-audit [target_path] [--diff] [--scope {all,tests,code}] [--focus "<question>"]` |
| `/sdd-egm-brainstorm` | Rough idea for a new system | `docs/openspec/concepts_brief.md` (`DRAFT`) | Interviews you one question at a time, then drafts the brief in 3 approved stages: intent & constraints, cuts & build order, and cross-cut invariants (`CINV-n`).<br>`/sdd-egm-brainstorm "<system idea + needs you already know>"` |
| `/sdd-egm-concept-review` | `concepts_brief.md` in `sdd_status: DRAFT` | `concepts_brief.md` (`HARDENED`) + `goldfish_brainstorm_report.md` | Ten goldfish reviewers stress-test the brief in parallel; findings are merged into four tables for chat triage, applied by `sdd_egm_remediator_concept`, and marked `HARDENED`.<br>`/sdd-egm-concept-review` |
| `/sdd-egm-draft-and-discuss` | Cut `<cut>` from `concepts_brief.md`, new cut intent, or standalone `<intent>` | `specs/<cut>/design.md` | Interviews you one question per turn, checks current API/SDK/model versions, and drafts `design.md` across 3 approved stages (problem & journeys, architecture & scope, plan & verification).<br>`/sdd-egm-draft-and-discuss [<cut> \| "<intent>"]` |
| `/sdd-egm-review` | `specs/<cut>/design.md` or any markdown plan `<path>` | Updated `design.md` (or `<path>`) + `goldfish_review_report.md` | Eight goldfish reviewers stress-test the design across architecture, failure modes, codebase fit, operability, and conciseness; `sdd_egm_remediator_design` applies accepted fixes.<br>`/sdd-egm-review <cut>` or `/sdd-egm-review <path/to/plan.md>` |
| `/sdd-egm-spec` | Approved `specs/<cut>/design.md` | `specs/<cut>/spec.md` | Turns the design into numbered RFC 2119 requirements (`REQ-XXXX`), test tiers (`unit`, `linter`, `probe`, `eval`), and `GIVEN`/`WHEN`/`THEN` scenarios, verified by `sdd_egm_spec_critic`.<br>`/sdd-egm-spec <cut>` |
| `/sdd-egm-spec-apply` | `docs/openspec/specs/<cut>/spec.md` | Verified tests & code + `[x]` in `spec.md` + `test_audit_report.md` & `code_critic_report.md` | Test-first Red-Green build (`sdd_egm_red_implementer` $\rightarrow$ 3 test reviewers $\rightarrow$ SHA-256 test lock $\rightarrow$ `sdd_egm_green_implementer` $\rightarrow$ 6 code reviewers $\rightarrow$ requirement boxes ticked).<br>`/sdd-egm-spec-apply <cut>` |
| `/sdd-egm-guide` | Optional natural-language `[query]` | Per-cut progress table, conceptual explanation, cheatsheet, or doc health report | 4-mode ambient navigator: (1) milestone status & next command router, (2) SDD conceptual tutor, (3) command syntax lookup, and (4) documentation health check.<br>`/sdd-egm-guide [query]` |

---

## Entry Points, Parameter Routing & Monorepo Support

* **Three Ways into `/sdd-egm-draft-and-discuss`**:
  1. **Cut from the brief (`/sdd-egm-draft-and-discuss url_encoder`)**: Uses the cut's scope, archetype, dependencies, and deferred review items from `concepts_brief.md`. With no argument, picks the next unblocked cut without a design.
  2. **Add a new cut to an existing brief (`/sdd-egm-draft-and-discuss "export click counts as CSV"`)**: Discusses the new cut on its own and adds it to `concepts_brief.md` and the dependency diagram when promoted to `design.md`.
  3. **Standalone component with no brief (`/sdd-egm-draft-and-discuss "token bucket rate limiter"`)**: Skips the concept phase entirely and creates `specs/token_bucket_rate_limiter/design.md` directly.
* **Review Any Plan (`/sdd-egm-review <path>`)**: Point `/sdd-egm-review` at any markdown file outside `docs/openspec/` (including `/plan` output or an RFC) to run the 8 design reviewers and write accepted fixes directly into that file.
* **Standalone Audit & Targeted Questions (`/sdd-egm-audit`)**:
  * `/sdd-egm-audit` — full repository (tests and code)
  * `/sdd-egm-audit --diff` or `/sdd-egm-audit "check my uncommitted changes"` — only uncommitted changes, including new untracked files
  * `/sdd-egm-audit src/auth --scope tests` — only tests (or `--scope code` for only production code) under `src/auth`
  * `/sdd-egm-audit --focus "verify retry backoff matches the API spec"` — adds a targeted hypothesis check (`AuditFocus`) alongside the standard test and code checks
* **OpenSpec Root (`{openspec_root}` & `--spec-root <path>`)**: By default, skills read and write under `docs/openspec/` (falling back to `.openspec/`). In a monorepo subproject, skills automatically use `<subproject>/docs/openspec/` (or you can pass `--spec-root <path>` explicitly).

---

## End-to-End SDD Workflow

```text
[Rough Idea for a New System]
         |
         v
Step 1: /sdd-egm-brainstorm ─────────────► concepts_brief.md (DRAFT)
         |
         v
Step 2: /sdd-egm-concept-review ─────────► concepts_brief.md (HARDENED)
         |
         v  ↻ once for every cut defined in brainstorm
Step 3: /sdd-egm-draft-and-discuss ──────► design.md
         |
         v
Step 4: /sdd-egm-review ─────────────────► goldfish_review_report.md
         |
         v
Step 5: /sdd-egm-spec ───────────────────► spec.md
         |
         v
Step 6: /sdd-egm-spec-apply ─────────────► verified tests & code

[Standalone · Any Time (Zero Setup)]
/sdd-egm-audit [target] ─────────────────► standalone repo & diff audit
/sdd-egm-guide [query] ──────────────────► project status, command help & health check
```
