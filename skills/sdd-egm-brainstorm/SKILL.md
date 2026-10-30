---
name: sdd-egm-brainstorm
description: "Forward-engineering ideation and 3-stage interactive concept drafting. Explores product concepts, establishes candidate subsystem cuts with an acyclic dependency DAG, and publishes concepts_brief.md (sdd_status: DRAFT) for /sdd-egm-concept-review. Use when a rough idea must be split into several independently testable cuts; for a single well-scoped change, use /sdd-egm-draft-and-discuss instead."
---

# /sdd-egm-brainstorm: Forward-Engineering Ideation & Concept Drafting

**Usage:** `/sdd-egm-brainstorm [concept description]`

---

## Overview

The `/sdd-egm-brainstorm` skill governs the forward-engineering ideation and concept drafting phase for the Elephant-Goldfish Spec-Driven Development (SDD-EGM) framework.

It executes a focused 3-stage iterative authoring workflow:
* **Stage 1 (Intent & Archetype Grounding)**: Captures problem statement, goals, non-goals, and hard constraints, and confirms overarching system delivery archetype.
* **Stage 2 (Architecture & Candidate Cuts)**: Establishes candidate subsystem cuts, interfaces, and acyclic dependency DAG.
* **Stage 3 (Invariants & Synthesis)**: Confirms cross-cut invariants with the developer and presents the complete synthesized concept brief for human approval, publishing canonical `concepts_brief.md` in `sdd_status: DRAFT` and handing off to `/sdd-egm-concept-review`.

Every stage ends at an explicit developer approval gate (Gates 1–3). The orchestrator never advances to the next stage, or publishes the canonical brief, without explicit approval. Anything short of explicit approval (questions, partial feedback, requested edits, a skipped `ask_question`) is treated as a revision request. Always show the content being approved in chat first, because the `ask_question` modal cannot display tables, diagrams, or the full brief; the approval itself may be requested in chat or with `ask_question` (see Question Format).

Before Stage 1, the Existing State Preflight resolves any earlier brief or working draft with the developer, so prior work is never silently overwritten.

Do not dispatch review subagents, run executive triage, or perform a self-review pass on the brief: independent multi-lens review, triage, and remediation belong to the downstream `/sdd-egm-concept-review` skill.

---

## Docroot & Plugin Root Discovery

Inspect the workspace directory to resolve the OpenSpec root directory (`{openspec_root}`). In a monorepo or multi-package workspace where a subproject directory `<subproject>` is specified or active, resolve relative to `<subproject>/` (and if the target subproject is ambiguous, ask the developer which directory to use before reading or writing any OpenSpec file):
1. Check if `docs/openspec/` (or `<subproject>/docs/openspec/`) exists on disk.
2. If not, check if `.openspec/` (or `<subproject>/.openspec/`) exists.
3. If neither exists, establish `docs/openspec/` (or `<subproject>/docs/openspec/`) as the default target OpenSpec docroot (`{openspec_root}`).

Resolve `<plugin_root>` by ascending 3 directory levels from this skill file (`<plugin_root>/skills/sdd-egm-brainstorm/SKILL.md`), falling back to the first existing of `.agents/plugins/sdd-egm` or `~/.gemini/config/plugins/sdd-egm`. Invoke plugin scripts only via absolute paths: `python3 "<plugin_root>/scripts/<script>.py"`.

---

## Existing State Preflight

Before Stage 1, check `{openspec_root}/` for earlier brainstorm output and resolve it with the developer. Never overwrite, move, or delete `concepts_brief.md` or `.concepts_brief_draft.md` without explicit developer confirmation. If neither file exists, proceed to Stage 1.

1. **Canonical brief exists** (`{openspec_root}/concepts_brief.md`): Report its `sdd_status` and Section 5 cut slugs, then offer the options for its status. If a working draft also exists, the canonical brief is the source of truth.
   * `DRAFT` (or no status and no cut directories under `{openspec_root}/specs/`): offer to (a) revise it, by copying it into `.concepts_brief_draft.md` and resuming at the stage the developer wants to change (earlier stages count as approved), or (b) archive it and start fresh.
   * `HARDENED` (or no status with existing cut directories under `{openspec_root}/specs/`): warn that a new brief replaces the Section 4 decision log and leaves existing `specs/<cut_slug>/` directories unlinked. To add a single cut, recommend `/sdd-egm-draft-and-discuss <new_cut>` instead. Start a new brief only on explicit confirmation, after archiving the current one.
2. **Only a working draft exists** (`{openspec_root}/.concepts_brief_draft.md`): Summarize the sections it contains and ask whether to resume (and from which stage) or discard it and start fresh.
3. **Archiving**: Move `concepts_brief.md`, plus `goldfish_brainstorm_report.md` if present, into `{openspec_root}/archive/<YYYYMMDD-HHMMSS>/` (or a location the developer names) via `run_command`. Revising or starting fresh overwrites any leftover `.concepts_brief_draft.md`.

---

## Workflow Stages

**Interview Pacing (all stages)**: Ask exactly one question per turn, choosing the highest-impact open question, and never bundle several questions into one turn; skip anything the developer has already answered. A gate approval request or the Stage 3 invariant list counts as one question. Pair each question with a recommended answer and its main trade-off. A recommendation is not a decision: record an answer only after the developer gives it (the Anti-Defaulting Mandate still governs the delivery archetype). Record figures such as SLAs, limits, or volumes only when the developer or the codebase supplies them; otherwise write `TBD`.

**Question Format (all stages)**: Ask in chat, or with `ask_question` when the answer is one of a few discrete choices. Each `ask_question` call carries exactly one question, which states what is being decided. Every option must stand on its own: say what choosing it means and what happens next, plus its main trade-off when the options compete (for example: `Approve Stage 1: the problem, goals, non-goals, constraints, and packaged_container archetype shown above. Next, Stage 2 proposes cuts.`). Never use bare labels such as `Yes`, `Approve`, or `Option A`. List the recommended option first, prefixed `(Recommended)`. Post anything too long for an option (summaries, tables, diagrams, the brief itself) in chat immediately before the call. Ask open-ended questions and figures in chat; never offer invented numbers as options. The Stage 3 invariant list may be one multi-select question whose options are the complete candidate invariants, with edits typed in. At a gate, a skipped question, or a typed answer that is not an explicit approval, is a revision request.

**Draft Writes**: Create `{openspec_root}/.concepts_brief_draft.md` and revise it with targeted edits, omitting `ArtifactMetadata` (the draft is a workspace file, not an artifact). The draft uses the same sections as the canonical brief template in Stage 3.

### Stage 1: Intent & Archetype Grounding

1. **Problem Exploration & Scope Definition**:
   * If the workspace already contains code, first skim the README, the top-level layout, and any existing `{openspec_root}/specs/` directories, and ground questions and later cuts in what already exists. Keep this a skim, not an audit.
   * Elicit the core problem hypothesis, architectural requirements, operational SLAs, and system boundaries.
   * Explore functional goals and explicit non-goals (YAGNI).
   * Elicit hard constraints the concept must respect (for example security, data handling, consistency, or compliance requirements); they seed the Stage 3 invariants.
2. **Explicit Delivery Archetype Discovery**:
   * Elicit and confirm the overarching system delivery archetype:
     - `in_memory_library`: Algorithmic packages, in-memory utilities, embedded libraries.
     - `packaged_container`: Containerized web services, microservices, daemons.
     - `deployed_cloud_app`: Cloud topologies combining application services and declarative cloud infrastructure.
   * **Anti-Defaulting Mandate**: The orchestrator is strictly forbidden from silently assuming or defaulting to any delivery archetype. Explicit user confirmation is mandatory.
3. **Ephemeral Draft Staging**:
   * Write the frontmatter (`sdd_concept` as a snake_case concept slug, `sdd_status: DRAFT`, `sdd_delivery_archetype`), Section 1 (problem hypothesis and core tenets), and Section 2 (goals, non-goals, and a `Constraints` list of the hard constraints) to `{openspec_root}/.concepts_brief_draft.md`.
   * Staging in `.concepts_brief_draft.md` ensures that uncommitted progress is durably preserved across conversational turns and prevents ephemeral state loss; the Existing State Preflight resumes from it after an interruption.
4. **Gate 1: Intent & Archetype Approval**:
   * Present the Stage 1 summary in chat: problem hypothesis, goals, explicit non-goals, hard constraints, and the confirmed delivery archetype.
   * Request explicit approval to advance to Stage 2, in chat (for example: reply "approve", or list the changes you want) or with `ask_question` under the Question Format rule, then halt.
   * Do not begin Stage 2 until the developer explicitly approves. On revision requests, update the draft and present Gate 1 again.

---

### Stage 2: Architecture & Candidate Cuts

1. **Modular Subsystem Cut Formulation (Single-SUT Purity)**:
   * Decompose the architecture into cohesive candidate subsystem cuts where each cut represents a single System Under Test (SUT).
   * The number and size of cuts is the developer's call. When proposing a decomposition, state the trade-off: each cut gets its own design → review → spec → build cycle, so more cuts mean more cycles, while fewer cuts mean larger designs and reviews.
   * If the concept fits in a single cut, mention that `/sdd-egm-draft-and-discuss "<intent>"` can skip the brief; continue with the brief unless the developer chooses that route.
   * For `deployed_cloud_app`, decouple application logic (`packaged_container` or `in_memory_library`) from cloud infrastructure (`declarative_infra`).
   * Assign each cut a clean semantic slug (`<cut_slug>`; downstream skills call it `<subsystem_id>`) and a specific cut archetype (`in_memory_library`, `packaged_container`, `declarative_infra`). Slugs MUST be lowercase snake_case (`^[a-z0-9]+(_[a-z0-9]+)*$`); they become `specs/<cut_slug>/` directory names. Do not reuse a directory name that already exists under `{openspec_root}/specs/` unless the cut is that same subsystem.
2. **Directed Acyclic Graph (DAG) Topology**:
   * Ensure subsystem dependencies form a strictly acyclic directed graph.
   * Declare cuts in Section 5 in build order, so every `Depends on:` entry names a cut declared above it; this ordering guarantees the graph has no cycles.
   * Construct the Section 3 Mermaid flowchart (`flowchart TD`) illustrating cut nodes and prerequisite edges:
     - Use each cut slug as its Mermaid node ID; node labels are free text.
     - Draw each edge from the prerequisite to the cut that depends on it (`<prerequisite_slug> --> <dependent_slug>`), so the edges mirror every cut's `Depends on:` list exactly.
3. **Section 5 Candidate Cut Definitions**:
   * Render every candidate cut in exactly this format. `/sdd-egm-concept-review`, `scripts/sdd_egm_concordance_lint.py`, and `/sdd-egm-guide` parse it verbatim, so keep the `### Cut:` heading with the backticked slug, the `* **Label:**` bullets, and the label names unchanged:
     ```markdown
     ### Cut: `<cut_slug>`
     * **Target Spec:** `{openspec_root}/specs/<cut_slug>/spec.md`
     * **Core Role:** <single-sentence functional responsibility>
     * **Archetype:** `<in_memory_library | packaged_container | declarative_infra>`
     * **Status:** Proposed
     * **Depends on:** <backticked prerequisite cut slugs, comma-separated, or None>
     * **Data Boundaries:** <what crosses this cut's boundary: calls, events, files, or data shapes, not full schemas>
     * **Key Capabilities:**
       * <capability>
     * **Verification Invariant:** <testable acceptance criteria grounded in Single-SUT Purity>
     * **Upholds:** <Section 1 `CINV-` IDs this cut must satisfy, or None; filled in Stage 3>
     ```
   * Write `Target Spec:` as a backticked path, not a markdown link: the spec file does not exist yet.
4. **Ephemeral Draft Staging**:
   * Write Section 3 (Mermaid DAG) and Section 5 (Candidate Cuts) to the draft, and update Section 2 if the decomposition changed scope.
5. **Gate 2: Candidate Cuts & DAG Approval**:
   * Present in chat one table row per candidate cut (slug, cut archetype, Core Role, `Depends on:`, and what crosses its boundary per `Data Boundaries:`), followed by the Section 3 Mermaid DAG.
   * Request explicit approval to advance to Stage 3, in chat (for example: reply "approve", or list the changes you want) or with `ask_question` under the Question Format rule, then halt.
   * Do not begin Stage 3 until the developer explicitly approves. On revision requests, update the draft and present Gate 2 again.

---

### Stage 3: Invariants & Synthesis

1. **Cross-Cut Invariant Confirmation**:
   * Derive candidate invariants from the Stage 1 hard constraints and the approved cuts. An invariant is a rule that must hold across cuts and that a test or check can falsify (e.g., "Requests rejected by the rate limiter never reach the handler"). Acceptance criteria for a single cut belong in that cut's `Verification Invariant` field instead.
   * For each candidate, state the rule, why it matters, how it will be checked, and which cuts it applies to. Consider correctness, security, concurrency, and performance, but omit any category that does not apply; never add an invariant only to cover a category.
   * Use numeric thresholds only when the developer supplied them; never invent figures.
   * Present the candidates together in one message and ask the developer to accept, edit, or drop each one. Record only accepted invariants in the draft under `### Core Invariants` in Section 1, numbered `CINV-1`, `CINV-2`, ... (the `CINV-` prefix keeps them distinct from the per-design `INV-` numbers used downstream). If none are accepted, write `None.` under the heading.
   * List each accepted invariant's ID on the `Upholds:` line of every cut it applies to. Leave `None` on cuts no invariant applies to.
   * If an accepted invariant requires adding, splitting, merging, or re-ordering cuts, update Sections 3 and 5 of the draft and present Gate 2 again before continuing.
2. **Gate 3: Synthesized Draft Review & Human Consensus Gate**:
   * Present the complete synthesized concepts brief to the developer in chat.
   * Request explicit approval to publish `concepts_brief.md` with `sdd_status: DRAFT`, in chat (for example: reply "approve", or list the changes you want) or with `ask_question` under the Question Format rule, then halt.
   * Support multi-turn interactive refinements until the developer gives explicit approval. On revision requests, update the draft and present Gate 3 again.
3. **Canonical Brief Publication**:
   * Upon explicit developer approval, publish the canonical concepts brief to `{openspec_root}/concepts_brief.md` as a plain workspace file. If the file already exists, overwrite it only when the Existing State Preflight authorized replacing it.
   * The canonical brief MUST declare `sdd_status: DRAFT` in its frontmatter:
     ````markdown
     <!--
     sdd_concept: <concept_slug>
     sdd_status: DRAFT
     sdd_delivery_archetype: <delivery_archetype>
     -->

     # Concepts Brief: <Concept Title>

     ## 1. Executive Summary & Core Tenets
     <Core hypothesis and tenets>

     ### Core Invariants
     * **CINV-1:** <rule>. *Why:* <reason>. *Checked by:* <test or check>. *Applies to:* `<cut_slug>`, ...

     ## 2. Scope Boundaries (Goals vs. Non-Goals)
     <Goals, non-goals, and constraints>

     ## 3. Technical Architecture & Infrastructure
     ```mermaid
     flowchart TD
         <prerequisite_slug> --> <dependent_slug>
     ```

     ## 4. Triage Decision Log & Invariant Registry

     | Finding ID | Severity | Summary Hazard | Reporting Lens | Disposition | Resolution / Invariant |
     | :--- | :--- | :--- | :--- | :--- | :--- |

     ## 5. Candidate Subsystem Cuts
     <One `### Cut:` block per cut, in the exact Stage 2 format>
     ````
   * In a new brief, leave the Section 4 table empty: `/sdd-egm-concept-review` records triage decisions there. When revising an existing brief, carry its Section 4 forward unchanged. Brainstorm invariants belong in Section 1, not Section 4.
   * Verify the published file before handing off:
     - Run `python3 "<plugin_root>/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/concepts_brief.md"` and fix any reported error; it rejects cut headings it cannot parse.
     - Re-read the file and confirm that the three `sdd_` keys are present, every cut appears as a Mermaid node, every `Depends on:` entry names a cut declared above it, and every `Upholds:` ID exists in Section 1.
4. **Downstream Handoff**:
   * Conclude the session by outputting the next slash command link to launch the dedicated review swarm:
     ```markdown
     `/sdd-egm-concept-review`
     ```
