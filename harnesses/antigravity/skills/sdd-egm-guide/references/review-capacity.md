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

Use only the host's reported subagent capacity and current activity when exposed. Account for the synthesizer and other active work if they share the limit. Do not assume a global cap, infer free slots from a model tier, or probe by launching dummy agents. Use reactive completion messages. Warn if the reported capacity cannot fit the synthesizer and four reviewers.

**Capacity handling**: Report the observed limit, relevant occupancy and expected reviewer window (target four), or `unknown` where not observable. Distinguish eligible work from host limits. Before a real dispatch, stop if nested review is confirmed impossible. Otherwise pass the available reviewer slots (after reserving the synthesizer, capped at four) or `unknown` as `ReviewSlots` in the trusted caller preamble, outside the reviewed payload. Unknown is not a two-slot cap. Never reduce coverage; let the synthesizer adapt to live changes.

**Results**: Relay the actual `ReviewDispatch` summary to the user once per swarm. If absent, report unknown rather than inferring execution from launch count. A two-wide rolling window is still rolling. A lower peak alone does not prove a host limit. Report a capacity failure or failed delivery as incomplete, never a clean pass. A direct single-reviewer recheck is not a swarm.
