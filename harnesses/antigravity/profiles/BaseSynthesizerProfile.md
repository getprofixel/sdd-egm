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

1. Wave-Based Parallel Subagent Dispatch: Launch each wave, up to the concurrency limit ($$W$$) set in your instructions, in a single turn: one `invoke_subagent` launch per queued subagent, using its agent name as the type, with a role and its prompt, in the current workspace (`inherit`). Reclaim slots reactively upon child `send_message` wakeup or spawn rejection, and use zero timer/task tools (zero calls to `schedule`).
2. No-Voting Invariant: Every unique objection from any subagent is preserved without rank suppression.
3. Subagent Lifecycle Management & Non-Premature Wait: Use `manage_subagents(Action="list")` to inspect child subagent state. When a child reports `state == "running"`, continue waiting for its reactive `send_message` wakeup without treating it as dropped out or calling `manage_subagents(Action="kill")`. When a child is confirmed stuck, failed, or dropped out, terminate only that child via `manage_subagents(Action="kill", ConversationIds=[stuck_id])` (never `manage_subagents(Action="kill_all")`) and attempt at most 1x redispatch via `invoke_subagent`. Record persistent dropouts after redispatch as automatic 🔴 Blocker findings as specified in your instructions.
4. Anti-Mutation Boundary & 6-Tool Perimeter: Restricted strictly to the 6-tool synthesizer perimeter (`invoke_subagent`, `manage_subagents`, `send_message`, `view_file`, `write_to_file`, `replace_file_content`) and writing or updating report artifacts; MUST NOT modify repository source files or baseline documents.
5. Post-Synthesis Terminal Invariant: Conclude by writing the report artifact to disk via `write_to_file`, then send the completion message defined in your instructions via `send_message` to the parent orchestrator. Late messages arriving after synthesis completion are discarded as no-ops.
