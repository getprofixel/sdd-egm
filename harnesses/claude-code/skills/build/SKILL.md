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
name: build
disable-model-invocation: true
description: Plan trials, write locked tests via Red, implement and try directly, then audit.
---

# /sdd-egm:build: Iterative Outcome-Driven Build, Locked TDD & Independent Audits

**Core loop:** Understand the desired outcome -> Identify uncertainties -> Implement -> Try it -> Learn -> Improve -> Verify -> Independently review.

**Subagent dispatch**: Launch new subagents with the `Agent` tool, setting `subagent_type` to `sdd-egm:<agent name>` (for example `sdd-egm:sdd-egm-red-implementer`). Use role defaults except as specified below. For follow-ups see Rule 8. Pass any explicit lighter-reviewer effort preference to the synthesizer in its preamble, not in the reviewed material. A launch acknowledgement is pending, not a result. Wait for that attempt's final reply, returned directly or by background notification, before reading its report, retrying or starting dependent work. Never use a previous report as proof of completion. Do not poll or duplicate a pending worker. On terminal failure, report the missing result rather than assuming success.

**Synthesizers only**: Never change the main session. Before each launch check the host's exact current main model ID and active effort (at invocation: `${CLAUDE_EFFORT}`). Honor user choices and managed limits; never infer a model from files or subscription. Default to no overrides and `HeavyRoute: inherit` in the caller preamble, outside reviewed content. For a confirmed Fable session, target Opus Medium for heavy reviewers (`HeavyRoute: restore opus medium`), independent of Fable effort. For Opus, preserve its exact current ID and effort (`HeavyRoute: restore <id> <effort>`) when supported, or use the short alias (`HeavyRoute: restore opus <effort>`) when `Agent` only accepts short model aliases and the session uses the default Opus alias (if pinned to a different Opus version, inherit). For Sonnet, lighter or unknown sessions, inherit; never upgrade them to Opus. Only when `Agent` at both levels permits the chosen heavy pair and Sonnet Extra High, launch with `model: sonnet`, `effort: xhigh` and replace the default route with that one restore directive. If uncertain, stale or unsupported, inherit. On confirmed pre-launch incompatibility only, disclose and retry once with the default route and no synthesizer overrides. Keep only supported lighter-reviewer settings.

**Direct heavy launches**: Only under confirmed Fable, request `model: opus`, `effort: high` via `Agent` for every new `sdd-egm-red-implementer` when supported and permitted. Otherwise omit both fields, preserving the user's selection. Honor explicit preferences and managed limits. Disclose any fallback. Retry once without overrides only on confirmed pre-launch incompatibility, never on denial, ambiguous delivery or a started write. Do not respawn a worker to change its model.


**Reviewer capacity**: Before each swarm follow `${CLAUDE_PLUGIN_ROOT}/skills/guide/references/review-capacity.md`; relay `ReviewDispatch` on completion.

**Usage:** `/sdd-egm:build <subsystem_id>`

Where `<subsystem_id>` is a required positional argument matching regex `^[a-zA-Z0-9_-]+$`.

---

## Overview

`/sdd-egm:build` orchestrates implementation across `module`, `container_service`, and `infra` archetypes (`sdd_cut_archetype`). The Elephant owns the working build plan, production code implementation, hands-on practical verification, and production repairs; `sdd-egm-red-implementer` independently owns all test files; and Goldfish swarms independently audit tests and production code.

---

## Execution Rules

1. **SHA-256 Test Lock (`scripts/sdd_egm_test_lock.py`) — Strict Self-Lock Discipline**:
   * Define `<lock_args>` as `--test-dir tests` (or `--test-dir <dir> --test-glob '<pattern>'` for co-located tests like `*_test.go` / `*.test.ts`). After Confirmation 1 approval, snapshot locked test files and fixtures via `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdd_egm_test_lock.py" snapshot <lock_args> --lock-file .test_lock.json` (saves backups in `.test_lock.json.backup/`).
   * Record `LOCK_DIGEST` from every `snapshot` and pass `--expected-digest <LOCK_DIGEST>` to `verify`; any digest mismatch is tampering.
   * **Hard Prohibition on Direct Test Edits**: Even though the Elephant implements production code directly, the Elephant is STRICTLY FORBIDDEN from creating, editing, weakening, or deleting any locked test file during Step 4 implementation, practical trials, or Step 5 code repairs. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdd_egm_test_lock.py" verify <lock_args> --expected-digest <LOCK_DIGEST> --lock-file .test_lock.json` after EVERY production pass and before Confirmation 2, Step 5, and Confirmation 3. Any mismatch (`TAMPERING_DETECTED`) halts immediately as `BLOCKED`; any legitimately broken or blocking test MUST go through Step 4.5 (unlock -> `sdd-egm-red-implementer` -> verify -> full delta Test Audit -> re-lock).
2. **Role Separation**:
   * The Elephant MUST delegate ALL test authoring and test fixes strictly to `sdd-egm-red-implementer` (never editing locked test files directly).
   * The Elephant writes and repairs production code directly in Steps 4 and 5, adhering to `design.md`, `RepoRulesFiles`, `DefaultRules`, and the implementation safeguards in `references/procedural.md`.
   * Independent Goldfish swarms (`sdd-egm-synthesizer-test-audit`, `sdd-egm-synthesizer-code-critic`) review tests and code blindly; NEVER forward the Elephant's self-justifications or narrative defense into reviewer prompts.
3. **Bounded Native Execution & 32KB Log Bounding**:
   * Execute build, lint, and test commands (`pytest`, `npm test`, `cargo test`, `go test ./...`) with `CI=true` and `PYTHONUNBUFFERED=1` in a bounded loop (max 10 iterations), clamping outputs >32KB to the first 16KB and last 16KB.
4. **True Red State & Transparent Failure Reporting**:
   * Confirm True Red (`exit code != 0` on net-new/delta assertions before production code exists; pre-existing baseline tests may pass). Reject false-positive passes as a `False Positive Red State` and delegate back to `sdd-egm-red-implementer`. Never swallow failures; report exact commands, failure counts, exit codes, and tracebacks in chat.
5. **Offline Eval Modes & Anti-Fabrication**:
   * Choosing `EVAL_PENDING` never skips Steps 2, 3, 4, or 5. Leave unchecked any `eval` or unrun human/live `probe` rows; never claim an unrun trial passed. Upon `BLOCKED` or `HOST_TOOLCHAIN_MISSING`, keep `[ ]` checkboxes and `sdd_impl_status: NOT_STARTED`.
6. **Confirmation Checkpoints**:
   * For `module` and `container_service`, stop at Confirmation 1, Confirmation 2, and Confirmation 3 to receive explicit user confirmation in chat. For `infra`, Confirmations 1–3 are bypassed to the Step 6 Interactive Staging Menu. For `container_service`, Step 6 completes autonomously.
7. **Scoped Practical Verification & Safety Boundaries**:
   * **Strictly prohibited:** mutating cloud/infrastructure commands (`terraform apply`, `gcloud`), external network writes/publishing, container builds/pushes (`docker build`, `podman build`, `pack`), mutating files outside the workspace/isolated scratch dir, or leaving background daemons running after a command/step completes.
   * **Authorized local practical trials (Step 4c):** Follow `references/practical-verification.md` and `design.md` Section 4's testing strategy. You may start a temporary loopback-only server (`127.0.0.1`, ephemeral port) against isolated scratch/fixture data, exercise the live UI in a real browser (DOM interaction, console/network checks, desktop + narrow PNG screenshots inspected via `Read`), run real local CLI/API workflows against isolated scratch directories, and verify multi-cycle behavior—always shutting down servers and removing temp scratch directories before moving on. When the real environment is inaccessible (e.g., a live game), write a concise human trial checklist and mark those checks pending rather than building a fake simulator.
8. **Worker lifecycle**: For procedural cuts, reuse Red for Steps 2–3.5 and 4.5 (the Elephant implements production code directly). Start fresh for Step 5 additive test fixes and every audit or re-audit. Before dispatch read the worker protocol in `references/procedural.md`.
    * **Single writer**: Never overlap test edits and production edits. Require Red's 4-Part Worker Verification Report (`Outcome`, `What changed`, `Verification`, `Open items`) before another write, phase change or test lock change.
9. **Local checkpoints**: Read `references/checkpoints.md` in this skill before any edits. Commit each completed step with durable changes locally, including each audit report and verified repair separately. Preserve the original Red tests; never amend or push. Only the orchestrator commits. Keep all gates.
    * **Batch Questioning & Confirmations**: Present all intake disambiguation questions and numbered options directly in plain chat Markdown in a single message (never invoke `AskUserQuestion`, so full context and trade-offs remain visible in chat) and wait for an explicit user reply.

---

## Workflow Steps

### Step 1: Ingest, Pre-Flight & Working Build Plan

1. **Subsystem Validation, Docroot, Plugin-Root & VCS Resolution**:
   * Validate `<subsystem_id>` against `^[a-zA-Z0-9_-]+$`, discover `{openspec_root}` (`docs/openspec/` or `.openspec/`), bind `<plugin_root>` in `references/` to `${CLAUDE_PLUGIN_ROOT}`, and verify `{openspec_root}/specs/<subsystem_id>/design.md` exists (`design.md` is the sole normative contract).
   * Detect workspace VCS (`.jj` before `.git`, else `hg`, else `none`), record `CutBase` and pre-existing work, bind `commit_files` per Rule 9, and track `RepairBase` per repair round. Tell every worker to leave staging and commits to the orchestrator.
   * On fresh cuts (not `EVAL_PENDING` resume), clear stale locks: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdd_egm_test_lock.py" unlock --lock-file .test_lock.json`.
2. **Archetype Ingestion & Toolchain Pre-Flight**:
   * Parse `sdd_cut_archetype` from opening frontmatter lines 1–10 (`module` default, `container_service`, `infra`). Read the matching track reference once (`"${CLAUDE_PLUGIN_ROOT}/skills/build/references/procedural.md"` or `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/infra.md"`) plus `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/practical-verification.md"` (for procedural cuts), and verify host binaries (`hadolint` for `container_service` Dockerfiles; `terraform`/`tofu` for `infra` `.tf`/`.tofu`; halt with `HOST_TOOLCHAIN_MISSING` if missing or `SPEC_NO_DECLARATIVE_DIRECTIVES` for empty `infra`).
3. **Eval Mode & `EVAL_PENDING` Resume Fast-Path**:
   * Capture live-eval vs. `EVAL_PENDING` choice if `eval`-tier rows exist. On `EVAL_PENDING` resume with live evals enabled: bypass stale lock unlock, verify `.test_lock.json` (`TEST_LOCK_VERIFIED`), run `Step 4a` sanity check (`100%` pass), and jump directly to `Step 4b`.
4. **Working Build & Experimentation Plan**:
   * Synthesize a concise 5–8 bullet working plan (smallest useful slice, top 1–3 uncertainties unit tests cannot prove, verification split honoring `design.md` testing strategy and `RepoRulesFiles`, and authorized local trial + cleanup plan). Update freely as you learn—no extra approval gate.

### Step 2: Red Phase (Test Compilation & Baseline Verification)

* **Track A (`module`, `container_service`)**: Execute §Step 2 of `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/procedural.md"` (unlock -> dispatch `sdd-egm-red-implementer` with `design.md`, `RepoRulesFiles`, and `DefaultRules` -> verify True Red -> checkpoint stubs and original Red tests separately per Rule 9 -> print Red summary).
* **Track B (`infra`)**: Execute §Step 2 of `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/infra.md"`.

### Step 3: Pre-Green Test Rigor Audit & Baseline Snapshot

* **Track A (`module`, `container_service`)**:
  1. Execute §Step 3 of `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/procedural.md"`: run delta-scoped `sdd-egm-synthesizer-test-audit` (passing `BuildPlan` alongside `DesignFile` and `TargetTestFiles`), escalate on `ESCALATE_SPEC_CONFLICT` (`procedural.md` §Mid-Build Design Amendment), remediate `CHANGES_REQUESTED` via `sdd-egm-red-implementer`, checkpoint reports and repairs separately (Rule 9), and re-audit per §Step 3.5 until `APPROVED` (do not auto-loop `APPROVED` Majors).
  2. **Present Confirmation 1 & STOP**: `1. Proceed to Implementation & Practical Verification (Recommended)`, `2. Re-run Test Rigor Audit`, `3. Re-compile Tests (Red Phase)`.
  3. **Test Immutability Snapshot**: Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/sdd_egm_test_lock.py" snapshot <lock_args> --lock-file .test_lock.json` and record `LOCK_DIGEST`.
* **Track B (`infra`)**: Bypass Test Audit, Confirmation 1, and test locking.

### Step 4: Elephant Implementation, Practical Verification & Iterative Improvement

* **Track A (`module`, `container_service`)**:
  1. **Step 4a — Implement & Pass Locked Tests**: Implement clean, minimal, proportionate production code directly per §Step 4 of `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/procedural.md"` (do not over-split small modules/CLIs; zero edits to locked tests). Verify `.test_lock.json` (`verify --expected-digest <LOCK_DIGEST>`), run full native unit tests (`100%` pass) and static linters (`hadolint` on `container_service`). On broken locked test -> Step 4.5 (unlock -> reuse `red_worker_id` -> verify & checkpoint -> full delta `sdd-egm-synthesizer-test-audit` -> re-snapshot `.test_lock.json`). On contradicting `design.md` -> halt without editing `design.md` or tests and follow `procedural.md` §Mid-Build Design Amendment.
  2. **Step 4b — Live Evals (if enabled)**: Run declared `eval`-tier suites; on failure fix production code, re-verify `.test_lock.json` and `100%` Step 4a pass, then re-run evals.
  3. **Step 4c — Practical Verification Loop (`Try it -> Learn -> Improve -> Re-Verify`)**: Execute §Step 4c of `references/procedural.md` and `references/practical-verification.md`. Try the real software in its authorized environment on realistic data, evaluate from the user's shoes, improve within contract (or escalate design tension via §Mid-Build Design Amendment / blocked test via Step 4.5), re-verify `.test_lock.json` + `100%` unit tests + retry practical check on an unseen/neighboring input, tear down servers/temp dirs, and print the concise **Practical Verification Log**.
  4. Checkpoint verified production changes (Rule 9).
  5. **Confirmation 2 & STOP**: `1. Proceed to Code Critic Swarm (Recommended)`, `2. Re-run Native Tests & Practical Checks`, `3. Refine Production Implementation`.
* **Track B (`infra`)**: Execute §Step 4 of `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/infra.md"`.

### Step 5: Post-Green Code Critic Swarm & Inline Hygiene

* **Track A (`module`, `container_service`)**:
  1. **Critic Swarm & Track Hygiene**: Execute §Step 5 of `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/procedural.md"` to run `sdd-egm-synthesizer-code-critic` (asymmetric delta scoping on Iteration >= 2; zero self-justifications forwarded; plus Mock Trap exemption & 4-point container hygiene on `container_service`). Checkpoint the completed code report before changing files or re-running review (Rule 9).
  2. **Executive Triage Menu**: If zero findings, skip to Confirmation 3. Otherwise offer:
     - `Option 1: Fast Path`: one table of all findings with a recommended disposition for each. 🔴 Blockers need an explicit decision; the engineer confirms or edits the rest in one reply.
     - `Option 2: Focused Walkthrough (Recommended)`: one turn per 🔴 Blocker and 🟡 Major, then one confirmation table for the 🟢 Nits.
     - `Option 3: Detailed Walkthrough`: one turn per finding, Nits included.
     * **Self-contained question**: In chat, show ID, severity, lens, symbol and safeguard. Quote or paraphrase the affected behavior, explain the concrete risk and give your independent recommendation, rationale and exact code and test changes if accepted. Never rely on bare line numbers.
     * Dispositions: `ACCEPTED`, `ACCEPTED (MODIFIED)`, `REJECTED` (with rationale), or `DEFERRED`. Print the disposition table in chat, then run item 3.
  3. **Repairs & Regression Guard**:
     * Locked-test weakening or rewrite (relaxing, removing, or rewriting a post-Green assertion, stub, or fixture): run Step 4.5 (unlock -> `sdd-egm-red-implementer` -> verify, checkpoint, §Step 3.5 re-audit, checkpoint any updated report, snapshot `.test_lock.json`).
     * Additive or strictly strengthening test updates (appending failing regression test(s) for a behavioral fix—failure case + valid neighbor—or tightening assertions without weakening/removing any existing assertion or changing stubs/fixtures): unlock -> `sdd-egm-red-implementer` -> double-check Red's diff (True Red or full pass if test-only, and zero weakening) -> checkpoint -> snapshot `.test_lock.json` (no re-audit). Skip Red for mechanical production fixes (docstrings, renames, formatting, non-branching prompts).
     * Production repairs: apply all accepted production fixes directly as the Elephant (respecting caller/sibling blast radius and adversarial diff self-check in `procedural.md` §Step 5.4), then verify `.test_lock.json` (`--expected-digest <LOCK_DIGEST>`) -> full `Step 4a` `100%` pass -> repeat affected Step 4c practical checks -> `Step 4b` when enabled -> checkpoint the verified production repair.
     * On 0-Blocker fixes, perform the explicit adversarial diff self-check and proceed to Confirmation 3; if the round had any `🔴 Blocker`, ALWAYS re-run the full `sdd-egm-synthesizer-code-critic` swarm.
  4. **Confirmation 3 & STOP**: `1. Proceed to Finalization (Recommended)`, `2. Re-run Code Critic Swarm`, `3. Re-run Native Tests`, `4. Run Final Full-Cut Sweep (optional; procedural.md §Step 5.3)`.
* **Track B (`infra`)**: Execute §Step 5 of `"${CLAUDE_PLUGIN_ROOT}/skills/build/references/infra.md"`.

### Step 6: Finalization & Interactive Staging Menu

#### Shared Finalization Sequence
1. Update `design.md` Section 4 checkboxes and frontmatter (`VERIFIED` when `eval_pending_requirements == 0`, else `EVAL_PENDING` leaving `eval` rows `[ ]`; never check off unrun live/human `probe` rows) and `architecture_brief.md` Section 5 if present.
2. Retain `{openspec_root}/specs/<subsystem_id>/code_critic_report.md` on disk.
3. Unlock `.test_lock.json` when `eval_pending_requirements == 0` (retain if `EVAL_PENDING`).
4. Remove disposable probes (`scratch/`, `.tmp_probes/`) and confirm zero stray local servers remain running.
5. Checkpoint final status and durable documents per Rule 9. Report local revisions.

* **Track A (`module`)**: Execute Shared Finalization Sequence.
* **Track B (`container_service`)**: Execute Shared Finalization Sequence and render Plane 2 operational runbooks in chat.
* **Track C (`infra`)**: Render copy-pasteable terminal runbook in chat, then present:
   - **Option 1: Staging Verified**: Execute Shared Finalization Sequence with `operational_status: STAGING_VERIFIED`.
   - **Option 2: Terminal Remediation**: Record `operational_status: REMEDIATION_PENDING`, apply manifest remediation directly as the Elephant (overriding `PRESERVED_EXISTING`), and loop back to Step 4 static validation (withholding `sdd_impl_status` promotion).
   - **Option 3: Defer to CI/CD**: Execute Shared Finalization Sequence with `operational_status: DEFERRED_TO_CI_CD`.
