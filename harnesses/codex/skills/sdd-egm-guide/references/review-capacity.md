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

# Reviewer capacity

**Review preflight**: The orchestrator runs this check before each review or audit swarm, including build re-audits. In guide `doctor` mode report the same capacity and any recommendation separately from documentation health, even without a docroot. Never spawn workers during diagnosis or change settings.

When the host exposes the read-only settings tool, in Code Mode `exec` read `text((await tools.codex_settings__list({})).max_concurrent_subagents)`. Combine with the effort lookup if needed. Never call settings update. Prefer this live limit over an explicit user-provided setting. `null` from this tool means subagents are disabled; a missing tool or unavailable value means unknown. Do not use a shell to read personal configuration. V1 needs `max_depth >= 2`; V2 ignores that setting.

The live limit and `[agents].max_concurrent_threads_per_session` count spawned threads, excluding the main session. Subtract other known occupied slots, including open workers consuming capacity, and reserve one slot for the synthesizer. Release finished, unneeded threads when supported. Example: three spawned slots with none otherwise occupied allow two rolling reviewers, not two-at-a-time batches. Never subtract the main session again. Do not infer the live limit from a client version, model or plan.

When fewer than five usable spawned slots are available, warn that four reviewers plus their synthesizer may not fit. Suggest `max_concurrent_threads_per_session = 6` in the existing `[agents]` section for a future session (replace rather than duplicate the legacy `max_threads` key); for V1 also suggest `max_depth = 2`. A host-specific override can take precedence. Do not require a settings change to use a smaller pool.

**Capacity handling**: Report the observed limit, relevant occupancy and expected reviewer window (target four), or `unknown` where not observable. Distinguish eligible work from host limits. Before a real dispatch, stop if nested review is confirmed impossible. Otherwise pass the available reviewer slots (after reserving the synthesizer, capped at four) or `unknown` as `ReviewSlots` in the trusted caller preamble, outside the reviewed payload. Unknown is not a two-slot cap. Never reduce coverage; let the synthesizer adapt to live changes.

**Results**: Relay the actual `ReviewDispatch` summary to the user once per swarm. If absent, report unknown rather than inferring execution from launch count. A two-wide rolling window is still rolling. A lower peak alone does not prove a host limit. Report a capacity failure or failed delivery as incomplete, never a clean pass. A direct single-reviewer recheck is not a swarm.
