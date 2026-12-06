---
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
name: sdd-egm-guide
disable-model-invocation: true
description: >-
  Interactive onboarding mentor, cheatsheet lookup, and milestone status router for SDD-EGM.
  Use ONLY when the user explicitly asks about SDD-EGM, asks for command help, or runs /sdd-egm:sdd-egm-guide.
  Do NOT use during active workflows like /sdd-egm:sdd-egm-architect, /sdd-egm:sdd-egm-draft-and-discuss, or /sdd-egm:sdd-egm-spec.
---

# /sdd-egm:sdd-egm-guide: Interactive SDD Onboarding Mentor, Workspace Milestone Router & Diagnostic Q&A

**Usage:** `/sdd-egm:sdd-egm-guide [optional natural query]`

---

## Overview & Core Philosophy

The `/sdd-egm:sdd-egm-guide` skill serves as the conversational onboarding mentor, dynamic milestone progress router, conceptual tutor, and documentation diagnostic tool for the **Elephant-Goldfish Spec-Driven Development (SDD-EGM)** ecosystem.

Rather than forcing developers to memorize rigid command-line flags (such as `--status`, `--doctor`, or `--next`), `/sdd-egm:sdd-egm-guide` uses **dynamic intent recognition** through natural language understanding and workspace context inspection to determine how best to assist the developer.

### Foundational Tenets

1.  **Elephant vs. Goldfish Dichotomy (8 Skills & 38 Subagents)**:
    *   **Elephant (Root Orchestrator)**: Maintains long-horizon context,
        project memory, user communication, and sequential stage transitions
        across the entire SDD lifecycle using **8 user-facing skills**
        (`/sdd-egm:sdd-egm-architect`, `/sdd-egm:sdd-egm-architect-review`,
        `/sdd-egm:sdd-egm-draft-and-discuss`, `/sdd-egm:sdd-egm-review`, `/sdd-egm:sdd-egm-spec`,
        `/sdd-egm:sdd-egm-spec-apply`, `/sdd-egm:sdd-egm-audit`, `/sdd-egm:sdd-egm-guide`).
    *   **Goldfish (Ephemeral Subagents)**: Hyper-focused, read-only analytical
        lenses operating in isolated context windows with zero conversational
        history to eliminate context pollution, confirmation bias, and
        hallucinated compromises. Grounded in the **8-skill, 38-subagent**
        (`8 skills` and `38 subagents`) SDD-EGM architecture with two-tier model
        attribution (`model: inherit` for 20 reasoning-critical agents and
        `model: sonnet` for 18 focused extraction/formatting agents).
2. **Design vs. Spec Separation**:
   * `design.md` captures architectural blueprints, decisions, rationale, trade-offs, non-goals, subsystem boundaries, data models, error handling strategies, and design alternatives, answering *why* and *how* the system is structured.
   * `spec.md` establishes a lean, formal, authoritative normative requirements contract formulated with RFC 2119 keywords (`MUST`, `SHALL`, `SHOULD`) and concrete Gherkin acceptance criteria (`GIVEN`/`WHEN`/`THEN`) for TDD implementation and verification. It strictly eliminates narrative duplication (`## Overview`, `## Baseline Pre-Conditions`, and discursive descriptions) to conserve token context.
3.  **10-Lens Architecture Review Swarm**:
    *   Multi-perspective forward-engineering shootdowns across YAGNI,
        algorithms, agentic safety, DAG cuts, economics, migration, SRE,
        packaging, security, and infrastructure to harden multi-subsystem system
        architectures before writing code.
4.  **8-Goldfish Subsystem Design Review**:
    *   Concurrent macro architecture, execution grounding, and operability
        reviews with domain veto power to eliminate architectural oversights,
        dispatched in parallel waves via `Agent`.
5.  **Two-Phase TDD Audits & Fresh-Worker Lifecycle**:
    *   Pre-Green Test Audit: `sdd-egm-red-implementer` generates failing tests
        from `spec.md`, audited by the 4-lens Test Audit Swarm
        (`sdd-egm-synthesizer-test-audit`, `sdd-egm-code-auditor-test-rigor`,
        `sdd-egm-code-auditor-test-fidelity`,
        `sdd-egm-code-auditor-test-maintainability`,
        `sdd-egm-code-auditor-eval-rigor`), followed by SHA-256 test locking
        (`scripts/sdd_egm_test_lock.py`) before production code is authored.
    *   Post-Green Code Audit: `sdd-egm-green-implementer` implements minimal
        production code under test write-locks (every Green turn runs in a fresh `sdd-egm-green-implementer`, which receives the 4-Part Handover Context after its first turn; Step 5 behavioral repair rounds first add regression tests via a fresh `sdd-egm-red-implementer`),
        followed by the 7-lens Code Critic Swarm
        (`sdd-egm-synthesizer-code-critic`).

---

## Dynamic Execution Modes & Routing

The skill dynamically activates one of 4 operational modes based on developer input and workspace state:

* **Mode 1 (Ambient Milestone Status & Routing)**: Activated when invoked with no arguments or general status queries (e.g., *"What should I do next?"*, *"status"*, *"next step"*, *"Where are we?"*).
* **Mode 2 (Conceptual & Architectural Tutoring)**: Activated for architectural or conceptual inquiries regarding SDD-EGM principles (e.g., *"Why are design.md and spec.md separate?"*, *"Explain Elephant vs Goldfish memory"*, *"How does Red-Green TDD work?"*).
* **Mode 3 (Fast Command Reference & Parameter Guidance)**: Activated for syntax, cheatsheet, or command reference queries (e.g., *"How do I run review?"*, *"What are the flags for draft?"*, *"Command cheatsheet"*).
* **Mode 4 (Documentation Health & Diagnostic Audit)**: Activated for integrity inspection queries (e.g., *"audit"*, *"doctor"*, *"Check spec health"*, *"broken links"*).

**Intent Fallback Rule**: If an incoming query cannot be unambiguously mapped to Modes 2–4, `/sdd-egm:sdd-egm-guide` defaults to activating Mode 1 while providing a contextual conversational answer to the developer's query.

### Docroot & Plugin-Root Discovery

1.  **Docroot Resolution**: `/sdd-egm:sdd-egm-guide` discovers `{openspec_root}` by
    inspecting `docs/openspec/` with fallback to `.openspec/` (defaulting to
    `docs/openspec/`), or `<subproject>/docs/openspec/` with fallback
    `<subproject>/.openspec/` when scoped to a subproject in a monorepo. When
    running Modes 1 or 4 and neither directory exists, follow the Greenfield
    Zero-State rule (Mode 1) or halt with an actionable error (Mode 4).
2.  **Plugin-Root Resolution**: The plugin root is `${CLAUDE_PLUGIN_ROOT}`.
    Always reference plugin documentation via `${CLAUDE_PLUGIN_ROOT}/docs/...` and
    `${CLAUDE_PLUGIN_ROOT}/README.md` rather than relative `docs/...` paths inside the
    user's repository.

---

## Mode 1: Dynamic Workspace Status Inspector & Milestone Router

### 1. SDD Lifecycle Router & Status Resolution

`/sdd-egm:sdd-egm-guide` Mode 1 recognizes the SDD lifecycle across roadmap, standalone, and greenfield modes:

#### Architecture Brief Inspection & Status Routing:

1. **Explicit `sdd_status: DRAFT`**:
    -   If `{openspec_root}/architecture_brief.md` declares `sdd_status: DRAFT`,
        recommend `/sdd-egm:sdd-egm-architect-review`.
2. **Explicit `sdd_status: HARDENED`**:
    -   If `{openspec_root}/architecture_brief.md` declares
        `sdd_status: HARDENED`, evaluate cut milestones in Section 5 and route
        to the earliest unblocked subsystem cut under
        `/sdd-egm:sdd-egm-draft-and-discuss <cut>` (or downstream review/spec/apply
        commands).
3. **Misspelled Status Frontmatter Guard**:
    -   If `sdd_status` frontmatter is present in `architecture_brief.md` but is
        neither `DRAFT` nor `HARDENED` (e.g. `DARFT`, `UNKNOWN`), classify the
        workspace state as `WORKSPACE_INCONSISTENT`, suppress slash command
        recommendations, and output an actionable diagnostic directing the user
        to fix the misspelled status.
4.  **4-Tier Brownfield Status Fallback Hierarchy**: When `sdd_status`
    frontmatter is absent in `architecture_brief.md`:
    -   **Tier 1 (Deliverables Detected -> HARDENED)**: If
        `{openspec_root}/specs/` contains at least one cut directory with
        milestone deliverables (`design.md` or `spec.md`), infer status as
        `HARDENED` and route to the earliest unblocked cut.
    -   **Tier 2 (Candidate Cuts Declared -> DRAFT)**: If
        `{openspec_root}/specs/` is empty or absent, but Section 5 declares
        candidate cuts, infer status as `DRAFT` and route to
        `/sdd-egm:sdd-egm-architect-review`.
    -   **Tier 3 (No Deliverables, No Cuts -> WORKSPACE_INCONSISTENT)**: If
        `{openspec_root}/specs/` is empty or absent and Section 5 declares zero
        candidate cuts, classify workspace state as `WORKSPACE_INCONSISTENT`,
        suppress recommendations, and direct the user to run
        `/sdd-egm:sdd-egm-architect` to resume drafting.
5.  **Missing Architecture Brief Handling & State Classification**:
    -   **Standalone Spec Suite (`STANDALONE_SPEC_SUITE`)**:
        -   When `architecture_brief.md` is absent entirely while
            `{openspec_root}/specs/` contains cut directories, classify
            workspace state as `STANDALONE_SPEC_SUITE`.
        -   Never flag `WORKSPACE_INCONSISTENT` on standalone spec suites.
        -   Inspect each cut directory:
        *   If `spec.md` exists: evaluate verification status or recommend
            `/sdd-egm:sdd-egm-spec-apply <cut>`.
        *   If `design.md` exists: check `goldfish_review_report.md`; if
            unreviewed or has open blockers, recommend `/sdd-egm:sdd-egm-review <cut>`;
            if clean, recommend `/sdd-egm:sdd-egm-spec <cut>`.
        *   If only `.design_draft.md` or directory exists: recommend
            `/sdd-egm:sdd-egm-draft-and-discuss <cut>`.
        -   **Topological Dependency Resolution**: Parse `sdd_depends_on` from
            `design.md` YAML frontmatter (falling back to `.design_draft.md` if
            `design.md` does not yet exist).
        *   If a declared prerequisite slug does not correspond to an existing
            directory in `{openspec_root}/specs/`, emit a
            `MISSING_DEPENDENCY: <slug>` warning and treat the missing
            prerequisite as unblocking (to prevent permanent routing livelock).
        *   Prioritize candidate cuts that are in-progress (`design.md` or
            `spec.md` exists) ahead of unstarted cuts. Deterministic
            tie-breaker: lexicographical sorting by directory name.
    -   **Greenfield Zero-State (`GREENFIELD_ZERO_STATE`)**:
        -   When both `architecture_brief.md` and `{openspec_root}/specs/` are
            absent (or contain zero cuts):
        -   Classify workspace state as `GREENFIELD_ZERO_STATE`.
        -   Present dual greenfield pathways:
        *   **Multi-Cut Architecture Systems**: Recommend
            `/sdd-egm:sdd-egm-architect "<idea>"`.
        *   **Single Features / Standalone Capabilities**: Recommend
            `/sdd-egm:sdd-egm-draft-and-discuss "<intent>"`.

### 2. Section 5 Cut Discovery, Sentinel Normalization & Archetype Resolution

*   **Section 5 Discovery & Ad-Hoc Cuts**: Locate Section 5
    (`Candidate Subsystem Cuts` /
    `Candidate Subsystem DAG Cuts & Execution Roadmap`) in
    `architecture_brief.md` and parse declared cuts in linear declaration order
    along with `* Depends on:` / `**Depends on:**` items. Cross-reference
    physical directories in `{openspec_root}/specs/` against Section 5 and
    surface any unlinked cut directory (such as ad-hoc cuts or unpromoted
    `.design_draft.md`) under `## Ad-Hoc / In-Progress Standalone Cuts`.
* **Sentinel Dependency Normalization**: Split comma-separated prerequisites on commas, strip whitespace and quotes/backticks, and discard empty tokens or sentinels in `{"None", "none", "N/A", "n/a", "null", "nil", "-", "[]"}` (evaluating to `[]` when no non-sentinel slugs remain).
*   **Archetype Resolution Hierarchy**: Inspect in priority order: (1)
    `{openspec_root}/specs/<cut_slug>/spec.md` `sdd_cut_archetype`, (2)
    `design.md` `sdd_cut_archetype`, (3) Section 5 `Archetype:` entry, (4)
    default `module`.

### 3. 7-Column Mode 1 Status Table & Milestone Deliverable Auditing

Format the Mode 1 workspace status table using this 7-column Markdown schema (Column 2 is `Archetype`, Column 7 is `Next Slash Command`):

| Subsystem Cut | Archetype | Discussion | Design | Spec | Applied | Next Slash Command |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| <cut_slug> | <archetype> | <disc_status> | <design_status> | <spec_status> | <apply_status> | <recommendation> |

Inspect `{openspec_root}/specs/<cut_slug>/` for each row:

1. **Discussion (Column 3)**: `[DONE]` / `[CONSOLIDATED]` if `design.md` exists on disk; `[IN_PROGRESS]` if `.design_draft.md` is active; `[TODO]` otherwise.
2. **Design (Column 4)** (cascading priority):
   * `[DONE]` if `spec.md` exists on disk, `Status: Approved` is declared in `design.md`, or `goldfish_review_report.md` reports `sdd_review_verdict: PASSED`.
   * `[NEEDS_REVISION]` if `goldfish_review_report.md` reports `sdd_review_verdict: BLOCKED` without `Status: Approved`.
   * `[PROPOSED]` if `design.md` exists without a review report or approval marker.
   * `[DRAFT]` if `sdd_status: DRAFT` is declared in `design.md` or `.design_draft.md` is active.
   * `[TODO]` if `design.md` is absent.
3. **Spec (Column 5)**: `[DONE]` if `spec.md` exists on disk; `[TODO]` if absent.
4. **Applied (Column 6)**: `[DONE]` if `spec.md` declares `sdd_status: VERIFIED` (the universal authoritative completion condition); `[EVAL_PEND]` if `spec.md` declares `sdd_status: EVAL_PENDING` (offline unit tests and linters passed, live eval verification pending); `[PENDING]` if `spec.md` declares any other `sdd_status` (e.g. `DRAFT`: not yet applied, or a blocked run); `[TODO]` if `spec.md` is absent.

### 4. Prerequisite Routing, Deadlock Circuit Breaker & Terminal Completion

*   **Undeclared Prerequisite Rejection**: If any cut references a prerequisite
    slug `s` not declared in Section 5 of `architecture_brief.md`, format Column
    7 as `Blocked (invalid prerequisite: <s>)` and output an immediate
    diagnostic alert.
* **Blocked Cuts & EVAL_PENDING DAG Unblocking**: Both `sdd_status: VERIFIED` and `sdd_status: EVAL_PENDING` (`sdd_status in {"VERIFIED", "EVAL_PENDING"}`) in `spec.md` satisfy roadmap DAG prerequisite completion to unblock downstream dependent cuts. If any normalized prerequisite cut has not yet reached `sdd_status in {"VERIFIED", "EVAL_PENDING"}`, format Column 7 as `Blocked (waiting on: <unmet_prereqs>)` and suppress actionable commands.
* **Unblocked Cuts**: When all prerequisites are complete (`sdd_status in {"VERIFIED", "EVAL_PENDING"}`), Column 7 displays:
  * Design `[TODO]` or `.design_draft.md` in progress: `/sdd-egm:sdd-egm-draft-and-discuss <cut_slug>`
  * Design `[PROPOSED]` or `[NEEDS_REVISION]`: `/sdd-egm:sdd-egm-review <cut_slug>`
  * Design `[DONE]` and Spec `[TODO]`: `/sdd-egm:sdd-egm-spec <cut_slug>`
  * Spec `[DONE]` and Applied is `[TODO]` or `[PENDING]`: `/sdd-egm:sdd-egm-spec-apply <cut_slug>`
  * Spec `[DONE]` and Applied is `[EVAL_PEND]` (`sdd_status: EVAL_PENDING`): `Complete (eval pending: /sdd-egm:sdd-egm-spec-apply <subsystem_id>)` (substituting the cut's `<cut_slug>` / `<subsystem_id>`)
  * Spec `[DONE]` and Applied is `[DONE]` (`sdd_status: VERIFIED`): `Complete`
  Below the table, recommend the next slash command for the single earliest unblocked cut in Section 5 declaration order (or topologically resolved standalone order) that has not yet reached `[DONE]` or `[EVAL_PEND]` (or surface the `/sdd-egm:sdd-egm-spec-apply <subsystem_id>` promotion command when only `[EVAL_PEND]` cuts remain).
*   **Deadlock Circuit Breaker**: If uncompleted cuts remain in Section 5 but
    zero candidate cuts are unblocked (e.g., circular prerequisites), suppress
    slash command recommendations, format Column 7 as Blocked, output a clinical
    diagnostic identifying the exact cycle or unresolved slugs, and direct the
    engineer to repair `Depends on:` in Section 5 of `architecture_brief.md`.
* **Terminal Project Completion**: When all declared cuts reach Applied `[DONE]`, display `Complete` in Column 7 across all rows, suppress slash command recommendations, emit a completion banner, and direct the engineer to run the project's full test suite or `/sdd-egm:sdd-egm-guide audit`. If all declared cuts are in `{"VERIFIED", "EVAL_PENDING"}` with one or more `[EVAL_PEND]` rows, render `Complete (eval pending: /sdd-egm:sdd-egm-spec-apply <subsystem_id>)` in Column 7 for each `[EVAL_PEND]` row and prompt the engineer to run `/sdd-egm:sdd-egm-spec-apply <subsystem_id>` with live credentials to promote those cuts to `VERIFIED`.

---

## Mode 2: Conceptual & Architectural Tutoring

**Trigger**: Activated for conceptual inquiries regarding SDD-EGM architecture, design philosophy, or verification mechanisms.

**Execution Steps**:

1.  Answer the developer's conceptual inquiry using the **Foundational Tenets**
    (Items 1–5 above: Elephant vs. Goldfish 8-skill / 38-subagent partitioning,
    `design.md` vs. `spec.md` separation, 10-lens architecture review,
    8-Goldfish design review, and hermetic Red-Green TDD with SHA-256 test
    locking).
2. Link to `{openspec_root}/specs/`, `"${CLAUDE_PLUGIN_ROOT}/docs/cheatsheet.md"`, `"${CLAUDE_PLUGIN_ROOT}/docs/troubleshooting.md"`, and `"${CLAUDE_PLUGIN_ROOT}/README.md"`. The workflow guides are not installed with the plugin; for those, refer the developer to the `docs/` folder of https://github.com/google/sdd-egm.

---

## Mode 3: Fast Command Reference & Parameter Guidance

**Trigger**: Activated for syntax or cheatsheet inquiries (e.g., *"How do I run sdd-egm-review?"*, *"Command cheatsheet"*).

**Execution Steps**:

1. **Render Concise Command Card**:
    *   Provide exact invocation syntax, parameter definitions (`<cut>` /
        `<subsystem_slug>`), input prerequisites, and generated output
        deliverables across all 8 skills and 38 subagents.
2. **Reference Command Matrix**:
    *   Read and refer to `"${CLAUDE_PLUGIN_ROOT}/docs/cheatsheet.md"` (and
        `"${CLAUDE_PLUGIN_ROOT}/docs/troubleshooting.md"` when troubleshooting an
        error).
3. **Permission Setup**:
    *   When asked about permission prompts or unattended runs, explain that Bash commands (tests, linters, plugin scripts, version control), web searches, page fetches, file writes and edits, and reads of plugin files prompt until they are allowed in Claude Code settings, and point to `"${CLAUDE_PLUGIN_ROOT}/README.md"` ("Permissions" under Install & Setup) for the rules to add.

---

## Mode 4: Documentation Health & Diagnostic Audit

**Trigger**: Activated for diagnostic queries (`"audit"`, `"doctor"`,
`"check health"`, `"broken links"`, `"stuck"`).

**Execution Steps**:

1.  **Audit Documentation & Lock Integrity**: Inspect `{openspec_root}` (and any
    `.test_lock.json` in workspace root) and emit a structured report detailing:
    *   **Docroot Inspected**: Path to `{openspec_root}`.
    *   **Orphaned Directories & Unpromoted Drafts**: Subdirectories under
        `specs/` not declared in `architecture_brief.md` Section 5, plus any
        unpromoted `.architecture_brief_draft.md` or `specs/*/.design_draft.md`
        working drafts.
    *   **Broken Cross-References**: Itemized broken Markdown relative links or
        missing referenced spec paths.
    *   **Dependency Integrity**: Cyclic dependencies or invalid dependency
        slugs in Section 5.
    *   **Test Lock State**: If `.test_lock.json` exists, treat it as healthy
        when a cut is at `sdd_status: EVAL_PENDING` (note that it is retained
        intentionally), and flag it as a stale-lock discrepancy only when no cut
        is `EVAL_PENDING` (suggesting `sdd_egm_test_lock.py unlock`).
    *   **Candidate Remediation Actions**: Concrete, copy-pasteable commands or
        file edits to resolve detected discrepancies.
2.  **Clean-Pass Banner**: If zero discrepancies are detected (an intentional
    `EVAL_PENDING` lock is not a discrepancy), Mode 4 SHALL output the exact
    clean-pass banner: `🟢 Documentation Health: PASS — 0 orphaned spec
    directories or unpromoted drafts, 0 broken cross-references, 0 dependency
    cycles or invalid slugs, 0 stale test locks.`
