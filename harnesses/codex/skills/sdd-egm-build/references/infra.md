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

# `$sdd-egm-build` Reference: Infrastructure Track (`infra`)

## Step 2: Red Phase — Track B: Infrastructure Track (`infra`)
1. **Non-Destructive Red Baseline Evaluation**:
   * Extract target manifest file paths from the `design.md` Section 4 Deliverable Status table (`design.md` is the sole contract).
   * Extract checklist of required cloud resource blocks from the resources `design.md` declares for those manifests.
   * Never delete, rename, or truncate existing files.
   * Evaluate disk state:
     - `VERIFIED_ABSENT`: Target manifest files do not exist on disk (greenfield True Red baseline).
     - `VERIFIED_UNSATISFIED_DELTA`: Target manifests exist but lack one or more required cloud resource blocks (brownfield True Red baseline).
     - `NOT_APPLICABLE (PRESERVED_EXISTING)`: Target manifests already contain all required cloud resource blocks as active, functional code.
2. **Emit Declarative Baseline Diagnostic**:
   * Output `RED_PHASE_DECLARATIVE_BASELINE: status=<STATUS>, manifests_found=<count>, missing_directives=<count>`.

## Step 4: Green Phase — Track B: Infrastructure Track (`infra`)
1. **Manifest Authoring**:
   * If `red_phase_status` is `NOT_APPLICABLE (PRESERVED_EXISTING)` and not in Option 2 remediation, manifest authoring is bypassed to protect custom configurations.
   * If entering from Step 6 Option 2 (`operational_status: REMEDIATION_PENDING`), bypass guard is explicitly overridden, allowing targeted adjustments.
   * If `red_phase_status` is `VERIFIED_UNSATISFIED_DELTA`, `sdd_egm_green_implementer` performs additive non-destructive delta merging preserving existing resource blocks.
   * Otherwise `sdd_egm_green_implementer` authors manifests (`main.tf`, `variables.tf`, `outputs.tf`).
   * Apply the build skill's **Implementers & direct rechecks** rule to every new Green worker, including terminal remediation.
   * When the repository has its own rules files for coding agents (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) at its root or in a folder between the root and the manifests, put the line `RepoRulesFiles: <paths> (this repository's own rules: read them first and follow them)` in every `sdd_egm_green_implementer` prompt.
2. **Tiered Static Validation (`<iac_cli>` = `terraform` or `tofu`)**:
   * Scope commands to `<manifest_dir>`.
   * On Iteration 1: if `<iac_cli>` (`terraform` or fallback `tofu`) fails to spawn (exit 127/126), halt immediately with `HOST_TOOLCHAIN_MISSING`.
   * Tier 1 (Mandatory): `<iac_cli> fmt -check`. If exit code 3 (unformatted files), immediately execute `<iac_cli> fmt` in-place, verify exit code 0, and proceed without repair loops.
   * Tier 2 (Optional): `tflint --offline`. If `tflint` missing, gracefully bypass Tier 2 without tripping `HOST_TOOLCHAIN_MISSING`.
   * Tier 3 (Conditional): `<iac_cli> validate` (run strictly if `.terraform/` exists). If uninitialized providers detected (`Validation requires initialized providers`), autonomously degrade to Tier 1 (`<iac_cli> fmt -check`) and report `Status: PROVIDER_DEFERRED` in chat without halting.
3. **Two-Factor Semantic Directive Containment**:
   * Verify static validation exit code 0.
   * Inspect manifest: physically verify all cloud resource blocks required by `design.md` are present as active, functional code. Empty manifests or commented stubs fail with `SEMANTIC_DIRECTIVE_MISSING: <missing_resources>`.
4. **Confirmation Bypass**:
   * Checkpoint verified changes after static validation and secret screening (Rule 9). Never commit sensitive or unverified manifests. Skip empty steps. Confirmation 2 is bypassed for `infra`; continue to Step 5.

## Step 5: Post-Green Hygiene — Track C: Infrastructure Track (`infra`)
1. **Critic Bypass & Inline 4-Point Manifest Hygiene Audit**:
   * Procedural code critics (`sdd_egm_synthesizer_code_critic`) and Confirmation 3 are bypassed on `infra` cuts.
   * Orchestrator conducts active inline 4-point manifest hygiene audit:
     - Point 1 (Zero Plaintext Secrets): Scan for hardcoded API keys, tokens, or credentials.
     - Point 2 (Least-Privilege IAM): Verify IAM roles avoid wildcard administrative grants (`roles/owner`, `*`).
     - Point 3 (Network Perimeters): Verify explicit network boundaries, VPC perimeters, or authorized CIDR blocks.
     - Point 4 (Deterministic Resource Tags): Verify standard environment metadata tags.
   * Report findings in chat as advisory results.
   * **Manifest checkpoint**: Before Step 6, checkpoint any further verified changes from the hygiene review per Rule 9. Repeat for each verified remediation.
