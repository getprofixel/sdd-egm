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
name: sdd-egm-architect-review
disable-model-invocation: true
description: Dedicated Goldfish review swarm orchestrator and architectural brief hardening engine.
---

# /sdd-egm:sdd-egm-architect-review: Dedicated Goldfish Review Swarm Orchestrator & Architecture Hardening Engine

**Subagent dispatch**: Launch each subagent this skill names with the `Agent` tool, setting `subagent_type` to `sdd-egm:<agent name>` (for example `sdd-egm:sdd-egm-synthesizer-architect`). Each `Agent` call returns the subagent's final reply; wait for it before you continue.

**Usage:** `/sdd-egm:sdd-egm-architect-review`

---

## Overview

The `/sdd-egm:sdd-egm-architect-review` skill serves as the dedicated multi-lens review swarm orchestrator and architectural brief hardening engine for the Elephant-Goldfish Spec-Driven Development (SDD-EGM) framework.

It consumes the published architectural brief draft at `{openspec_root}/architecture_brief.md`, validates required fields, dispatches the 10-lens Goldfish review swarm via direct TargetFile dispatch contract (`TargetFile`, `TargetArtifact`, `InitialFindingIdSeed`), conducts chat-native executive triage across all 4 segregated report tables, delegates progressive dual-artifact synchronization to `sdd-egm-remediator-architect` under single-writer serialization, validates referential integrity using `sdd_egm_concordance_lint.py`, unlinks `.architecture_brief_draft.md`, and promotes the brief to `sdd_status: HARDENED`.

---

## Tone & Critical Rigor

Challenge assumptions, surface edge cases and trade-offs before agreeing, and lead with risks or gaps rather than praise. Never use validating flattery (*"great"*, *"brilliant"*, *"smart"*, *"spot-on"*, *"perfect"*) or polite apologies (*"I apologize"*, *"I am sorry"*); maintain a clinical, matter-of-fact engineering tone.

---

## Docroot & Plugin Root Discovery

1. **Docroot Resolution**:
   * Inspect the workspace directory to locate the OpenSpec docroot (`{openspec_root}`):
     - Check `docs/openspec/` first, fallback to `.openspec/`, default to `docs/openspec/` (or `<subproject>/docs/openspec/` with fallback `<subproject>/.openspec/` when scoped to a subproject in a monorepo; ask the developer if the subproject is ambiguous).
   * Define `TargetFile = "{openspec_root}/architecture_brief.md"`.
   * Define `TargetArtifact = "{openspec_root}/goldfish_architect_report.md"`.
2. **Plugin Root**:
   * The plugin root is `${CLAUDE_PLUGIN_ROOT}`.
   * Commands invoking local scripts must execute via absolute paths: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<script>.py"`. Bare relative path execution is prohibited.

---

## Workflow Stages

### Stage 1: Brief Ingestion, Validation & Dispatch Payload Construction

1. **Document Ingestion & Validation**:
   * Read `{openspec_root}/architecture_brief.md`.
   * If `{openspec_root}/architecture_brief.md` does not exist, halt immediately and direct the developer to run `/sdd-egm:sdd-egm-architect "<idea>"`.
   * Extract architectural brief fields:
     - `Hypothesis`: Extracted from Section 1 (`## 1. Executive Summary & Core Tenets`).
     - `CandidateCuts`: Extracted from Section 5 headings (`### Cut: ...`).
     - `CutArchetypes`: Extracted from each Section 5 cut's `* **Archetype:**` bullet (`module`, `container_service`, or `infra`).
   * **Malformed Brief Check**: If `Hypothesis`, `CandidateCuts`, or per-cut `Archetype:` declarations are missing, unparseable, or malformed, halt execution immediately with an actionable diagnostic before dispatching the review swarm.
2. **Direct TargetFile Dispatch Payload Construction**:
   * Construct the review dispatch payload for `sdd-egm-synthesizer-architect`:
     - `TargetFile`: `{openspec_root}/architecture_brief.md`
     - `TargetArtifact`: `{openspec_root}/goldfish_architect_report.md`
     - `InitialFindingIdSeed`: Monotonic integer seed (default `1`).

---

### Stage 2: Unconditional 10-Lens Review Swarm Dispatch

1. **Unconditional Full Swarm Dispatch**:
   * Launch `sdd-egm-synthesizer-architect` with a prompt passing `TargetFile`, `TargetArtifact`, and `InitialFindingIdSeed`.
   * The synthesizer coordinates the 10 canonical Goldfish review lenses unconditionally.
   * Resuming partial review states or skipping lenses without explicit human re-run intent is prohibited.
2. **Synthesizer Report Emission**:
   * The synthesizer audits the architectural brief across all 10 lenses and writes `TargetArtifact` (`{openspec_root}/goldfish_architect_report.md`) on disk with findings segregated into 4 tables:
     1. `Macro Architecture`
     2. `Candidate Cut Deferrals`
     3. `Relitigations`
     4. `Minor Formatting`
   * It returns the completed report to the orchestrator in its final reply.

---

### Stage 3: Chat-Native Executive Triage

1. **Chat-Native Presentation**:
   * Present findings directly in chat using GitHub-flavored Markdown across the 4 segregated tables.
   * **Modal Tool Prohibition**: The orchestrator is prohibited from invoking interactive UI modal tools (`AskUserQuestion`). All triage interaction takes place via standard chat messages.
   * **Self-Contained, Actionable Presentation (Override CLI Brevity)**: Override default terminal brevity so the engineer can decide every finding in chat without opening `architecture_brief.md` or `goldfish_architect_report.md`. Never write terse line-number shorthand; on the initial Stage 3 turn render the 4-table overview and the 3 triage mode options and wait for the engineer's choice before walking findings, and for every triaged finding quote or paraphrase the current brief text, explain the concrete hazard, state your recommended disposition, and show the exact proposed edit.
2. **Triage Modes**:
   * **Option 1 (Selective Upfront Batching / Batch Triage)**: Batches all synthesized review findings across all 4 tables in chat with proposed default dispositions (`ACCEPTED`, `ACCEPTED (MODIFIED)`, `REJECTED`, `DEFERRED_TO_CUT: <target_cut>`), enabling single-turn confirmation or inline adjustments.
   * **Option 2 (Focused Walkthrough)**: Evaluates Blockers and Majors turn-by-turn while batching Nits and minor formatting.
   * **Option 3 (Detailed Walkthrough)**: Evaluates all findings one by one across all 4 tables.
3. **Unresolved Blocker Check**:
   * Promotion to `sdd_status: HARDENED` is strictly blocked if any finding with severity `BLOCKER` remains unresolved, unconfirmed, or pending in triage. The orchestrator must halt and request resolution.

---

### Stage 4: Single-Writer Progressive Remediation Delegation

1. **Remediator Tasking**:
   * Format confirmed triage decisions into an `ArchitectureRemediationTask` payload and launch `sdd-egm-remediator-architect` with that payload as its prompt.
   * Dispatch payload contains:
     - `target_document`: `{openspec_root}/architecture_brief.md`
     - `target_report`: `{openspec_root}/goldfish_architect_report.md`
     - `subsystem_slug`: Target cut slug or `None`
     - `triage_decisions`: Ordered list of decision records with `finding_id`, `severity`, `summary_hazard`, `reporting_lens`, `table_name`, `disposition`, `resolution`, `target_section`, `invariant`, `target_cut`.
2. **Single-Writer Serialization**:
   * All mutations across `goldfish_architect_report.md` and `architecture_brief.md` are strictly serialized: at most one `sdd-egm-remediator-architect` runs at a time ($$0 \le C_{\text{active}} \le 1$$).
   * `sdd-egm-remediator-architect` applies dispositions and resolutions across all 4 report tables in `goldfish_architect_report.md` and synchronizes `architecture_brief.md`.
   * The remediator appends a Section 4 row to `architecture_brief.md` for every triage decision except `Minor Formatting` decisions and `REJECTED` relitigations, mapping `reporting_lens` directly into Column 4, and updates Section 5 and Section 3 Mermaid DAG.
   * Deferred findings render as `[DEFERRED_TO_CUT: <target_cut>]` across both documents.
3. **Remediator Return Inspection**:
   * Ingest `### Remediation Summary` from `sdd-egm-remediator-architect`.
   * If status is `SECONDARY_DECISION_REQUIRED`, halt immediately, present the escalated conflict details, and solicit secondary developer instructions. Then launch a fresh `sdd-egm-remediator-architect` with the revised `ArchitectureRemediationTask`.

---

### Stage 5: Concordance Verification, Hardening & Downstream Handoff

1. **Pre-Hardening Concordance Lint**:
   * Execute the concordance linter:
     ```bash
     python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/architecture_brief.md"
     ```
   * If the command exits non-zero, retry up to 3 times (`max_retries=3`, delay 500ms with jitter) to tolerate filesystem flush latency.
   * If the failure persists after 3 retries, halt promotion to `sdd_status: HARDENED` with an actionable diagnostic.
2. **Ephemeral Draft Cleanup**:
   * Idempotently unlink `{openspec_root}/.architecture_brief_draft.md` if present on disk.
3. **Lifecycle Promotion to HARDENED**:
   * Update `{openspec_root}/architecture_brief.md` frontmatter to `sdd_status: HARDENED` with a targeted edit.
4. **Downstream Handoff**:
   * Output confirmation of architectural brief hardening and print the next command, targeting the earliest unblocked candidate cut:
     ```markdown
     `/sdd-egm:sdd-egm-draft-and-discuss <first_cut_slug>`
     ```
