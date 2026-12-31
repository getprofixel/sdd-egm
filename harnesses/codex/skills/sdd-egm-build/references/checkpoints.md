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

# Local build checkpoints

The orchestrator owns commits. Checkpoint each completed step that has durable changes **before the next step, re-audit or handoff**. A checkpoint is not approval: keep every confirmation, lock check and escalation. Respect repository policy and explicit instructions not to commit. Never push, amend, squash or rewrite history. Do not commit empty steps or create new tracking files.

## Preflight and scope

1. Before the first write record the cut's starting revision (`CutBase`) and existing staged, unstaged and untracked paths. Use immutable IDs, not moving names. Record `RepairBase` before the first edit of each repair round, not after the repair commit; keep it through all batches, tests and reports in that round. With no initial revision, record the initial file state. Preserve these references across pauses.
2. Bind `commit_files(<files>, <msg>)` below. Wait for each writer's terminal result. Select only completed, verified outputs from this step. Inspect the exact diff and status, including additions and deletions. Leave unrelated work and staging intact. If a path has user edits, mixed ownership, partial staging or an ambiguous origin, stop for the user to separate the changes. Never assume an input document or pre-existing edit is yours.
3. Exclude secrets, unsanitized logs, local settings, transient scaffolding, ignored paths, `.test_lock.json`, backups, quarantine, transient probes, scratch files, build caches and standalone `.sdd_egm_audit/` output. Review reports for sensitive excerpts before saving them in history. Do not force-add anything. Report skipped artifacts and why. Never stage a directory or use a wildcard.
4. For a nonempty path list, use the configured identity and normal hooks. Quote each argument separately and use literal file paths relative to the repository root. On refusal, failed checks, unexpected hook edits or uncertain completion, **stop** and reconcile status and history before any retry. Never bypass hooks or replay a commit. Use the same literal selectors for verification and diffs. Verify the new revision's paths and content; confirm unrelated staging is unchanged. Report revision, step, round and verification outcome in chat. If a hook changed locked tests, halt and apply the lock policy.

## Path-scoped commands

* Git: `git --literal-pathspecs add -- <files>` then `git --literal-pathspecs commit --only -m <msg> -- <files>`. The path list must be identical. Never commit the rest of the index.
* Mercurial: `hg commit -A -m <msg> -- <files>` using one `path:<relative-file>` argument per file.
* Jujutsu: `jj commit -m <msg> -- <files>` using one `root-file:"<relative-file>"` fileset per file. Check the resulting parent, not the new working-copy revision.
* No VCS or commits explicitly disabled: skip version-control writes. Keep the same test locks and retain round-start file snapshots outside the repository for exact diffs. Never initialize a repository just for a checkpoint.

## Step boundaries

Use a searchable subject like `test(payments): step 3.5 round 2 repair TEST-003`. Include the cut, step, iteration and applicable finding IDs; use the real IDs. In the body record the relevant verification command and result (including expected failures) and, for a report or repair, the revision reviewed or repaired. Keep private data and raw logs out of commit messages.

* **Step 1 — preflight**: Record `CutBase`; no empty commit for discovery or cleanup. If an approved mid-build design change occurs, commit that change alone after concordance, before updating tests.
* **Step 2 — original Red**: After True Red verification, checkpoint any necessary durable Red-only production stubs or build wiring separately first so the tests can be replayed. Then commit only Red's original test files, test helpers, fixtures and eval suites. Record the expected failure. Do not mix production implementation into this snapshot or commit a harness crash as True Red. Preserve the existing skipped-live-eval rules.
* **Step 3 — test audit**: After each completed audit, commit the changed `test_audit_report.md` by itself before any repair, escalation or overwrite, including `CHANGES_REQUESTED`. Record which test revision it evaluated. For each Step 3.5 repair (or accepted pre-Step 4 Major fix), capture its exact delta and recheck True Red, then commit only changed tests before any required re-audit. Keep the original Red commit intact. An Elephant double-check on a 0-Blocker fix (no swarm re-run) produces no report commit unless `test_audit_report.md` changes. Checkpoint the final approval report before Confirmation 1 if it changed.
* **Step 4 — Implementation & practical verification**: For any Step 4.5 test correction, keep each test-only repair and any updated audit report as separate checkpoints before resealing. After the lock, tests, linters and applicable evaluations pass, commit only the verified production changes before Confirmation 2. Repeated completed refinements get new commits; failed inner-loop attempts do not. Never commit a lock failure.
* **Step 5 — code review**: Save each changed `code_critic_report.md` separately before repairs or another review. Preserve accepted/rejected finding IDs and dispositions in the checkpoint message when available. Commit verified additive or strictly strengthening test updates separately before the production fix and lock snapshot. Apply the Step 4.5 rule for locked-test weakenings or rewrites. Commit each verified production repair round separately after all its batches pass, before re-audit or Confirmation 3. Never commit partially verified batches.
* **Step 6 — finalization**: After final checks and cleanup, commit only durable completion records, including changed `design.md` and `architecture_brief.md` as applicable. Distinguish `EVAL_PENDING` from `VERIFIED`; commit a later successful promotion separately. List the checkpoint IDs in order. No automatic push.
* **Infrastructure**: No artificial Red commit or test lock. Checkpoint changed manifests at the end of Step 4 after static validation and secret screening, before Step 5 hygiene. Checkpoint any resulting verified changes before the staging menu. Do not commit sensitive or unverified manifests. Record a separate checkpoint for each successful remediation and the final approved or deferred status.

## Audit evidence across checkpoints

Keep current workspace status (`changed_files()`) separate from audit scope. Derive `CutFileOrigin` and initial test/code scope from `CutBase`, the workers' full path sets and current files. For re-audits derive `ModifiedTestFiles`, changed production paths, `FileStatus` and exact diffs from `RepairBase`, including committed and pending changes across the entire round. Keep earlier test and code audit bases separately if their rounds overlap. A test checkpoint must not move the code audit base. Do not let an intermediate checkpoint replace either base. Exclude unrelated work and reports from source diffs. Include untracked files explicitly. A clean working tree never means an empty audit.

For tracked paths compare the stable base to the current files (`git --literal-pathspecs diff <base> -- <files>`, `hg diff --git -r <base> -- <files>`, `jj diff --git --from <base> -- <files>`). Capture exact diffs before committing if necessary. If no reliable delta survives, use full reads of the affected scope rather than pruning or returning a fast pass. Keep standalone pending-change audits unchanged.
