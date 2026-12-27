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

# $sdd-egm-architect-review: Dedicated Goldfish Review Swarm Orchestrator & Architecture Hardening Engine

**Codex invocation & subagent dispatch**: Invoke `$sdd-egm-architect-review` or select it in `/skills`. Resolve `<plugin_root>` three levels above this `SKILL.md`.

* **Fresh context**: Use general-purpose `spawn_agent`: `fork_turns: "none"` (V2) or `fork_context: false` (V1), never both. If exposed, give each attempt a unique `task_name` (`[a-z0-9_]+`). Begin each prompt with `Read and follow <plugin_root>/agents/<agent_name>.md before inspecting targets. PluginRoot: <plugin_root>` using absolute paths. Stop if fresh context or automatic result delivery is unavailable.
* **Model tiers**: Honor user and host settings. Without required explicit opt-in, inherit. Otherwise, if `spawn_agent` allows `model`, select the user's lighter ID or a clearly lighter model (prefer `gpt-6.2-sol` under Astra) from the live catalog (`list_agent_models` if needed). Only then pass `LighterModel: <id>` and supported `ReviewerEffort: high` (or user preference) in the synthesizer preamble for light reviewers. Omit unsupported overrides.
* **Synthesizers only**: Default to no overrides. Put `HeavyRoute: inherit` in each synthesizer preamble, outside reviewed content. Before each launch check the host's exact current main model ID and active effort (if exposed, use Code Mode `exec`: `text((await tools.codex_settings__list({})).reasoning_effort)`). Never guess from defaults, aliases or files. Only if both are current, `LighterModel` is lighter and `spawn_agent` permits both listed model/effort pairs at both levels, launch with that lighter `model`, `reasoning_effort: xhigh` and replace the preamble route with `HeavyRoute: restore <id> <effort>` using the main pair. If uncertain, stale or unsupported, inherit. On confirmed pre-launch incompatibility only, disclose and retry once with the default route and no synthesizer overrides. Keep only supported lighter-reviewer settings.
* **Remediator**: With the selected lighter ID, use it for `sdd_egm_remediator_architect` (`MUTATE` and `FINALIZE`) with `reasoning_effort: xhigh` (else `high` if supported, else omit effort). Honor user preferences. Only on confirmed pre-launch incompatibility retry once without rejected effort or both fields for a rejected model. Report fallback.
* **Completion**: For dependent work, not independent triage questions, await this attempt's final reply via `wait_agent` (V1 `targets`, V2 only `timeout_ms`) or host notifications. A launch, progress message, timeout, user input or sibling result isn't completion. Never retry pending work or use stale reports. On terminal failure stop; for writers follow Stage 4 recovery. Use `close_agent` only on finished threads when exposed.

**Usage:** `$sdd-egm-architect-review`

---

## Overview

Review `{openspec_root}/architecture_brief.md` with 10 Goldfish. Triage all four tables in chat, delegating each decision to the sole writer `sdd_egm_remediator_architect`. Decisions go in `architecture_triage_log.md`, not the brief. Check concordance before hardening. Re-reviews append to `goldfish_architect_report.md` using a monotonic `InitialFindingIdSeed`.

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
   * Define `TriageLog = "{openspec_root}/architecture_triage_log.md"`.
2. **Dynamic Plugin-Root Resolution**:
   * Resolve `<plugin_root>` by ascending 3 directory levels from the discovered absolute path of this skill file (`<plugin_root>/skills/sdd-egm-architect-review/SKILL.md`); never substitute files from the user's repository for bundled plugin personas or scripts.
   * Commands invoking local scripts must execute via absolute paths: `python3 "<plugin_root>/scripts/<script>.py"`. Bare relative path execution is prohibited.

---

## Workflow Stages

### Stage 1: Brief Ingestion, Validation & Dispatch Payload Construction

1. **Document Ingestion & Validation**:
   * Read `{openspec_root}/architecture_brief.md`.
   * If `{openspec_root}/architecture_brief.md` does not exist, halt immediately and direct the developer to run `$sdd-egm-architect "<idea>"`.
   * Extract architectural brief fields:
     - `Hypothesis`: Extracted from Section 1 (`## 1. Executive Summary & Core Tenets`).
     - `CandidateCuts`: Extracted from Section 5 headings (`### Cut: ...`).
     - `CutArchetypes`: Extracted from each Section 5 cut's `* **Archetype:**` bullet (`module`, `container_service`, or `infra`).
   * **Malformed Brief Check**: If `Hypothesis`, `CandidateCuts`, or per-cut `Archetype:` declarations are missing, unparseable, or malformed, halt execution immediately with an actionable diagnostic before dispatching the review swarm.
   * **Triage Log Preflight**: Once the brief passes these checks, run:
     ```bash
     python3 "<plugin_root>/scripts/sdd_egm_triage_log.py" --brief "{openspec_root}/architecture_brief.md"
     ```
     It creates `TriageLog` if missing, and moves decision rows that an older brief keeps in Section 4 into it, leaving a link there. On a non-zero exit, halt and show its output.
2. **Monotonic Finding ID Seed Calculation & Dispatch Payload Construction**:
   * Inspect existing `TargetArtifact` (`{openspec_root}/goldfish_architect_report.md`) on disk if present.
   * On Iteration 1 when `TargetArtifact` does not exist or contains zero findings, `InitialFindingIdSeed` evaluates to `1`.
   * On Iteration N >= 2, scan all existing findings across prior iterations in `TargetArtifact` and calculate `InitialFindingIdSeed` as `max(RSK-XXX) + 1`.
   * Construct the review dispatch payload for `sdd_egm_synthesizer_architect`:
     - `PluginRoot`: `<plugin_root>`
     - `TargetFile`: `{openspec_root}/architecture_brief.md`
     - `TargetArtifact`: `{openspec_root}/goldfish_architect_report.md`
     - `TriageLog`: `{openspec_root}/architecture_triage_log.md`
     - `InitialFindingIdSeed`: Calculated monotonic integer seed (`1` on Iteration 1, `max(RSK-XXX) + 1` on Iteration N >= 2).

---

### Stage 2: Unconditional 10-Lens Review Swarm Dispatch

1. **Unconditional Full Swarm Dispatch**:
   * Launch `sdd_egm_synthesizer_architect` via fresh-context `spawn_agent`, prepending the `<plugin_root>/agents/sdd_egm_synthesizer_architect.md` persona preamble and passing `PluginRoot`, `TargetFile`, `TargetArtifact`, `TriageLog`, and `InitialFindingIdSeed`.
   * The synthesizer coordinates the 10 canonical Goldfish review lenses unconditionally.
   * Resuming partial review states or skipping lenses without explicit human re-run intent is prohibited.
2. **Synthesizer Report Emission (Append-Only Multi-Iteration Persistence)**:
   * The synthesizer audits the architectural brief across all 10 lenses and writes `TargetArtifact` (`{openspec_root}/goldfish_architect_report.md`) on disk with findings segregated into 4 tables:
     1. `Macro Architecture`
     2. `Candidate Cut Deferrals`
     3. `Relitigations`
     4. `Minor Formatting`
   * **Append-Only Guarantee (Never Overwrite Prior Iterations)**: On Iteration N >= 2, `goldfish_architect_report.md` MUST NOT be overwritten or truncated. The synthesizer updates only the top-level YAML frontmatter (`sdd_iteration`, `sdd_review_verdict`, `sdd_timestamp`, `responsive_agents`, `dropped_agents`), preserves all prior iteration tables, breakdowns, and recorded human dispositions byte-for-byte, and appends `## Iteration N Review Findings` seeded at `InitialFindingIdSeed`.
   * It returns the completed report to the orchestrator in its final reply.

---

### Stage 3: Chat-Native Executive Triage

1. **Ingest Report & Chat-Native Presentation**:
   * Read the active iteration's full `#### RSK-XXX` breakdowns from `{openspec_root}/goldfish_architect_report.md` on disk as needed, and present findings for the active iteration directly in chat using GitHub-flavored Markdown across the 4 segregated tables, along with severity counts (🔴 **Blockers**, 🟡 **Majors**, 🟢 **Nits**) and a direct link to `{openspec_root}/goldfish_architect_report.md`.
   * **Modal Tool Prohibition**: The orchestrator is prohibited from invoking interactive UI modal tools (`request_user_input`). All triage interaction takes place via standard chat messages.
2. **Executive Blocker Visibility & Non-Blocking Partial Dispatch**:
   * **Highlight Blockers**: Prominently display unresolved 🔴 Blocker findings in chat to ensure executive awareness and prioritize attention.
   * **Non-Blocking Partial Dispatch & Arbitrary Triage Ordering**: Unresolved 🔴 Blockers govern promotion to `sdd_status: HARDENED` and downstream `$sdd-egm-draft-and-discuss` handoff (Stage 5), NOT active triage flow. Engineers may triage findings in any order; enqueue confirmed dispositions as received, even while blockers remain open (Stage 4).
3. **On-Disk Triage Recording**:
   * Persist confirmed decisions through the Stage 4 writer as soon as it is free, not just at the end of the walkthrough.
   * No intermediate ledger files are created or read on disk; triage state is maintained directly in `goldfish_architect_report.md`, `architecture_triage_log.md`, and `architecture_brief.md` via in-memory `ArchitectureRemediationTask` payloads.
4. **Faithful Goldfish Reporting, Proactive Skepticism & Transparent Batching**:
   * **Initial triage**: Show the four-table overview, including any research coverage note, and the three triage options. Wait for the choice before walking findings.
   * **Self-contained question**: In chat, give the ID, severity and lens. Quote or paraphrase the affected text, explain the concrete failure and proposed safeguard, then give your independent recommendation, rationale and exact proposed edit if accepted. Never require opening a file or following bare line numbers to decide. Stress-test cut boundaries, DAG consistency, completed cuts, YAGNI and realistic threats.
   * **Proactive Upfront Scan (Architectural/Product Decisions vs. Low-Level Mechanics & Trust-Model Over-Engineering)**: When summarizing open findings or stepping through Focused Walkthrough (Option 2), proactively separate genuine architectural, product, governance, or operational decisions from low-level implementation/doc minutiae and over-engineered adversarial/trust-boundary guardrails (such as heavy defensive gates, identity pinning, or operator-override friction proposed for a small trusted internal team), flagging over-engineered controls upfront with a pragmatic `REJECT` or lightweight recommendation rather than dragging the engineer into heavy debates. (In Option 3 Detailed Walkthrough, still step through Table 1 and Table 2 one-by-one while applying the same skeptical trust-model and YAGNI recommendations.)
   * Provide an opinionated clinical recommendation (`ACCEPTED`, `ACCEPTED (MODIFIED)`, `DEFERRED_TO_CUT: <target_cut>`, or `REJECTED`) with concrete technical rationale and the exact proposed edit to `architecture_brief.md` when accepted.
   * **Explicit Per-Finding Batch Presentation**: Whenever proposing any batch for confirmation, display **every individual finding ID (`RSK-XXX`)** alongside a clear plain-English summary of what is actually wrong and its proposed disposition—never hide findings behind vague group counts or partial examples.
   * **Plain-Chat Triage Rule**: All triage menus, finding breakdowns, dual-lens evaluations, and resolution options MUST be printed directly into the visible chat transcript as standard Markdown so the engineer can decide every finding without opening the underlying files.
5. **Three-Path Executive Triage Modes**:
   Render the 3 interactive triage options in chat and wait for the engineer's choice before walking findings:
   * **Option 1: Upfront Batching**:
     - Automated default dispositions:
       - Table 2 (`Candidate Cut Deferrals`) mapped to `DEFERRED_TO_CUT: <target_cut>`
       - Table 3 (`Relitigations`) mapped to `REJECTED`
       - Table 4 (`Minor Formatting`) mapped to `ACCEPTED`
     - Table 1 (`Macro Architecture`) and all 🔴 Blocker findings are presented for explicit human review and disposition.
     - Submit the confirmed batch through Stage 4; wait for the drain before finalization.
   * **Option 2: Focused Walkthrough (Recommended)**:
     - Interactive turn-by-turn resolution stepping **one-by-one** through **all Table 1 (`Macro Architecture`) findings (all severities, including substantive 🟢 Nits)** and **Table 2 (`Candidate Cut Deferrals`) 🔴 Blockers and 🟡 Majors**, with dual-lens orchestrator skepticism stress-tests.
     - Use the **Pipelined Walkthrough** in Stage 4.
     - Concludes with an executive confirmation table batch-resolving **only** remaining **Table 2 🟢 Nits** (`DEFERRED_TO_CUT: <target_cut>`), **Table 3 Relitigations** (`REJECTED`), and **Table 4 Minor Formatting** (`ACCEPTED`); enqueue once confirmed.
   * **Option 3: Detailed Walkthrough**:
     - Exhaustive turn-by-turn resolution stepping **one-by-one** through **every finding in Table 1 (`Macro Architecture`) and Table 2 (`Candidate Cut Deferrals`)—including all substantive 🟢 Nits**—with dual-lens orchestrator skepticism, using the **Pipelined Walkthrough**.
     - Concludes with an executive confirmation table batch-resolving **only Table 3 Relitigations (`REJECTED`) and Table 4 Minor Formatting (`ACCEPTED`)**; enqueue once confirmed.
     - **Detailed Walkthrough**: Never group Table 1 or 2 for approval. Only Tables 3 and 4 may share a concluding confirmation. Separately confirmed decisions can share a write.

---

### Stage 4: Queued Decisions & Single-Writer Remediation

1. **Remediator Launch & Streaming `ArchitectureRemediationTask` Dispatch**:
   * Launch a fresh `sdd_egm_remediator_architect` via fresh-context `spawn_agent` for each `ArchitectureRemediationTask` envelope (`action: "MUTATE"` and `triage_decisions: [...]`), prepending the `<plugin_root>/agents/sdd_egm_remediator_architect.md` persona preamble ahead of that payload. Match its final reply to this launch.
   * **Mandatory Remediator Delegation**: `sdd_egm_remediator_architect` runs as a fresh-context `spawn_agent` subagent (`fork_context: false` or `fork_turns: "none"`, reading `<plugin_root>/agents/sdd_egm_remediator_architect.md`)—invoke it directly via `spawn_agent`, and NEVER bypass delegation during triage to edit `architecture_brief.md`, `architecture_triage_log.md`, or `goldfish_architect_report.md` directly.
   * Dispatch payload contains:
     - `target_document`: `{openspec_root}/architecture_brief.md`
     - `target_report`: `{openspec_root}/goldfish_architect_report.md`
     - `target_triage_log`: `{openspec_root}/architecture_triage_log.md`
     - `subsystem_slug`: Target cut slug or JSON `null`
     - `action`: `"MUTATE"` (include `batch_id`) or `"FINALIZE"` (terminal audit)
     - `triage_decisions`: Ordered list of decision records with `finding_id`, `severity`, `summary_hazard`, `reporting_lens`, `table_name`, `disposition`, `resolution`, `target_section`, `invariant`, `target_cut` (empty list `[]` for `action: "FINALIZE"`). Send `DEFERRED_TO_CUT` with the slug in `target_cut`.
2. **Single-Writer Serialization**:
   * All mutations across `goldfish_architect_report.md`, `architecture_triage_log.md`, and `architecture_brief.md` are strictly serialized: at most one `sdd_egm_remediator_architect` subagent runs at a time (`0 <= C_active <= 1`).
   * On every `MUTATE` turn, `sdd_egm_remediator_architect` executes fresh disk re-reads of `goldfish_architect_report.md`, `architecture_triage_log.md`, and `architecture_brief.md`, updates `Disposition` and `Resolution / Invariant` across the active iteration's 4 report tables in `goldfish_architect_report.md` (preserving prior iterations untouched), appends a row to `architecture_triage_log.md` for every triage decision except `Minor Formatting` decisions and `REJECTED` relitigations (mapping `reporting_lens` directly into Column 4), updates Section 5 and the Section 3 Mermaid DAG of `architecture_brief.md`, renders deferred findings as `[DEFERRED_TO_CUT: <target_cut>]` in the report and the triage log, and emits `TurnAcknowledgment`.
   * **Pipelined Walkthrough (one writer, `N_in_flight <= 1`)**:
     - Enqueue confirmed decisions in memory in confirmation order for this target and iteration. Skip identical duplicates; clarify conflicting edits to the same ID. Queued and in-flight IDs are pending, not saved. Exclude both from open questions and concluding proposals.
     - When idle and neither paused nor blocked, immediately move all queued records into one `MUTATE`. Use fenced JSON and a fresh `batch_id` on every attempt, including pre-launch retries. Launch in the background when supported. While it runs, ask the next independent question in the same turn without waiting; keep collecting multiple answers. Never overlap writes. If background interaction is unavailable, wait for each result before asking. Wait on dependencies too.
     - Only a `TurnAcknowledgment` with `status: "ACK"` from the active writer matching `batch_id` and all finding IDs exactly once in order confirms that batch. When neither paused nor blocked, immediately flush the next batch, even mid-question. Ignore stale replies from earlier attempts; a mismatched final reply for the active attempt is a failure. No bare ACK messages: stay silent or restate the active question fully. A timeout or launch notice is not completion; never duplicate pending work.
     - On conflict, `EXECUTION_FAILURE`, malformed result or uncertain write, freeze questions and dispatch except for recovery. Preserve the active batch at the head. Hold later explicit answers separately behind it; clarify ambiguous replies. Surface affected IDs. Confirm the attempt has stopped and reconcile all target files. Never replay saved edits. Reconfirm decisions invalidated by changed premises.
     - For saved IDs missing an ACK, send a separate read-only `MUTATE` (`verify_only: true`). For partial edits stop for human repair, then verify. Resume ordinary writes only after recovery: retry only the unapplied portion of the held batch before later decisions.
     - On pause, stop all dispatch; distinguish saved, in-flight and queued IDs. On resume reconcile disk, check pending attempts and reconfirm uncertain or lost decisions. Never infer approval from silence.

3. **Contradiction Stop-and-Ask**:
   * On `SECONDARY_DECISION_REQUIRED` surface the conflict and ask for resolution. Correct the held batch in place before retrying. Only for an explicitly approved contract override, add `[OVERRIDE_CONTRADICTION]` to the affected resolution. Never override cycles, unknown cuts or completed-cut immutability.
   * For a missing `architecture_triage_log.md` with confirmed zero writes, run Stage 1 Triage Log Preflight before resuming.

4. **Drain & Finalize Session**:
   * Drain the queue, including concluding batches. Require an empty queue, no active writer and matching ACKs for all confirmed decisions before `FINALIZE`. Await final `SUCCESS` before Stage 5, rerun or handoff.
   * Launch a fresh `sdd_egm_remediator_architect` with an `ArchitectureRemediationTask` (`action: "FINALIZE"`, `triage_decisions: []`), including the verified `TurnAcknowledgment` replies for aggregation.
   * Ingest `### Remediation Summary` from `sdd_egm_remediator_architect`. If status is `SECONDARY_DECISION_REQUIRED` or `EXECUTION_FAILURE`, halt and surface the diagnostics before proceeding to Stage 5.

---

### Stage 5: Concordance Verification, Hardening & Iterative Re-Run / Downstream Handoff

1. **Pre-Hardening Concordance Lint**:
   * Execute the concordance linter:
     ```bash
     python3 "<plugin_root>/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/architecture_brief.md"
     ```
   * If the command exits non-zero, retry up to 3 times (`max_retries=3`, delay 500ms with jitter) to tolerate filesystem flush latency.
   * If the failure persists after 3 retries, halt promotion to `sdd_status: HARDENED` with an actionable diagnostic.
2. **Unresolved Blocker Gate & Session Preservation of Partial Work**:
   * **Hardening Gate**: Promotion to `sdd_status: HARDENED` and downstream `$sdd-egm-draft-and-discuss` handoff are strictly blocked if any 🔴 Blocker finding in the active iteration remains unresolved, unconfirmed, or pending on disk in `goldfish_architect_report.md`.
   * **100% Blocker Disposition Requirement**: Every 🔴 Blocker finding must receive an explicit human disposition (`ACCEPTED`, `ACCEPTED (MODIFIED)`, `REJECTED`, or `DEFERRED_TO_CUT: <target_cut>`) and have its remediation applied to disk before hardening.
   * **Session Preservation of Partial Work**: If an engineer pauses, halts, or ends a triage session while blockers or other findings remain open, all partial mutations already dispatched and applied to `architecture_brief.md`, `architecture_triage_log.md`, and `goldfish_architect_report.md` remain permanently committed on disk. Summarize the remaining unresolved findings (highlighting open 🔴 Blockers) and prompt for their resolution without rolling back applied work.
3. **Iterative Swarm Re-Run or Hardening & Downstream Handoff**:
   * Present options to the engineer once concordance passes:
     - **Iterative Swarm Re-Run (Iteration N >= 2)**: Re-run the 10-lens architecture review swarm against the updated `architecture_brief.md`. Existing iterations, finding IDs, and recorded dispositions in `goldfish_architect_report.md` are preserved byte-for-byte on disk; `InitialFindingIdSeed` is calculated as `max(RSK-XXX) + 1`, and `## Iteration N Review Findings` is appended.
     - **Hardening & Downstream Handoff (Conditioned on Zero Unresolved Blockers)**:
       * Idempotently unlink `{openspec_root}/.architecture_brief_draft.md` if present on disk.
       * Update `{openspec_root}/architecture_brief.md` frontmatter to `sdd_status: HARDENED` with a targeted edit.
       * Output confirmation of architectural brief hardening and print the next command targeting the earliest unblocked candidate cut:
         ```markdown
         `$sdd-egm-draft-and-discuss <first_cut_slug>`
         ```
       * If any 🔴 Blocker remains unresolved, suppress hardening and the `$sdd-egm-draft-and-discuss` handoff and list the blocking `RSK-XXX` IDs requiring resolution.
