# SDD-EGM Command Reference & Cheatsheet

A single-page, copy-pasteable reference for all **8 user-facing skills** and **36 background subagents** (**18 `model: inherit`** reasoning subagents and **18 `model: flash`** / Flash 3.8 subagents) in the **Elephant-Goldfish Memory Core / Spec-Driven Development (SDD-EGM)** ecosystem.

---

## 8-Skill Command Reference Matrix

| Slash Command | Input Prerequisite | Output Deliverable | Description & Syntax |
| :--- | :--- | :--- | :--- |
| `/sdd-egm-brainstorm` | Rough idea for a new system / PRD description | `docs/openspec/concepts_brief.md` (`DRAFT`) | 3-stage interactive concept drafting establishing problem scope, delivery archetype, and topological subsystem cut DAG in `concepts_brief.md`.<br>`/sdd-egm-brainstorm "<system idea + needs you already know>"` |
| `/sdd-egm-concept-review` | `concepts_brief.md` in `sdd_status: DRAFT` | Hardened `concepts_brief.md` (`HARDENED`) + `goldfish_brainstorm_report.md` | Dispatches the 10-lens Goldfish review swarm (`sdd_egm_synthesizer_brainstorm`), drives chat-native executive triage, and applies concept remediation via `sdd_egm_remediator_concept`.<br>`/sdd-egm-concept-review` |
| `/sdd-egm-draft-and-discuss` | Subsystem `<cut>` from `concepts_brief.md` or standalone `<intent>` | `specs/<cut>/design.md` | Consolidated 1-question-at-a-time Socratic requirement discovery and 3-stage structured technical design drafting into `design.md` with human promotion gates.<br>`/sdd-egm-draft-and-discuss <cut>` or `/sdd-egm-draft-and-discuss "<intent>"` |
| `/sdd-egm-review` | Unreviewed `design.md` or arbitrary markdown file `<path>` | Hardened `design.md` + `specs/<cut>/goldfish_review_report.md` | 8-Goldfish review swarm (`sdd_egm_synthesizer_review`) across architecture, codebase grounding, conciseness, and operability, applying accepted safeguards via `sdd_egm_remediator_design`.<br>`/sdd-egm-review <cut>` or `/sdd-egm-review <path>` |
| `/sdd-egm-spec` | Reviewed `design.md` | `specs/<cut>/spec.md` | Compiles architectural contracts into normative RFC 2119 requirements (`REQ-XXXX`) and disk-grounded Gherkin scenarios verified by `sdd_egm_spec_critic`.<br>`/sdd-egm-spec <cut>` |
| `/sdd-egm-spec-apply` | Normative `spec.md` | Production Code + Verified Unit Tests + `specs/<cut>/spec_apply_report.md` | 6-step Red-Green TDD implementation engine (`sdd_egm_red_implementer`, `sdd_egm_green_implementer`) with Gate 1 Test Audit Swarm (`sdd_egm_synthesizer_test_audit`), SHA-256 test lock, linter gate, and Gate 2 Code Critic Swarm (`sdd_egm_synthesizer_code_critic`).<br>`/sdd-egm-spec-apply <cut>` |
| `/sdd-egm-audit` | Optional `[target_path]`, `--diff`, and `--scope {all,tests,code}` | Test-audit and code-critic reports in the conversation's artifact folder | Standalone whole-codebase and pending-changes pre-commit audit engine running Gate 1 Test Rigor (`sdd_egm_synthesizer_test_audit`) and Gate 2 Code Critic (`sdd_egm_synthesizer_code_critic`) swarms.<br>`/sdd-egm-audit [target_path] [--diff] [--scope {all,tests,code}]` |
| `/sdd-egm-guide` | Optional natural-language `[query]` or empty workspace | Interactive Guidance & Milestone Status Table | 4-mode ambient navigator, dynamic milestone status router, conceptual tutor, and documentation integrity diagnostic.<br>`/sdd-egm-guide [query]` |

---

## Parameter Routing & Standalone Modes

* **Cut-Scoped Routing (`<cut>`)**: Commands operating on subsystem cuts (`/sdd-egm-draft-and-discuss <cut>`, `/sdd-egm-review <cut>`, `/sdd-egm-spec <cut>`, `/sdd-egm-spec-apply <cut>`) resolve `<cut>` against `{openspec_root}/specs/<cut>/`. When `<cut>` is omitted, the skill inspects `{openspec_root}/specs/`, displays candidate cuts with their milestone status, and prompts you to select an active cut.
* **Standalone Zero-Brief Mode (`/sdd-egm-draft-and-discuss "<intent>"`)**: Bypass `/sdd-egm-brainstorm` and `/sdd-egm-concept-review` for single-cut features by passing a natural-language intent directly to `/sdd-egm-draft-and-discuss "<intent>"` (or when no `concepts_brief.md` exists on disk). The skill derives a canonical `<cut_slug>` and authors `{openspec_root}/specs/<cut_slug>/design.md` directly.
* **Arbitrary Plan Mode (`/sdd-egm-review <path>`)**: Pass any markdown file path (e.g., `/sdd-egm-review docs/rfcs/auth_proposal.md`) outside an OpenSpec cut directory to run the 8-Goldfish review swarm and `sdd_egm_remediator_design` remediation directly against that document, emitting `<target_dir>/goldfish_review_report.md`.
* **Standalone Codebase & Diff Audit (`/sdd-egm-audit [target_path] [--diff] [--scope {all,tests,code}]`)**: Audit any repository path or uncommitted changes (git or Mercurial) on demand using `--diff` and `--scope {all,tests,code}` without requiring an active OpenSpec cut.

---

## End-to-End SDD Workflow (6-Step ASCII Lifecycle Map)

```text
[Rough Idea for a New System]
         |
         v
Step 1: /sdd-egm-brainstorm ─────────────► concepts_brief.md (DRAFT)
         |
         v
Step 2: /sdd-egm-concept-review ─────────► concepts_brief.md (HARDENED)
         |
         v (Iterate per Cut)
Step 3: /sdd-egm-draft-and-discuss ──────► design.md
         |
         v
Step 4: /sdd-egm-review ─────────────────► goldfish_review_report.md
         |
         v
Step 5: /sdd-egm-spec ───────────────────► spec.md
         |
         v
Step 6: /sdd-egm-spec-apply ─────────────► Verified Tests & Implementation
         |
         v
[Verified Production Implementation]

[Ambient Commands]
/sdd-egm-audit [target_path] ───────────► Test & Code Audit Reports (artifact folder)
/sdd-egm-guide [query] ──────────────────► Ambient Navigator & Project Status
```
