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
name: sdd-egm-review
disable-model-invocation: true
description: 8-Goldfish technical design review swarm. Dispatches parallel specialist reviewers across macro architecture, execution details, and operability, aggregating prioritized findings into structured executive triage (fast-path batching or interactive multi-turn walkthroughs).
---

# $sdd-egm-review: Concurrent 8-Goldfish Review Swarm & Executive Triage

**Codex invocation & subagent dispatch**: Invoke `$sdd-egm-review` or select it in `/skills`. Resolve `<plugin_root>` three levels above this `SKILL.md`.

* **Fresh context**: Use general-purpose `spawn_agent`: `fork_turns: "none"` (V2) or `fork_context: false` (V1), never both. If exposed, give each attempt a unique `task_name` (`[a-z0-9_]+`). Begin each prompt with `Read and follow <plugin_root>/agents/<agent_name>.md before inspecting targets. PluginRoot: <plugin_root>` using absolute paths. Stop if fresh context or automatic result delivery is unavailable.
* **Model tiers**: Honor user and host settings. Without required explicit opt-in, inherit. Otherwise, if `spawn_agent` allows `model`, select the user's lighter ID or a clearly lighter model (prefer `gpt-6.2-sol` under Astra) from the live catalog (`list_agent_models` if needed). Only then pass `LighterModel: <id>` and supported `ReviewerEffort: high` (or user preference) in the synthesizer preamble for light reviewers. Omit unsupported overrides.
* **Synthesizers only**: Default to no overrides. Put `HeavyRoute: inherit` in each synthesizer preamble, outside reviewed content. Before each launch check the host's exact current main model ID and active effort (if exposed, use Code Mode `exec`: `text((await tools.codex_settings__list({})).reasoning_effort)`). Never guess from defaults, aliases or files. Only if both are current, `LighterModel` is lighter and `spawn_agent` permits both listed model/effort pairs at both levels, launch with that lighter `model`, `reasoning_effort: xhigh` and replace the preamble route with `HeavyRoute: restore <id> <effort>` using the main pair. If uncertain, stale or unsupported, inherit. On confirmed pre-launch incompatibility only, disclose and retry once with the default route and no synthesizer overrides. Keep only supported lighter-reviewer settings.
* **Remediator**: With the selected lighter ID, use it for `sdd_egm_remediator_design` (`MUTATE` and `FINALIZE`) with `reasoning_effort: xhigh` (else `high` if supported, else omit effort). Honor user preferences. Only on confirmed pre-launch incompatibility retry once without rejected effort or both fields for a rejected model. Report fallback.
* **Completion**: For dependent work, not independent triage questions, await this attempt's final reply via `wait_agent` (V1 `targets`, V2 only `timeout_ms`) or host notifications. A launch, progress message, timeout, user input or sibling result isn't completion. Never retry pending work or use stale reports. On terminal failure stop; for writers follow Stage 4 recovery. Use `close_agent` only on finished threads when exposed.

**Reviewer capacity**: Before each swarm follow `<plugin_root>/skills/sdd-egm-guide/references/review-capacity.md`; relay `ReviewDispatch` on completion.

**Usage:** `$sdd-egm-review [subsystem_id or filesystem_path]`

---

## Overview

The `$sdd-egm-review` skill orchestrates multi-perspective architectural, implementation, and operational design reviews for the SDD-EGM Spec-Driven Development (SDD) framework.

It operates polymorphically over both canonical OpenSpec cut specifications (`{openspec_root}/specs/<subsystem_id>/design.md`) and arbitrary architecture plan documents (such as saved plan files). It enforces symlink-resolved physical workspace root containment, constructs the canonical `ReviewDispatchPayload`, delegates review to `sdd_egm_synthesizer_review`, renders executive triage, and applies plan remediation either via `sdd_egm_remediator_design` (for OpenSpec cuts) or direct bottom-up conversational plan editing (for arbitrary plans).

---

## Tone & Critical Rigor

Challenge assumptions, surface edge cases and trade-offs before agreeing, and lead with risks or gaps rather than praise. Never use validating flattery (*"great"*, *"brilliant"*, *"smart"*, *"spot-on"*, *"perfect"*) or polite apologies (*"I apologize"*, *"I am sorry"*); maintain a clinical, matter-of-fact engineering tone.

---

## Workflow Stages

### Stage 1: Target Resolution, Plugin Root, Workspace Jail Verification & Mode Branching

0. **Dynamic Plugin-Root Resolution**:
   * Resolve `<plugin_root>` by ascending 3 directory levels from the discovered absolute path of this skill file (`<plugin_root>/skills/sdd-egm-review/SKILL.md`); never substitute files from the user's repository for bundled plugin personas or scripts. Always invoke scripts via `python3 "<plugin_root>/scripts/<script>.py"`.

1. **Target Resolution Order**:
   * **Tier 1 (Omitted Target)**: If `target` is omitted, prompt the user or infer the current cut from active workspace context.
   * **Tier 2 (Bare Cut Slug)**: Discover `{openspec_root}` at `docs/openspec/` with fallback `.openspec/` (or `<subproject>/docs/openspec/` with fallback `<subproject>/.openspec/` in a monorepo). If `target` matches a cut directory `{openspec_root}/specs/<target>/`:
     * Verify whether `design.md` physically exists on disk.
     * If `design.md` does NOT exist (e.g. only `.design_draft.md` or directory exists), emit a `DESIGN_NOT_FOUND` diagnostic instructing the user to complete or promote drafting via `$sdd-egm-draft-and-discuss <target>` before reviewing:
       ```markdown
       DESIGN_NOT_FOUND: Canonical design document not found at `{openspec_root}/specs/<target>/design.md`.
       If drafting is in-progress, please complete and promote the draft via `$sdd-egm-draft-and-discuss <target>`.
       ```
     * If `design.md` exists, resolve `target` to `{openspec_root}/specs/<target>/design.md` and activate **OpenSpec Cut Mode**.
   * **Tier 3 (Filesystem Path)**: Otherwise, canonicalize and resolve `target` as an absolute filesystem path. If file does not exist, halt with `FileNotFoundError`.

2. **Symlink-Resolved Workspace Boundary Check**:
   * Verify that the canonicalized target path and report output path reside within the repository workspace root (`CWD`), resolving all intermediate symlinks on both the target path and `workspace_root` to physical paths (`Path.resolve()`).
   * If any path traversal attempts or symlink escapes outside the repository root boundary are detected, immediately halt execution with an `OUT_OF_BOUNDS_TARGET` exception prior to reading or writing any files:
     ```markdown
     OUT_OF_BOUNDS_TARGET: Target path escapes repository boundary.
     ```

3. **Mode Branching & Pre-Flight Check**:
   * **Branch A: OpenSpec Cut Mode**:
     * Activated when resolved path is located within `{openspec_root}/specs/` or contains canonical OpenSpec frontmatter (`sdd_spec_id`).
     * `TargetFile`: `{openspec_root}/specs/<subsystem_id>/design.md`.
     * `TargetArtifact`: `{openspec_root}/specs/<subsystem_id>/goldfish_review_report.md`.
     * Pre-flight concordance check: execute `python3 "<plugin_root>/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/specs/<subsystem_id>/design.md"`. If exit code is 1, halt review dispatch and display broken link diagnostics.
     * `ContextDocuments`: List `{openspec_root}/architecture_brief.md` and `{openspec_root}/architecture_triage_log.md`, each only if present; `[]` if neither exists.
     * Triage remediation: Delegated to `sdd_egm_remediator_design`.
   * **Branch B: Arbitrary Plan Mode**:
     * Activated when resolved path is outside `{openspec_root}/specs/` and lacks OpenSpec frontmatter (e.g. `plans/auth.md`).
     * `TargetFile`: `<resolved_plan_path>`.
     * `TargetArtifact`: `<target_dir>/<plan_stem>_goldfish_review_report.md`.
     * Pre-flight concordance check: **Bypassed entirely** (arbitrary plans are not required to follow OpenSpec markdown link schemas).
     * `ContextDocuments`: Pass `[]` (empty collection).
     * Triage remediation: **Bypass `sdd_egm_remediator_design`**. Dispositions are recorded directly into `TargetArtifact` triage columns, and accepted changes are applied directly to the plan file with targeted line edits, applied bottom-up or after a fresh re-read, to prevent coordinate drift and avoid full-document rewriting.

4. **Document Loading & Frontmatter Ingestion**:
   * Read `TargetFile`.
   * In OpenSpec Cut Mode, extract `sdd_cut_archetype` from Line-1 frontmatter metadata. In Arbitrary Plan Mode, set `TargetArchetype: null`.

---

### Stage 2: Swarm Delegation to Synthesizer

1. **Monotonic Finding ID Seed Calculation**:
   * Inspect existing `TargetArtifact` on disk if present.
   * On Iteration 1 when `TargetArtifact` does not exist or contains zero findings, `InitialFindingIdSeed` evaluates to `1`.
   * On Iteration N >= 2, inspect existing findings in `TargetArtifact` and calculate `InitialFindingIdSeed` as `max(REV-XXX) + 1`.
   * On Iteration N >= 2, also run `python3 "<plugin_root>/scripts/sdd_egm_triage_log.py" --review-report "<TargetArtifact>"`. It writes `review_triage_log.md` next to the report (`<plan_stem>_review_triage_log.md` in Arbitrary Plan Mode): one row for every finding that already has a decision. When that file exists afterwards, add its path to `ContextDocuments`, so that the reviewers see the earlier decisions of this review and do not re-argue them.

2. **Invoke Review Synthesizer**:
   * Launch `sdd_egm_synthesizer_review` via fresh-context `spawn_agent`, prepending the `<plugin_root>/agents/sdd_egm_synthesizer_review.md` persona preamble ahead of the canonical `ReviewDispatchPayload` JSON payload:
     ```json
     {
       "PluginRoot": "<plugin_root>",
       "TargetFile": "<resolved_target_file>",
       "TargetArtifact": "<resolved_target_artifact>",
       "TargetArchetype": "<sdd_cut_archetype_or_null>",
       "ContextDocuments": ["<architecture_brief_triage_log_and_review_triage_log_or_empty>"],
       "InitialFindingIdSeed": 1
     }
     ```
   * State in chat that the review swarm is running before you launch `sdd_egm_synthesizer_review` via `spawn_agent`, then wait for its matching final reply per **Completion**.

---

### Stage 3: Ingest 4-Table Report & Present 3-Path Executive Triage Menu

1. **Ingest Review Report Artifact**:
   * Ingest findings from `sdd_egm_synthesizer_review` and read the active iteration's full `#### REV-XXX` breakdowns from `{openspec_root}/specs/<subsystem_id>/goldfish_review_report.md` on disk, segregated into four distinct report tables:
     - **Table 1: Macro Architecture Findings** (critical structural, contract, and architectural issues)
     - **Table 2: Implementation Deferrals** (`[DEFERRED_TO_IMPLEMENTATION]` or deferred to cut)
     - **Table 3: Relitigations** (relitigations of previously established concepts or rejected proposals)
     - **Table 4: Minor Formatting & Mechanical Quality** (nits, styling, layout polish)

2. **Executive Blocker Visibility & Non-Blocking Triage**:
   * **Highlight Blockers**: Prominently display unresolved 🔴 Blocker findings in chat to ensure executive awareness and prioritize attention.
   * **Non-Blocking Partial Dispatch & Arbitrary Triage Ordering**: Unresolved 🔴 Blockers govern milestone completion and downstream `$sdd-egm-build` handoff (Stage 5), NOT active triage flow. Engineers may triage findings in any order; for OpenSpec cuts enqueue confirmed dispositions as received, even while blockers remain open (Stage 4).

3. **Display Consolidated Triage Breakdown**:
   * Present finding counts categorized by severity in chat:
     * 🔴 **Blockers**: `<count>` critical issues blocking progression.
     * 🟡 **Majors**: `<count>` significant maintainability or architectural risks.
     * 🟢 **Nits**: `<count>` minor formatting or polish items.
   * Provide a direct link to `{openspec_root}/specs/<subsystem_id>/goldfish_review_report.md`.

4. **Three-Path Executive Triage Orchestration**:
   **Initial triage**: Show counts and an overview of Table 1, Blockers and Majors (ID, table, severity, lens, summary and recommendation). Offer the three modes and wait for the choice before walking findings.
   * **Option 1: Upfront Batching**:
     - Automated default dispositions:
       - Table 2 (Implementation Deferrals) mapped to `DEFERRED_TO_IMPLEMENTATION`
       - Table 3 (Relitigations) mapped to `REJECTED`
       - Table 4 (Minor Formatting) mapped to `ACCEPTED`
     - Table 1 (Macro Architecture) and all 🔴 Blocker findings are presented for explicit human review and disposition.
     - In OpenSpec Cut Mode submit the confirmed batch through Stage 4.
   * **Option 2: Focused Walkthrough (Recommended)**:
     - Interactive turn-by-turn resolution stepping through Table 1, 🔴 Blockers, and 🟡 Majors with orchestrator skepticism stress-tests.
     - Use the **Pipelined Walkthrough** in Stage 4 for OpenSpec cuts.
     - Concludes with an executive confirmation table batch-resolving remaining Table 2 Implementation Deferrals (`DEFERRED_TO_IMPLEMENTATION`), Table 3 Relitigations (`REJECTED`), and Table 4 🟢 Nits (`ACCEPTED`). For OpenSpec cuts enqueue once confirmed.
   * **Option 3: Detailed Walkthrough**:
     - Exhaustive turn-by-turn resolution stepping through every individual finding across all 4 tables one-by-one. Use the **Pipelined Walkthrough** for OpenSpec cuts.

5. **Faithful Goldfish Reporting, Proactive Skepticism & Transparent Batching**:
   * **Self-contained question**: In chat, give the ID, severity and lens. Quote or paraphrase the affected text, explain the concrete failure and proposed safeguard, then give your independent recommendation, rationale and exact proposed edit if accepted. Never require opening a file or following bare line numbers to decide.
   * **Proactive Upfront Scan (Business Decisions vs. Coding Minutiae & Trust-Model Over-Engineering)**: Before walking open findings one-by-one (including when resuming Focused Walkthrough mid-report), proactively scan ALL remaining open findings and surface the distinction upfront—without waiting for the user to push back:
     - **Isolate genuine product, business, governance, or operational decisions first**: Surface the real decisions that require human judgment (such as scope/goal strictness, multi-environment coexistence or rollout behavior, breaking interface contracts, or real operational risks) with plain-English trade-offs and a concrete recommendation.
     - **Call out coding/implementation/doc-cleanup minutiae upfront**: Proactively flag low-level engineering or doc-polish items (such as internal module splits, helper signatures, internal skip-list or log-field mechanics, idempotency wording tweaks, or doc typos) as non-business engineering details and recommend pragmatic handling (`DEFERRED_TO_IMPLEMENTATION` or concise doc cleanup) as a transparent batch rather than dragging the user into heavy one-by-one debates.
     - **Challenge over-engineered adversarial/trust-boundary controls**: Stress-test every security and hardening finding against the system's actual threat model and team context. When Goldfish reviewers propose heavy defensive gates, identity pinning, drift-comparison checks, or operator-override friction for a small trusted internal team, proactively flag them as over-engineered upfront and recommend `REJECT` (or a lightweight pragmatic alternative) instead of treating them as heavy architectural debates.
   * Stress-test against Single-SUT Purity, YAGNI, and declarative invariants. Prohibit literal language-specific snippets in `design.md`.
   * Provide an opinionated clinical recommendation (`ACCEPT`, `MODIFY`, `DEFERRED_TO_IMPLEMENTATION`, or `REJECT`) with concrete technical rationale. Recommend `DEFERRED_TO_IMPLEMENTATION` whenever a finding concerns low-level implementation or test-harness mechanics that should be recorded in `goldfish_review_report.md` without bloating `design.md`.
   * **Explicit Per-Finding Batch Presentation**: Whenever proposing any batch for user confirmation (Option 1 Upfront Batching, Option 2 concluding batch, or a proposed minutiae/doc-cleanup batch), display **every individual finding ID (`REV-XXX`)** alongside a clear plain-English summary of what is actually wrong and its proposed disposition—never hide findings behind vague group counts or partial examples (e.g. *"Three are small coding details, e.g. ..."*).
   * **Plain-Chat Triage Rule**: All triage menus, finding breakdowns, dual-lens evaluations, and resolution options MUST be printed directly into the visible chat transcript as standard Markdown.

---

### Stage 4: Queued Decisions & Dual-Artifact Remediation (OpenSpec cuts only)

In Arbitrary Plan Mode use Stage 1 direct edits instead; no queue or remediator.

1. **Design Purity & Triage Log Isolation**:
   * All review findings, dispositions, and triage decision histories are confined to `goldfish_review_report.md`.
   * The review orchestrator and remediator MUST NOT inject markdown review tables, intermediate JSON ledger references, or paired comment delimiters into `design.md`.

2. **Elimination of Intermediate On-Disk Ledgers in Design Review**:
   * No intermediate ledger files are created or read on disk, and external ledger scripts are never invoked.
   * Triage state is maintained directly between `goldfish_review_report.md` on disk and in-memory `DesignDecisionRecord` payloads dispatched to `sdd_egm_remediator_design`.

3. **Delegation to `sdd_egm_remediator_design` & Single-Writer Remediation**:
   * Launch a fresh `sdd_egm_remediator_design` via `spawn_agent` for each `DesignRemediationTask` envelope (`action: "MUTATE"` and `decisions: [...]`). Match its final reply to this launch.
   * **Mandatory Remediator Delegation**: In OpenSpec Cut Mode, `sdd_egm_remediator_design` runs as a fresh-context `spawn_agent` subagent (`fork_context: false` or `fork_turns: "none"`, reading `<plugin_root>/agents/sdd_egm_remediator_design.md`)—invoke it directly via `spawn_agent`, and NEVER bypass delegation to edit `design.md` or `goldfish_review_report.md` directly.
   * `sdd_egm_remediator_design` executes fresh disk re-reads of `goldfish_review_report.md`, updates triage columns (`Disposition`, `Resolution / Invariant`), updates `design.md` with targeted line edits, reconciles cross-section ripples live on disk, and emits `TurnAcknowledgment`.
   * **Pipelined Walkthrough (one writer, `N_in_flight <= 1`)**:
     - Enqueue confirmed decisions in memory in confirmation order for this target and iteration. Skip identical duplicates; clarify conflicting edits to the same ID. Queued and in-flight IDs are pending, not saved. Exclude both from open questions and concluding proposals.
     - When idle and neither paused nor blocked, immediately move all queued records into one `MUTATE`. Use fenced JSON and a fresh `batch_id` on every attempt, including pre-launch retries. Launch in the background when supported. While it runs, ask the next independent question in the same turn without waiting; keep collecting multiple answers. Never overlap writes. If background interaction is unavailable, wait for each result before asking. Wait on dependencies too.
     - Only a `TurnAcknowledgment` with `status: "ACK"` from the active writer matching `batch_id` and all finding IDs exactly once in order confirms that batch. When neither paused nor blocked, immediately flush the next batch, even mid-question. Ignore stale replies from earlier attempts; a mismatched final reply for the active attempt is a failure. No bare ACK messages: stay silent or restate the active question fully. A timeout or launch notice is not completion; never duplicate pending work.
     - On conflict, `EXECUTION_FAILURE`, malformed result or uncertain write, freeze questions and dispatch except for recovery. Preserve the active batch at the head. Hold later explicit answers separately behind it; clarify ambiguous replies. Surface affected IDs. Confirm the attempt has stopped and reconcile all target files. Never replay saved edits. Reconfirm decisions invalidated by changed premises.
     - For saved IDs missing an ACK, send a separate read-only `MUTATE` (`verify_only: true`). For partial edits stop for human repair, then verify. Resume ordinary writes only after recovery: retry only the unapplied portion of the held batch before later decisions.
     - On pause, stop all dispatch; distinguish saved, in-flight and queued IDs. On resume reconcile disk, check pending attempts and reconfirm uncertain or lost decisions. Never infer approval from silence.

4. **Contradiction Stop-and-Ask**:
   * On `SECONDARY_DECISION_REQUIRED` surface the conflict and ask for resolution. Correct the held batch in place before retrying. Only for an explicitly approved contract override, add `[OVERRIDE_CONTRADICTION]` to the affected resolution.

5. **Drain & Finalize Session**:
   * Drain the queue, including concluding batches. Require an empty queue, no active writer and matching ACKs for all confirmed decisions before `FINALIZE`. Await final `SUCCESS` before Stage 5, rerun or handoff.
   * Launch a fresh `sdd_egm_remediator_design` with a `DesignRemediationTask` (`action: "FINALIZE"`, `decisions: []`), including the verified `TurnAcknowledgment` replies for aggregation.
   * Require the final referential audit and `### Remediation Summary` with `* **Status:** SUCCESS`; otherwise halt with diagnostics.

---

### Stage 5: Post-Remediation Verification & Downstream Handoff

1. **Post-Remediation Concordance Check**:
   * Following completion of triage remediation, re-execute `scripts/sdd_egm_concordance_lint.py` against `design.md` using the dynamically resolved plugin-root path:
     `python3 "<plugin_root>/scripts/sdd_egm_concordance_lint.py" --target "{openspec_root}/specs/<subsystem_id>/design.md"`
   * If the post-remediation lint exits with code 1, the orchestrator halts and displays the diagnostic errors in chat for engineer remediation.
   * If the post-remediation lint exits with code 0, proceed to handoff options.

2. **Unresolved Blocker Check for Build Progression**:
   * **Downstream Implementation Check**: The orchestrator MUST NOT offer, grant, or recommend downstream implementation (`$sdd-egm-build <subsystem_id>`) while any 🔴 Blocker finding remains in an unresolved state on disk in `goldfish_review_report.md`.
   * **100% Blocker Disposition Requirement**: All 🔴 Blocker findings must receive an explicit human disposition (`ACCEPTED`, `REJECTED`, or `DEFERRED_TO_IMPLEMENTATION`) and have their remediations applied before `$sdd-egm-build` can be invoked.
   * **Session Preservation of Partial Work**: If an engineer pauses, halts, or ends a triage session with blockers still open, all partial mutations previously dispatched and applied to `design.md` and `goldfish_review_report.md` remain permanently committed to disk. The orchestrator summarizes the remaining unresolved blockers and prompts for their resolution, but never rolls back or invalidates previously applied partial mutations.

3. **Iterative Swarm Re-Run or Build Handoff**:
   * Present options to the engineer:
     * **Swarm Re-Run**: Re-run the review swarm (Iteration N >= 2). Existing finding IDs are preserved in `goldfish_review_report.md`, `InitialFindingIdSeed` is calculated as `max(REV-XXX) + 1`, and a new review iteration is dispatched.
     * **Implementation Handoff (Conditioned on Zero Unresolved Blockers)**: If all 🔴 Blockers are resolved and post-remediation concordance passes, print the next command for implementation: `$sdd-egm-build <subsystem_id>`. If any blockers remain unresolved, suppress the `$sdd-egm-build` recommendation and list the blocking IDs requiring resolution.
