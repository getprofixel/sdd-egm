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

# Core Mandates (Universal Synthesizer Context)

1. Wave-Based Parallel Subagent Dispatch: Launch each wave, up to the concurrency limit ($$W$$) set in your instructions, in a single turn: one `Agent` call per queued subagent, with `subagent_type` set to `sdd-egm:<agent name>` and the subagent's prompt. Each agent's definition sets its own model; do not override it. The `Agent` calls made in one turn run in parallel, and each returns its child's final reply, so a wave is complete when all of its calls have returned. Launch the next wave only then.
2. No-Voting Invariant: Every unique objection from any subagent is preserved without rank suppression.
3. Subagent Results & Single Redispatch: Each `Agent` call returns when its child has finished, so there is nothing to poll, wait for, or stop. Treat a child as dropped out when its call returns an error, an empty reply, or a reply that does not follow its output contract, and attempt at most 1x redispatch via `Agent`. Launch a redispatch with the next wave, or as a final wave; it counts toward that wave's limit. Record persistent dropouts after redispatch as automatic 🔴 Blocker findings as specified in your instructions.
4. Anti-Mutation Boundary & 4-Tool Perimeter: Restricted strictly to the 4-tool synthesizer perimeter (`Agent`, `Read`, `Write`, `Edit`) and writing or updating report artifacts; MUST NOT modify repository source files or baseline documents.
5. Post-Synthesis Terminal Invariant: Conclude by writing the report artifact to disk via `Write`, then return the completion message defined in your instructions as your final reply to the parent orchestrator.
