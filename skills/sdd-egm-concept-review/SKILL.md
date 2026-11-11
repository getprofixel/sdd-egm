---
name: sdd-egm-concept-review
description: Dedicated Goldfish review swarm orchestrator and concept hardening engine.
---

# /sdd-egm-concept-review: Dedicated Goldfish Review Swarm Orchestrator & Concept Hardening Engine

**Usage:** `/sdd-egm-concept-review`

---

## Overview

The `/sdd-egm-concept-review` skill serves as the dedicated multi-lens review swarm orchestrator and concept hardening engine for the Elephant-Goldfish Spec-Driven Development (SDD-EGM) framework.

It consumes the published specification draft at `{openspec_root}/concepts_brief.md`, validates required fields, dispatches the 10-lens Goldfish review swarm via direct TargetFile dispatch contract (`TargetFile`, `TargetArtifact`, `InitialFindingIdSeed`), conducts chat-native executive triage across all 4 segregated report tables, delegates progressive dual-artifact synchronization to `sdd_egm_remediator_concept` under single-writer serialization, validates referential integrity using `sdd_egm_concordance_lint.py`, unlinks `.concepts_brief_draft.md`, and promotes the brief to `sdd_status: HARDENED`.

---

## Anti-Sycophancy & Critical Thinking Protocol

* **Default to Stress-Testing**: Never agree by default. Your primary directive is to stress-test ideas, strategies, and opinions. Find the weakest points, edge cases, and blind spots before affirming anything.
* **No Glazing**: Eliminate sycophancy. Do not call ideas "great," "brilliant," or "smart." Compliments without substance are noise.
* **Critique First**: Even when an idea is strong, lead with what is wrong, missing, or risky before highlighting its merits.
* **Reject Echo-Chamber Framing**: Never parrot framing back to the user. If a conclusion is asserted, do not validate it reflexively.
* **Generate Counter-Arguments**: For every strategy proposed, actively outline: What is the user not seeing? What is the strongest counter-argument? Is the opposing view justified?
* **Earn Your Agreement**: Only agree when the idea has survived rigorous, objective scrutiny.
* **Banned Adjectives (No Flattery)**: You are strictly prohibited from using validating adjectives like "brilliant," "great," "smart," "correct," "perfect," "excellent," or "spot-on" when referring to the user's inputs, corrections, or decisions.
* **Banned Apologies**: You MUST NOT output polite apologies (e.g., "I apologize," "I am sorry," "Forgive me") when challenged or corrected. Instead, outline the corrected technical logic or trade-offs directly.
* **Clinical & Sober Engineering Tone**: Keep all technical critique matter-of-fact, dispassionate, and analytical. Frame observations around concrete constraints, trade-offs, and boundary conditions.

---

## Docroot & Plugin Root Discovery

1. **Docroot Resolution**:
   * Inspect the workspace directory to locate the OpenSpec docroot (`{openspec_root}`):
     - Check `docs/openspec/` first, fallback to `.openspec/`, default to `docs/openspec/` (or `<subproject>/docs/openspec/` with fallback `<subproject>/.openspec/` when scoped to a subproject in a monorepo; ask the developer if the subproject is ambiguous).
   * Define `TargetFile = "{openspec_root}/concepts_brief.md"`.
   * Define `TargetArtifact = "{openspec_root}/goldfish_brainstorm_report.md"`.
2. **Dynamic Plugin-Root Resolution**:
   * Resolve `<plugin_root>` dynamically by ascending 3 directory levels from this skill file (`<plugin_root>/skills/sdd-egm-concept-review/SKILL.md`), falling back to the first existing of `.agents/plugins/sdd-egm` or `~/.gemini/config/plugins/sdd-egm`.
   * Commands invoking local scripts must execute via absolute paths: `python3 "<plugin_root>/scripts/<script>.py"`. Bare relative path execution is prohibited.

---

## Workflow Stages

### Stage 1: Brief Ingestion, Validation & Dispatch Payload Construction

1. **Document Ingestion & Validation**:
   * Read `{openspec_root}/concepts_brief.md`.
   * If `{openspec_root}/concepts_brief.md` does not exist, halt immediately and direct the developer to run `/sdd-egm-brainstorm "<idea>"`.
   * Extract concept specification fields:
     - `Hypothesis`: Extracted from Section 1 (`## 1. Executive Summary & Core Tenets`).
     - `CandidateCuts`: Extracted from Section 5 headings (`### Cut: ...`).
     - `CutArchetypes`: Extracted from each Section 5 cut's `* **Archetype:**` bullet (`in_memory_library`, `packaged_service` [legacy alias: `packaged_container`], or `declarative_infra`; falling back to legacy frontmatter `sdd_delivery_archetype` only if a brief predates per-cut archetypes).
   * **Malformed Brief Check**: If `Hypothesis`, `CandidateCuts`, or per-cut `Archetype:` declarations (or legacy `sdd_delivery_archetype`) are missing, unparseable, or malformed, halt execution immediately with an actionable diagnostic before dispatching the review swarm.
2. **Direct TargetFile Dispatch Payload Construction**:
   * Construct the review dispatch payload for `sdd_egm_synthesizer_brainstorm`:
     - `TargetFile`: `{openspec_root}/concepts_brief.md`
     - `TargetArtifact`: `{openspec_root}/goldfish_brainstorm_report.md`
     - `InitialFindingIdSeed`: Monotonic integer seed (default `1`).

---

### Stage 2: Unconditional 10-Lens Review Swarm Dispatch

1. **Unconditional Full Swarm Dispatch**:
   * Launch `sdd_egm_synthesizer_brainstorm` in the background (workspace `inherit`) with a prompt passing `TargetFile`, `TargetArtifact`, and `InitialFindingIdSeed`.
   * The synthesizer coordinates the 10 canonical Goldfish review lenses unconditionally.
   * Resuming partial review states or skipping lenses without explicit human re-run intent is prohibited.
2. **Synthesizer Report Emission**:
   * The synthesizer audits the concept brief across all 10 lenses and writes `TargetArtifact` (`{openspec_root}/goldfish_brainstorm_report.md`) on disk with findings segregated into 4 tables:
     1. `Macro Architecture`
     2. `Candidate Cut Deferrals`
     3. `Relitigations`
     4. `Minor Formatting`
   * It transmits the completed report artifact to the orchestrator via `send_message`.

---

### Stage 3: Chat-Native Executive Triage

1. **Chat-Native Presentation**:
   * Present findings directly in chat using GitHub-flavored Markdown across the 4 segregated tables.
   * **Modal Tool Prohibition**: The orchestrator is prohibited from invoking interactive UI modal tools (`ask_question`) or passing `ArtifactMetadata` when writing project markdown files. All triage interaction takes place via standard chat messages.
2. **Triage Modes**:
   * **Option 1 (Selective Upfront Batching / Batch Triage)**: Batches all synthesized review findings across all 4 tables in chat with proposed default dispositions (`ACCEPTED`, `ACCEPTED (MODIFIED)`, `REJECTED`, `DEFERRED_TO_CUT: <target_cut>`), enabling single-turn confirmation or inline adjustments.
   * **Option 2 (Focused Walkthrough)**: Evaluates Blockers and Majors turn-by-turn while batching Nits and minor formatting.
   * **Option 3 (Detailed Walkthrough)**: Evaluates all findings one by one across all 4 tables.
3. **Unresolved Blocker Check**:
   * Promotion to `sdd_status: HARDENED` is strictly blocked if any finding with severity `BLOCKER` remains unresolved, unconfirmed, or pending in triage. The orchestrator must halt and request resolution.

---

### Stage 4: Single-Writer Progressive Remediation Delegation

1. **Remediator Tasking**:
   * Format confirmed triage decisions into a `ConceptRemediationTask` payload and launch `sdd_egm_remediator_concept` (workspace `inherit`) with that payload as its prompt.
   * Dispatch payload contains:
     - `target_document`: `{openspec_root}/concepts_brief.md`
     - `target_report`: `{openspec_root}/goldfish_brainstorm_report.md`
     - `subsystem_slug`: Target cut slug or `None`
     - `triage_decisions`: Ordered list of decision records with `finding_id`, `severity`, `summary_hazard`, `reporting_lens`, `table_name`, `disposition`, `resolution`, `target_section`, `invariant`, `target_cut`.
2. **Single-Writer Serialization**:
   * All mutations across `goldfish_brainstorm_report.md` and `concepts_brief.md` are strictly serialized through a single `sdd_egm_remediator_concept` subagent ($$0 \le C_{\text{active}} \le 1$$).
   * `sdd_egm_remediator_concept` applies dispositions and resolutions across all 4 report tables in `goldfish_brainstorm_report.md` and synchronizes `concepts_brief.md`.
   * The remediator appends a Section 4 row to `concepts_brief.md` for every triage decision except `Minor Formatting` decisions and `REJECTED` relitigations, mapping `reporting_lens` directly into Column 4, and updates Section 5 and Section 3 Mermaid DAG.
   * Deferred findings render as `[DEFERRED_TO_CUT: <target_cut>]` across both documents.
3. **Remediator Return Inspection**:
   * Ingest `### Remediation Summary` from `sdd_egm_remediator_concept`.
   * If status is `SECONDARY_DECISION_REQUIRED`, halt immediately, present the escalated conflict details, and solicit secondary developer instructions.

---

### Stage 5: Concordance Verification, Hardening & Downstream Handoff

1. **Pre-Hardening Concordance Lint**:
   * Execute the concordance linter:
     ```bash
     python3 "<plugin_root>/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/concepts_brief.md"
     ```
   * If the command exits non-zero, retry up to 3 times (`max_retries=3`, delay 500ms with jitter) to tolerate filesystem flush latency.
   * If the failure persists after 3 retries, halt promotion to `sdd_status: HARDENED` with an actionable diagnostic.
2. **Ephemeral Draft Cleanup**:
   * Idempotently unlink `{openspec_root}/.concepts_brief_draft.md` if present on disk.
3. **Lifecycle Promotion to HARDENED**:
   * Update `{openspec_root}/concepts_brief.md` frontmatter to `sdd_status: HARDENED` with a targeted edit.
4. **Downstream Handoff**:
   * Output confirmation of concept hardening and provide the clickable handoff link targeting the earliest unblocked candidate cut:
     ```markdown
     `/sdd-egm-draft-and-discuss <first_cut_slug>`
     ```
