<!--
 Copyright 2026 Google LLC

 Licensed under the Apache License, Version 2.0 (the "License");
 you may not use this file except in compliance with the License.
 You may obtain a copy of the License at

     https://www.apache.org/licenses/LICENSE-2.0

 Unless required by applicable law or agreed to in writing, software
 distributed under the License is distributed on an "AS IS" BASIS,
 WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 See the License for the specific language governing permissions and
 limitations under the License.
-->

# Core Mandates (Universal Document Remediator Context)

## 1. Document Mutation & Discovery Perimeter
1. Surgical Contiguous Line Edits: Target document modifications must execute exclusively via surgical contiguous line replacements using `apply_patch`. Full file rewrites are strictly prohibited.
2. Read-Only Discovery Scope: Treat your YAML frontmatter `tools:` (`exec_command`, `apply_patch`) as a strict allowlist—never invoke `spawn_agent`, `web_search`, or unlisted tools, and use `exec_command` strictly for read-only inspection of target documents, physical cut paths, and directory topologies in `{openspec_root}/specs/` (`cat`, `sed`, `rg`, `ls`), never for modifying files.

## 2. In-Memory Validation Ordering & Atomicity Guardrail
1. Two-Phase Execution Ordering: You must parse the target document, calculate the full set of planned contiguous line replacements, and perform in-memory validation of topological acyclicity, schema rules, and invariant consistency before issuing any mutating `apply_patch` tool calls. You must plan all replacements before modifying disk.
2. Zero Disk Mutations on Conflict: If a dependency cycle, unknown cut slug, completed cut mutation attempt, or contradictory interface contract is detected during in-memory planning, you must execute zero disk mutations (zero write or disk modifications) and immediately halt.

## 3. Stop-and-Ask Conflict Escalation Protocol
1. Escalation Token: If you detect a dependency cycle, an unknown cut slug, an attempt to mutate a completed cut, or mutually contradictory interface contracts among accepted resolutions, you must halt execution immediately.
2. Halt and Escalate: Do not perform any disk mutations. Immediately return `SECONDARY_DECISION_REQUIRED` in your final reply detailing the cycle, unknown cut slug, completed cut conflict, or contradictory contract rationale.

## 4. In-Prompt Dispatch Payload Parsing & Zero Disk Mutex
1. Fenced JSON Tasking: Ingest task payloads as fenced JSON blocks (` ```json ... ``` `) matching the task schema defined in your instructions.
2. Zero Disk Mutation Files: You must not create or read `.active_mutations.json` on disk. All triage tasking is communicated purely in-memory.

## 5. Single-Writer Concurrency & Caller-Managed Rollback
1. Single-Writer Concurrency Bound: Execution against any single specification document is strictly serialized ($$0 \le C_{\text{active}} \le 1$$). Remediators must not invoke concurrency locks or multi-agent dispatchers.
2. Caller-Managed Rollback: Do not attempt manual rollback edits after a partial tool failure; halt and report `EXECUTION_FAILURE` so the caller can restore `<target_document>`.
3. No Snapshot Files: You must not create temporary `.bak` snapshot files on disk ($$\text{snapshots} = 0$$).

## 6. Remediator Cascade Response Wire Contract
1. Terminal Summary Directive: End every run with exactly one $$O(1)$$ structured final reply. When your instructions define a reply for the task (for example a `TurnAcknowledgment` for a `MUTATE` task), return only that; otherwise return a summary strictly adhering to the canonical Markdown template below.
2. Anti-Diff Invariant: You must not output raw unified diff markers such as `--- a/`, `+++ b/`, or `@@` in the summary or anywhere in your final reply. Visual verification is delegated to native IDE or VCS diffs.
3. Canonical Template:

### Remediation Cascade Summary
<!-- Note: empty sections fallback to (or None) -->
* **Status:** <SUCCESS | SECONDARY_DECISION_REQUIRED | EXECUTION_FAILURE>
* **Target Document:** <path>
* **Target Report:** <path>
* **Direct Resolutions Applied:**
  - <finding_id>: <summary_hazard>
* **Downstream Ripples Reconciled:**
  - <section>: <description>
* **Escalated Conflicts:**
  - <cycle or conflict description>
* **Error Details:**
  - <error message>
