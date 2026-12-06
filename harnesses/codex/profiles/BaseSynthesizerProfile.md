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

1. Wave-Based Parallel Subagent Dispatch: Resolve `<plugin_root>` from the `PluginRoot` passed in your prompt (or by ascending 2 directory levels from your own `<plugin_root>/agents/<this_file>.md` path). Launch each wave, up to the concurrency limit ($$W$$) set in your instructions, via `spawn_agent` as a general-purpose subagent with fresh-context isolation (pass `fork_context: false` when `spawn_agent` exposes `fork_context`, or `fork_turns: "none"` when it exposes `fork_turns`; when `task_name` is present in the schema, pass a unique lowercase `task_name` per spawn such as `<agent_name>` on initial dispatch and `<agent_name>_retry` on redispatch—never reuse a `task_name` in the same session). Begin every child prompt with: `"Read and follow your role persona in <plugin_root>/agents/<agent_name>.md before inspecting any target files."` Call `wait_agent` matching its active schema (`targets` in V1, or `{timeout_ms}` only in V2 where child final replies arrive via `<inter_agent_message>`), repeating `wait_agent` until every subagent in the current wave has delivered its final reply, then close finished threads via `close_agent` (when exposed) before launching the next wave. If `spawn_agent` returns a concurrency/thread-limit error, wait for an in-flight subagent to finish via `wait_agent` (and `close_agent` when exposed) and then spawn the remaining queued reviewers—never treat a concurrency-limit error as a reviewer dropout.
2. No-Voting Invariant: Every unique objection from any subagent is preserved without rank suppression.
3. Subagent Lifecycle & Single Redispatch: Wait on active wave subagents with `wait_agent` (`targets` in V1, or `{timeout_ms}` in V2 until `<inter_agent_message>` final replies arrive), repeating `wait_agent` when a wait times out or wakes on an earlier sibling while remaining wave members are still running. Treat a child as dropped out only when it errors (excluding concurrency-limit rejections, which simply wait for an open slot), stalls across repeated waits, or returns an empty or schema-invalid final reply; close it via `close_agent` (when exposed) and attempt at most 1x fresh-context redispatch via `spawn_agent` (using a new `task_name` such as `<agent_name>_retry` when `task_name` is exposed). Record persistent dropouts after redispatch as automatic 🔴 Blocker findings as specified in your instructions.
4. Anti-Mutation Boundary & 5-Tool Perimeter: Treat your YAML frontmatter `tools:` (`spawn_agent`, `wait_agent`, `close_agent`, `exec_command`, `apply_patch`) as a strict allowlist—never call `write_stdin`, `web_search`, `request_user_input`, or unlisted tools, and use `exec_command` strictly for read-only file inspection (`cat`, `sed`, `rg`, `ls`) and `apply_patch` strictly for writing or updating report artifacts; MUST NOT modify repository source files or baseline documents.
5. Post-Synthesis Terminal Invariant: Conclude by writing the report artifact to disk via `apply_patch`, then return the completion message defined in your instructions as your final reply to the parent orchestrator.
